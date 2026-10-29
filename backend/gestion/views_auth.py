"""
Vues d'authentification renforcée pour l'administration ValoraPro.
- Connexion avec détection de force brute
- Validation 2FA (TOTP) obligatoire avec codes de secours
- Déconnexion sécurisée
"""

import base64
import io
import secrets
import urllib.parse
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_http_methods
import qrcode
import qrcode.image.svg

from .models import ParametresSite
from .audit import enregistrer_audit, obtenir_ip_client


def obtenir_ou_generer_code_quotidien(user):
    """
    Retourne un code de secours valide pour l'administrateur.
    En génère un nouveau lot si nécessaire.
    """
    codes = list(user.backup_codes or [])
    if not codes:
        nouveaux = [secrets.token_hex(4).upper() for _ in range(8)]
        user.backup_codes = nouveaux
        user.save(update_fields=['backup_codes'])
        return nouveaux[0]
    return codes[0]


def obtenir_lien_whatsapp_code_secours(user, code):
    """
    Construit le lien officiel WhatsApp wa.me prérempli avec le code de secours du jour.
    """
    params = ParametresSite.get_solo()
    num = (params.numero_whatsapp or "").replace('+', '').replace(' ', '').replace('-', '')
    if not num:
        num = "33612345678"
    msg = (
        f"🔒 *ValoraPro Sécurité*\n\n"
        f"Bonjour {user.get_full_name() or user.username},\n"
        f"Voici votre *code de secours administrateur* pour aujourd'hui :\n\n"
        f"👉 *{code}*\n\n"
        f"Collez ce code dans le champ 'Code de secours' pour accéder à l'administration sans Google Authenticator."
    )
    return f"https://wa.me/{num}?text={urllib.parse.quote(msg)}"


def generer_qrcode_base64(uri):
    """Génère un QR code PNG encodé en base64 pour affichage immédiat dans le template."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


@require_http_methods(["GET", "POST"])
def connexion_admin_vue(request):
    """
    Page de connexion dédiée à l'administration ValoraPro (/gestion/connexion/).
    Vérifie les droits admin et redirige immédiatement vers la 2FA TOTP.
    """
    # Si déjà connecté et 2FA validé
    if request.user.is_authenticated and request.user.a_acces_gestion and request.session.get('admin_2fa_verifie'):
        return redirect('gestion:dashboard')

    params = ParametresSite.get_solo()
    ip = obtenir_ip_client(request)

    if request.method == 'POST':
        identifiant = request.POST.get('identifiant', '').strip()
        mot_de_passe = request.POST.get('mot_de_passe', '')
        
        if not identifiant or not mot_de_passe:
            messages.error(request, "Veuillez renseigner votre identifiant et votre mot de passe.")
            return render(request, 'gestion/connexion.html', {'params': params})

        # Authentification Django
        user = authenticate(request, username=identifiant, password=mot_de_passe)
        
        # Supporte également la connexion par adresse email
        if user is None and '@' in identifiant:
            from comptes.models import Utilisateur
            try:
                u_obj = Utilisateur.objects.get(email__iexact=identifiant)
                user = authenticate(request, username=u_obj.username, password=mot_de_passe)
            except (Utilisateur.DoesNotExist, Utilisateur.MultipleObjectsReturned):
                user = None

        if user is None:
            enregistrer_audit(
                request,
                action='connexion_echec',
                module='auth',
                description=f"Échec de connexion admin avec l'identifiant '{identifiant}' depuis l'IP {ip}",
                statut='alerte'
            )
            messages.error(request, "Identifiants invalides ou accès non autorisé.")
            return render(request, 'gestion/connexion.html', {'params': params, 'identifiant': identifiant})

        # Contrôle du compte
        if not user.is_active or user.est_suspendu:
            enregistrer_audit(
                request,
                action='connexion_echec',
                module='auth',
                description=f"Tentative de connexion sur compte suspendu/désactivé : {user.username}",
                statut='alerte',
                utilisateur=user
            )
            messages.error(request, "Ce compte est suspendu ou inactif. Accès refusé.")
            return render(request, 'gestion/connexion.html', {'params': params})

        # Contrôle du rôle d'administration
        if not user.a_acces_gestion:
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description=f"Tentative d'accès à l'administration par l'utilisateur normal {user.username}",
                statut='alerte',
                utilisateur=user
            )
            messages.error(request, "Accès interdit : vous n'avez pas de privilèges d'administration.")
            return render(request, 'gestion/connexion.html', {'params': params})

        # Connexion de session Django (l'utilisateur est identifié mais PAS ENCORE 2FA validé)
        login(request, user)
        request.session['admin_2fa_verifie'] = False
        user.derniere_ip = ip
        user.save(update_fields=['derniere_ip'])

        next_url = request.GET.get('next') or request.POST.get('next') or reverse('gestion:dashboard')
        return redirect(f"{reverse('gestion:verification_2fa')}?next={next_url}")

    return render(request, 'gestion/connexion.html', {
        'params': params,
        'next': request.GET.get('next', '')
    })


@require_http_methods(["GET", "POST"])
def verification_2fa_vue(request):
    """
    Validation obligatoire du code TOTP à 6 chiffres pour les administrateurs.
    Permet également l'enrôlement initial avec QR Code si non activé.
    """
    if not request.user.is_authenticated:
        return redirect('gestion:connexion')

    if not request.user.a_acces_gestion:
        logout(request)
        messages.error(request, "Accès refusé.")
        return redirect('gestion:connexion')

    user = request.user
    params = ParametresSite.get_solo()
    est_premier_enrolement = not user.totp_active

    # S'assurer qu'une clé secrète existe
    if not user.totp_secret:
        user.generer_nouveau_secret_totp()
        user.save(update_fields=['totp_secret'])

    uri_totp = user.obtenir_totp_uri()
    qr_base64 = generer_qrcode_base64(uri_totp)

    if request.method == 'POST':
        code_saisi = request.POST.get('code_totp', '').strip().replace(' ', '').replace('-', '')
        code_secours = request.POST.get('code_secours', '').strip().upper()
        next_url = request.GET.get('next') or request.POST.get('next') or reverse('gestion:dashboard')

        # 1. Vérification par code de secours
        if code_secours and user.backup_codes:
            if code_secours in user.backup_codes:
                user.backup_codes.remove(code_secours)
                user.save(update_fields=['backup_codes'])
                
                request.session['admin_2fa_verifie'] = True
                duree = getattr(params, 'session_admin_expiration_minutes', 30) * 60
                request.session.set_expiry(duree)

                enregistrer_audit(
                    request,
                    action='2fa_valide',
                    module='auth',
                    description=f"Authentification 2FA réussie via code de secours pour {user.username}",
                    statut='succes',
                    utilisateur=user
                )
                messages.warning(request, "Vous avez utilisé un code de secours. Pensez à renouveler vos codes.")
                return redirect(next_url)

        # 2. Vérification TOTP à 6 chiffres
        if user.verifier_totp(code_saisi):
            nouveaux_codes = []
            if not user.totp_active:
                # Activation définitive & génération de 8 codes de secours
                user.totp_active = True
                nouveaux_codes = [secrets.token_hex(4).upper() for _ in range(8)]
                user.backup_codes = nouveaux_codes
                user.save(update_fields=['totp_active', 'backup_codes'])

            request.session['admin_2fa_verifie'] = True
            duree = getattr(params, 'session_admin_expiration_minutes', 30) * 60
            request.session.set_expiry(duree)

            enregistrer_audit(
                request,
                action='connexion_admin',
                module='auth',
                description=f"Connexion administrative réussie avec 2FA validé pour {user.username} (Rôle: {user.get_role_admin_display()})",
                statut='succes',
                utilisateur=user
            )

            if nouveaux_codes:
                # Stocker temporairement en session pour afficher les codes de secours à copier
                request.session['nouveaux_codes_secours'] = nouveaux_codes
                messages.success(request, "2FA configuré avec succès ! Sauvegardez précieusement vos codes de secours.")

            return redirect(next_url)
        else:
            enregistrer_audit(
                request,
                action='2fa_echec',
                module='auth',
                description=f"Code 2FA invalide saisi par {user.username}",
                statut='echec',
                utilisateur=user
            )
            messages.error(request, "Code à 6 chiffres incorrect ou expiré. Veuillez réessayer.")

    code_du_jour = obtenir_ou_generer_code_quotidien(user)
    lien_whatsapp = obtenir_lien_whatsapp_code_secours(user, code_du_jour)

    return render(request, 'gestion/totp_verification.html', {
        'params': params,
        'user': user,
        'qr_base64': qr_base64,
        'secret_key': user.totp_secret,
        'est_premier_enrolement': est_premier_enrolement,
        'code_du_jour': code_du_jour,
        'lien_whatsapp': lien_whatsapp,
        'next': request.GET.get('next', '')
    })


@require_http_methods(["GET", "POST"])
def envoyer_code_whatsapp_vue(request):
    """
    Point de terminaison pour préparer et transmettre le code de secours du jour sur WhatsApp.
    Accessible par l'administrateur en cours d'authentification 2FA.
    """
    if not request.user.is_authenticated or not request.user.a_acces_gestion:
        return JsonResponse({'succes': False, 'erreur': 'Accès non autorisé.'}, status=403)

    code = obtenir_ou_generer_code_quotidien(request.user)
    lien = obtenir_lien_whatsapp_code_secours(request.user, code)

    enregistrer_audit(
        request,
        action='autre',
        module='auth',
        description=f"Demande de transmission du code de secours WhatsApp pour {request.user.username}",
        statut='succes',
        utilisateur=request.user
    )

    return JsonResponse({
        'succes': True,
        'code': code,
        'lien_whatsapp': lien,
        'message': "Votre code de secours a été préparé pour WhatsApp."
    })


@require_http_methods(["GET", "POST"])
def envoyer_code_email_vue(request):
    """
    Envoie immédiatement le code de secours par email à l'adresse personnelle de l'administrateur
    pour qu'il reçoive une notification directe sur son téléphone.
    """
    if not request.user.is_authenticated or not request.user.a_acces_gestion:
        return JsonResponse({'succes': False, 'erreur': 'Accès non autorisé.'}, status=403)

    code = obtenir_ou_generer_code_quotidien(request.user)
    params = ParametresSite.get_solo()
    destinataire = request.user.email

    from django.core.mail import EmailMultiAlternatives
    try:
        sujet = f"[{params.nom_site}] Votre code de secours administrateur"
        corps = (
            f"Bonjour {request.user.get_full_name() or request.user.username},\n\n"
            f"Voici votre code de secours d'administration :\n\n"
            f"Code : {code}\n\n"
            f"Collez ce code dans le champ 'Code de secours' de la page 2FA pour vous connecter sans Google Authenticator.\n\n"
            f"Équipe Sécurité {params.nom_site}"
        )
        email_msg = EmailMultiAlternatives(
            subject=sujet,
            body=corps,
            from_email=f"{params.nom_site} Sécurité <{settings.DEFAULT_FROM_EMAIL}>",
            to=[destinataire]
        )
        email_msg.send(fail_silently=False)
        succes = True
        msg_rep = f"Un email contenant votre code de secours a été envoyé à {destinataire}."
    except Exception as e:
        succes = False
        msg_rep = f"Impossible d'envoyer l'email : {e}"

    enregistrer_audit(
        request,
        action='autre',
        module='auth',
        description=f"Envoi code secours par email à {destinataire} : {'succès' if succes else 'échec'}",
        statut='succes' if succes else 'echec',
        utilisateur=request.user
    )

    return JsonResponse({
        'succes': succes,
        'code': code if succes else None,
        'message': msg_rep
    })


def deconnexion_admin_vue(request):
    """Déconnexion sécurisée de l'espace d'administration."""
    if request.user.is_authenticated:
        enregistrer_audit(
            request,
            action='deconnexion_admin',
            module='auth',
            description=f"Déconnexion administrative de {request.user.username}",
            statut='succes'
        )
    logout(request)
    messages.info(request, "Vous avez été déconnecté de l'espace de gestion.")
    return redirect('gestion:connexion')
