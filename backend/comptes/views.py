from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import login, logout, get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import PasswordResetView
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.contrib import messages
from gestion.models import ParametresSite
from gestion.audit import enregistrer_audit, obtenir_ip_client
from .forms import InscriptionForm, ConnexionForm

Utilisateur = get_user_model()


class UserPasswordResetView(PasswordResetView):
    template_name = 'comptes/password_reset_form.html'
    email_template_name = 'comptes/password_reset_email.txt'
    subject_template_name = 'comptes/password_reset_subject.txt'

    def post(self, request, *args, **kwargs):
        ip = request.META.get('REMOTE_ADDR') or 'unknown'
        cache_key = f'comptes-password-reset:{ip}'
        if cache.add(cache_key, 1, timeout=3600):
            tentatives = 1
        else:
            try:
                tentatives = cache.incr(cache_key)
            except ValueError:
                cache.set(cache_key, 2, timeout=3600)
                tentatives = 2

        if tentatives > 5:
            return redirect('comptes:password_reset_done')
        return super().post(request, *args, **kwargs)


def connexion_vue(request):
    """
    Connexion utilisateur et administrateur hautement sécurisée :
    - Détection de force brute (axes)
    - Support email ou nom d'utilisateur
    - Blocage immédiat des comptes suspendus
    - Journalisation systématique dans JournalAudit (succès, échec, alerte)
    - Détection automatique des administrateurs -> redirection vers 2FA TOTP !
    """
    if request.user.is_authenticated:
        if getattr(request.user, 'a_acces_gestion', False) and request.session.get('admin_2fa_verifie'):
            return redirect('gestion:dashboard')
        return redirect('cv:liste_cv')

    params = ParametresSite.get_solo()
    ip = obtenir_ip_client(request)

    if request.method == 'POST':
        # Honeypot anti-bot
        if request.POST.get('hp_auth_shield'):
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description="Bot détecté sur formulaire de connexion public (Honeypot activé)",
                statut='alerte'
            )
            messages.error(request, "Requête suspecte bloquée.")
            return render(request, 'comptes/connexion.html', {'params': params})

        form = ConnexionForm(request, data=request.POST)
        identifiant = request.POST.get('username', '').strip()

        if form.is_valid():
            user = form.get_user()
            
            # Vérification de suspension
            if getattr(user, 'est_suspendu', False):
                enregistrer_audit(
                    request,
                    action='connexion_echec',
                    module='auth',
                    description=f"Tentative de connexion sur un compte suspendu : {user.username}",
                    statut='alerte',
                    utilisateur=user
                )
                messages.error(request, "Ce compte est suspendu. Contactez l'assistance.")
                return render(request, 'comptes/connexion.html', {'form': form, 'params': params})

            # Si l'utilisateur a des droits d'administration
            auth_backend = getattr(user, 'backend', 'comptes.backends.EmailOrUsernameBackend')
            if getattr(user, 'a_acces_gestion', False):
                login(request, user, backend=auth_backend)
                user.derniere_ip = ip
                user.save(update_fields=['derniere_ip'])

                if getattr(user, 'totp_active', False):
                    request.session['admin_2fa_verifie'] = False
                    enregistrer_audit(
                        request,
                        action='connexion_admin',
                        module='auth',
                        description=f"Authentification niveau 1 réussie pour l'administrateur {user.username}. En attente du code 2FA.",
                        statut='succes',
                        utilisateur=user
                    )
                    return redirect('gestion:verification_2fa')
                else:
                    request.session['admin_2fa_verifie'] = True
                    enregistrer_audit(
                        request,
                        action='connexion_admin',
                        module='auth',
                        description=f"Connexion administrative réussie pour l'administrateur {user.username}",
                        statut='succes',
                        utilisateur=user
                    )
                    return redirect('gestion:dashboard')

            # Connexion normale
            login(request, user, backend=auth_backend)
            user.derniere_ip = ip
            user.save(update_fields=['derniere_ip'])

            enregistrer_audit(
                request,
                action='connexion_admin',
                module='auth',
                description=f"Connexion réussie de l'utilisateur {user.username}",
                statut='succes',
                utilisateur=user
            )

            messages.success(request, f"Ravi de vous revoir, {user.first_name or user.username} !")
            next_url = request.GET.get('next') or 'cv:liste_cv'
            return redirect(next_url)
        else:
            enregistrer_audit(
                request,
                action='connexion_echec',
                module='auth',
                description=f"Tentative de connexion échouée pour '{identifiant}' depuis {ip}",
                statut='echec'
            )
            messages.error(request, "Identifiant ou mot de passe incorrect.")
    else:
        form = ConnexionForm()

    return render(request, 'comptes/connexion.html', {
        'form': form,
        'params': params,
        'next': request.GET.get('next', '')
    })


def inscription(request):
    """
    Page d'inscription pour créer un nouveau compte.
    - Contrôle du feature flag `inscriptions_ouvertes` de ParametresSite
    - Honeypot anti-spam
    - Journalisation dans JournalAudit
    """
    if request.user.is_authenticated:
        return redirect('cv:liste_cv')

    params = ParametresSite.get_solo()
    if not getattr(params, 'inscriptions_ouvertes', True):
        messages.warning(request, "Les inscriptions publiques sont temporairement suspendues.")
        return render(request, 'comptes/inscription.html', {'params': params, 'inscriptions_fermees': True})

    if request.method == 'POST':
        # Anti-spam honeypot
        if request.POST.get('hp_inscription_check'):
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description="Bot spammeur détecté sur l'inscription (Honeypot activé)",
                statut='alerte'
            )
            messages.error(request, "Action non autorisée.")
            return redirect('comptes:inscription')

        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            ip = obtenir_ip_client(request)
            user.derniere_ip = ip
            user.save(update_fields=['derniere_ip'])

            enregistrer_audit(
                request,
                action='connexion_admin',
                module='auth',
                description=f"Nouveau compte utilisateur créé : {user.username} ({user.email}) depuis {ip}",
                statut='succes',
                utilisateur=user
            )

            # Envoi du mail de félicitations et de bienvenue
            try:
                from services.email_service import envoyer_email_bienvenue
                envoyer_email_bienvenue(user, request=request)
            except Exception as e_mail:
                pass

            login(request, user, backend='comptes.backends.EmailOrUsernameBackend')
            messages.success(request, 'Votre compte a été créé avec succès ! Un email de bienvenue et de félicitations vous a été envoyé.')
            next_url = request.GET.get('next') or request.POST.get('next') or 'cv:liste_cv'
            return redirect(next_url)
        else:
            messages.error(request, 'Veuillez corriger les erreurs ci-dessous.')
    else:
        form = InscriptionForm()

    context = {
        'titre': 'Créer un compte',
        'form': form,
        'params': params,
    }
    return render(request, 'comptes/inscription.html', context)


def deconnexion(request):
    """
    Déconnecte l'utilisateur (supporte les requêtes GET et POST)
    pour éviter les erreurs 405 de LogoutView dans Django 5+.
    """
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, 'Vous avez été déconnecté avec succès.')
    return redirect('cv:accueil')


@login_required
def profil(request):
    """
    Consultation et modification du profil utilisateur et du mot de passe.
    """
    user = request.user

    if request.method == 'POST':
        action = request.POST.get('action', 'infos')

        if action == 'infos':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            telephone = request.POST.get('telephone', '').strip()
            adresse = request.POST.get('adresse', '').strip()
            ville = request.POST.get('ville', '').strip()
            code_postal = request.POST.get('code_postal', '').strip()
            pays = request.POST.get('pays', '').strip()
            date_naissance = request.POST.get('date_naissance', '').strip()

            # Validation email obligatoire
            if not email:
                messages.error(request, "L'adresse email est obligatoire.")
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            # Vérification unicité email si modifié
            if email != (user.email or '').lower():
                if Utilisateur.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
                    messages.error(request, "Cette adresse email est déjà associée à un autre compte.")
                    return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            # Mise à jour des informations
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.telephone = telephone
            user.adresse = adresse
            user.ville = ville
            user.code_postal = code_postal
            user.pays = pays or "France"

            if date_naissance:
                from datetime import datetime
                try:
                    user.date_naissance = datetime.strptime(date_naissance, '%Y-%m-%d').date()
                except ValueError:
                    messages.error(request, "Format de date de naissance invalide (AAAA-MM-JJ attendu).")
                    return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})
            else:
                user.date_naissance = None

            user.save()
            messages.success(request, 'Votre profil a été mis à jour avec succès.')
            return redirect('comptes:profil')

        elif action == 'fond_profil':
            import os
            import io
            from PIL import Image
            from django.core.files.uploadedfile import InMemoryUploadedFile

            fond_choisi = request.POST.get('fond_profil', '').strip()
            couleur_perso = request.POST.get('couleur_fond_profil', '').strip()
            supprimer_photo = request.POST.get('supprimer_photo') == '1'

            if fond_choisi:
                user.fond_profil = fond_choisi
            if couleur_perso:
                user.couleur_fond_profil = couleur_perso

            # Suppression de la photo de profil si demandée
            if supprimer_photo and user.photo_profil:
                user.photo_profil.delete(save=False)
                user.photo_profil = None

            # Traitement et validation de la nouvelle photo de profil
            if 'photo_profil' in request.FILES:
                photo = request.FILES['photo_profil']
                # 1. Validation taille (5 Mo max)
                if photo.size > 5 * 1024 * 1024:
                    messages.error(request, "La photo de profil ne doit pas dépasser 5 Mo.")
                    return redirect('comptes:profil')

                # 2. Validation extension
                ext = os.path.splitext(photo.name)[1].lower()
                if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
                    messages.error(request, "Formats acceptés : JPG, PNG ou WebP uniquement.")
                    return redirect('comptes:profil')

                # 3. Validation et recadrage carré sécurisé avec Pillow
                try:
                    img = Image.open(photo)
                    # Convertir RGBA vers RGB si JPEG
                    if img.mode in ('RGBA', 'LA') and ext in ['.jpg', '.jpeg']:
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1])
                        img = background
                    elif img.mode not in ('RGB', 'RGBA'):
                        img = img.convert('RGB')

                    # Recadrage centré en carré automatique
                    w, h = img.size
                    min_dim = min(w, h)
                    left = (w - min_dim) // 2
                    top = (h - min_dim) // 2
                    img = img.crop((left, top, left + min_dim, top + min_dim))

                    # Redimensionner si très grand pour optimiser le chargement (max 800x800)
                    if min_dim > 800:
                        img = img.resize((800, 800), Image.Resampling.LANCZOS)

                    buffer = io.BytesIO()
                    img_format = 'PNG' if ext == '.png' else ('WEBP' if ext == '.webp' else 'JPEG')
                    img.save(buffer, format=img_format, quality=92, optimize=True)
                    buffer.seek(0)

                    # Supprimer ancienne photo physique
                    if user.photo_profil:
                        user.photo_profil.delete(save=False)

                    user.photo_profil.save(
                        f"avatar_{user.id}_{user.username[:15]}{ext}",
                        InMemoryUploadedFile(buffer, None, photo.name, photo.content_type, buffer.getbuffer().nbytes, None),
                        save=False
                    )
                except Exception:
                    messages.error(request, "Fichier image corrompu ou illisible.")
                    return redirect('comptes:profil')

            user.save()
            messages.success(request, 'Votre profil et votre ambiance visuelle ont été mis à jour avec succès.')
            return redirect('comptes:profil')
        elif action == 'theme_mode':
            nouveau_theme = request.POST.get('theme_mode', 'light').strip()
            if nouveau_theme in ['light', 'dark']:
                user.theme_mode = nouveau_theme
                user.save(update_fields=['theme_mode'])
                nom_theme = "Sombre 🌙" if nouveau_theme == "dark" else "Clair ☀️"
                messages.success(request, f"Le thème {nom_theme} a été activé avec succès.")
            return redirect('comptes:profil')

        elif action == 'password':
            ancien_password = request.POST.get('ancien_password', '').strip()
            nouveau_password = request.POST.get('password', '').strip()
            confirmation = request.POST.get('password_confirm', '').strip()

            if not ancien_password or not nouveau_password:
                messages.error(request, 'Veuillez renseigner votre ancien et votre nouveau mot de passe.')
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            if nouveau_password != confirmation:
                messages.error(request, 'Les deux nouveaux mots de passe ne correspondent pas.')
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            if not user.check_password(ancien_password):
                messages.error(request, 'Ancien mot de passe incorrect.')
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            try:
                validate_password(nouveau_password, user=user)
            except ValidationError as e:
                for erreur in e.messages:
                    messages.error(request, erreur)
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil', 'user': user})

            user.set_password(nouveau_password)
            user.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Votre mot de passe a été modifié avec succès.')
            return redirect('comptes:profil')

    context = {
        'titre': 'Mon Profil',
        'user': user,
        'nb_cvs': getattr(user, 'cvs', None).count() if hasattr(user, 'cvs') else 0,
    }
    return render(request, 'comptes/profil.html', context)


@login_required
def changer_theme(request):
    """
    Bascule le thème de l'interface (light / dark) via AJAX ou POST.
    """
    if request.method == 'POST':
        import json
        theme = request.POST.get('theme')
        if not theme and request.body:
            try:
                data = json.loads(request.body)
                theme = data.get('theme')
            except Exception:
                pass
        if theme in ['light', 'dark']:
            request.user.theme_mode = theme
            request.user.save(update_fields=['theme_mode'])
            return JsonResponse({'status': 'ok', 'theme': theme})
    return JsonResponse({'status': 'error', 'message': 'Requête invalide'}, status=400)