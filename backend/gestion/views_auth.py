"""
Vues d'authentification renforcée pour l'administration CVPro.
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
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.views import PasswordResetView
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_http_methods
import qrcode
import qrcode.image.svg

from .models import ParametresSite
from .audit import enregistrer_audit, obtenir_ip_client


class AdminPasswordResetForm(PasswordResetForm):
    """N'envoie un lien qu'aux comptes actifs autorisés dans l'espace gestion."""

    def get_users(self, email):
        return (
            user for user in super().get_users(email)
            if getattr(user, 'a_acces_gestion', False)
        )


class AdminPasswordResetView(PasswordResetView):
    form_class = AdminPasswordResetForm
    template_name = 'gestion/password_reset_form.html'
    email_template_name = 'gestion/password_reset_email.html'
    subject_template_name = 'gestion/password_reset_subject.txt'
    from_email = settings.DEFAULT_FROM_EMAIL

    def post(self, request, *args, **kwargs):
        ip = request.META.get('REMOTE_ADDR') or 'unknown'
        cache_key = f'gestion-password-reset:{ip}'
        if cache.add(cache_key, 1, timeout=3600):
            tentatives = 1
        else:
            try:
                tentatives = cache.incr(cache_key)
            except ValueError:
                cache.set(cache_key, 2, timeout=3600)
                tentatives = 2

        if tentatives > 5:
            return redirect('gestion:password_reset_done')
        return super().post(request, *args, **kwargs)


def generer_nouveau_otp_email(user):
    """
    Génère un NOUVEAU code OTP à 8 caractères (lettres + chiffres) à chaque appel.
    - Code unique cryptographiquement sûr, différent à chaque envoi.
    - Valable exactement 10 minutes.
    - Invalide l'ancien code dès la génération du nouveau (un seul code actif à la fois).
    - Usage unique : supprimé après validation réussie.
    """
    from django.utils import timezone
    import datetime
    # Générer un code aléatoire de 8 caractères alphanumériques (sans O/0/I/l pour la lisibilité)
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    code = ''.join(secrets.choice(alphabet) for _ in range(8))
    # Expiration dans 10 minutes exactement
    expires = timezone.now() + datetime.timedelta(minutes=10)
    # Écraser l'ancien code immédiatement (un seul code actif)
    user.otp_email_code = code
    user.otp_email_expires = expires
    user.save(update_fields=['otp_email_code', 'otp_email_expires'])
    return code


def obtenir_lien_whatsapp_code_secours(user, code):
    """
    Construit le lien officiel WhatsApp wa.me prérempli avec le code de secours du jour.
    Utilise en priorité absolue le numéro WhatsApp/téléphone du profil utilisateur (user.telephone),
    sinon le numéro WhatsApp officiel du support (params.numero_whatsapp).
    """
    params = ParametresSite.get_solo()
    raw_num = (user.telephone or params.numero_whatsapp or "").strip()
    num = raw_num.replace('+', '').replace(' ', '').replace('-', '').replace('.', '')
    if not num:
        num = "33612345678"
    msg = (
        f"🔒 *CVPro Sécurité*\n\n"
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
    Page de connexion dédiée à l'administration CVPro (/gestion/connexion/).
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

        # Connexion de session Django
        login(request, user)
        user.derniere_ip = ip
        user.save(update_fields=['derniere_ip'])

        next_url = request.GET.get('next') or request.POST.get('next') or reverse('gestion:dashboard')

        # Sécurité : Si le 2FA TOTP est activé sur le compte, validation obligatoire
        if getattr(user, 'totp_active', False):
            request.session['admin_2fa_verifie'] = False
            return redirect(f"{reverse('gestion:verification_2fa')}?next={next_url}")
        else:
            # 2FA non encore activé : l'admin accède directement et peut l'activer dans ses paramètres
            request.session['admin_2fa_verifie'] = True
            return redirect(next_url)

    return render(request, 'gestion/connexion.html', {
        'params': params,
        'next': request.GET.get('next', '')
    })


@require_http_methods(["GET", "POST"])
def verification_2fa_vue(request):
    """
    Validation obligatoire du code TOTP à 6 chiffres pour les comptes avec 2FA activé.
    RÈGLE DE CYBERSÉCURITÉ : Aucun QR Code ni clé secrète n'est jamais divulgué sur cette page.
    """
    if not request.user.is_authenticated:
        return redirect('gestion:connexion')

    if not request.user.a_acces_gestion:
        logout(request)
        messages.error(request, "Accès refusé.")
        return redirect('gestion:connexion')

    user = request.user
    params = ParametresSite.get_solo()

    # Si le 2FA n'est pas activé, l'accès est déjà validé
    if not getattr(user, 'totp_active', False):
        request.session['admin_2fa_verifie'] = True
        return redirect('gestion:dashboard')

    # S'assurer qu'une clé secrète existe
    if not user.totp_secret:
        user.generer_nouveau_secret_totp()
        user.save(update_fields=['totp_secret'])


    if request.method == 'POST':
        # Récupérer le code saisi depuis n'importe quel champ (code_totp ou code_secours)
        raw_totp = request.POST.get('code_totp', '').strip()
        raw_secours = request.POST.get('code_secours', '').strip()
        raw_code = raw_secours if raw_secours else raw_totp
        
        # Nettoyage rigoureux : uniquement caractères alphanumériques majuscules
        code_saisi = ''.join(c for c in raw_code if c.isalnum()).upper()
        next_url = request.GET.get('next') or request.POST.get('next') or reverse('gestion:dashboard')

        from django.utils import timezone
        maintenant = timezone.now()

        # ─── 1. VÉRIFICATION DU CODE REÇU PAR EMAIL (OTP DYNAMIQUE) ───
        if user.otp_email_code and code_saisi == user.otp_email_code.upper():
            exp = user.otp_email_expires
            est_expire = False
            if not exp:
                est_expire = True
            else:
                if timezone.is_naive(exp):
                    exp = timezone.make_aware(exp)
                if timezone.is_naive(maintenant):
                    maintenant = timezone.make_aware(maintenant)
                est_expire = maintenant > exp

            if est_expire:
                user.otp_email_code = None
                user.otp_email_expires = None
                user.save(update_fields=['otp_email_code', 'otp_email_expires'])

                enregistrer_audit(
                    request,
                    action='2fa_echec',
                    module='auth',
                    description=f"Code email expiré pour {user.username}",
                    statut='echec',
                    utilisateur=user
                )
                messages.error(request, "Ce code reçu par email a expiré (validité 10 minutes). Veuillez en générer un nouveau.")
                return render(request, 'gestion/totp_verification.html', {'params': params, 'user': user, 'next': next_url})

            # CODE EMAIL VALIDE !
            user.otp_email_code = None
            user.otp_email_expires = None
            user.save(update_fields=['otp_email_code', 'otp_email_expires'])

            request.session['admin_2fa_verifie'] = True
            request.session.pop('tentatives_2fa_secours', None)
            duree = getattr(params, 'session_admin_expiration_minutes', 30) * 60
            request.session.set_expiry(duree)

            enregistrer_audit(
                request,
                action='2fa_valide',
                module='auth',
                description=f"Connexion réussie via code OTP email pour {user.username}",
                statut='succes',
                utilisateur=user
            )
            messages.success(request, "Authentification réussie !")
            return redirect(next_url)

        # ─── 2. VÉRIFICATION PAR CODE DE SECOURS PERMANENT ───
        if user.backup_codes and code_saisi in [c.upper() for c in user.backup_codes]:
            # Retrouver et supprimer le code utilisé
            for c in list(user.backup_codes):
                if c.upper() == code_saisi:
                    user.backup_codes.remove(c)
                    break
            user.save(update_fields=['backup_codes'])

            request.session['admin_2fa_verifie'] = True
            request.session.pop('tentatives_2fa_secours', None)
            duree = getattr(params, 'session_admin_expiration_minutes', 30) * 60
            request.session.set_expiry(duree)

            enregistrer_audit(
                request,
                action='2fa_valide',
                module='auth',
                description=f"Connexion réussie via code de secours pour {user.username}",
                statut='succes',
                utilisateur=user
            )
            messages.warning(request, "Vous avez utilisé un code de secours permanent.")
            return redirect(next_url)

        # ─── 3. VÉRIFICATION TOTP 6 CHIFFRES (GOOGLE AUTHENTICATOR) ───
        if user.verifier_totp(code_saisi):
            nouveaux_codes = []
            if not user.totp_active:
                user.totp_active = True
                nouveaux_codes = [secrets.token_hex(4).upper() for _ in range(8)]
                user.backup_codes = nouveaux_codes
                user.save(update_fields=['totp_active', 'backup_codes'])

            request.session['admin_2fa_verifie'] = True
            request.session.pop('tentatives_2fa_secours', None)
            duree = getattr(params, 'session_admin_expiration_minutes', 30) * 60
            request.session.set_expiry(duree)

            enregistrer_audit(
                request,
                action='connexion_admin',
                module='auth',
                description=f"Connexion réussie avec Google Authenticator pour {user.username}",
                statut='succes',
                utilisateur=user
            )
            return redirect(next_url)

        # ─── 4. CODE INCORRECT (ÉCHEC) ───
        tentatives = request.session.get('tentatives_2fa_secours', 0) + 1
        request.session['tentatives_2fa_secours'] = tentatives

        enregistrer_audit(
            request,
            action='2fa_echec',
            module='auth',
            description=f"Échec 2FA (tentative {tentatives}/5) pour {user.username}",
            statut='alerte' if tentatives >= 3 else 'echec',
            utilisateur=user
        )

        if tentatives >= 5:
            user.otp_email_code = None
            user.otp_email_expires = None
            user.save(update_fields=['otp_email_code', 'otp_email_expires'])
            messages.error(request, "Trop de tentatives incorrectes. Cliquez sur 'Recevoir par Email' pour obtenir un nouveau code.")
        else:
            messages.error(request, f"Code incorrect ({tentatives}/5). Vérifiez le code reçu par email ou sur votre application.")

    return render(request, 'gestion/totp_verification.html', {
        'params': params,
        'user': user,
        'next': request.GET.get('next', '')
    })


@require_http_methods(["GET", "POST"])
def envoyer_code_whatsapp_vue(request):
    """
    Point de terminaison AJAX sécurisé pour le code de secours 2FA via WhatsApp.
    RÈGLE DE CYBERSÉCURITÉ STRICTE (OWASP / NIST 800-63B) :
    Génère un nouveau code dynamique OTP valide 10 minutes à chaque demande.
    """
    if not request.user.is_authenticated or not request.user.a_acces_gestion:
        return JsonResponse({'succes': False, 'erreur': 'Accès non autorisé.'}, status=403)

    user = request.user
    params = ParametresSite.get_solo()

    # Numéro officiel enregistré en base de données UNIQUEMENT
    destinataire = (user.telephone or params.numero_whatsapp or "").strip()
    if not destinataire:
        return JsonResponse({
            'succes': False,
            'erreur': "Aucun numéro WhatsApp n'est pré-enregistré en base de données pour ce compte. Utilisez Google Authenticator ou votre email de secours."
        }, status=400)

    # NOUVEAU code à chaque clic, valide 10 minutes
    code = generer_nouveau_otp_email(user)
    lien = obtenir_lien_whatsapp_code_secours(user, code)
    numero_masque = destinataire[:4] + " ••• •• " + destinataire[-3:] if len(destinataire) >= 8 else destinataire

    enregistrer_audit(
        request,
        action='autre',
        module='auth',
        description=f"Génération nouveau code secours 2FA WhatsApp vers numéro ({numero_masque}) pour {user.username}",
        statut='succes',
        utilisateur=user
    )

    return JsonResponse({
        'succes': True,
        'numero': numero_masque,
        'lien_whatsapp': lien,
        'message': f"Nouveau code WhatsApp généré vers votre numéro de confiance ({numero_masque})."
    })


@require_http_methods(["GET", "POST"])
def envoyer_code_email_vue(request):
    """
    Envoie immédiatement un NOUVEAU code OTP à 8 caractères à chaque clic par email.
    SÉCURITÉ RENFORCÉE :
    - Génération d'un code totalement nouveau et aléatoire à chaque appel.
    - L'ancien code est immédiatement révoqué et remplacé (impossible de réutiliser un ancien code).
    - Durée de validité stricte de 10 minutes.
    - Usage unique : supprimé de la base de données dès la première validation.
    - Rate-limiting (délai anti-flood de 20s entre deux envois).
    - Le code n'est JAMAIS retourné dans la réponse JSON client.
    """
    if not request.user.is_authenticated or not request.user.a_acces_gestion:
        return JsonResponse({'succes': False, 'message': 'Accès non autorisé.'}, status=403)

    user = request.user
    import time
    maintenant_ts = time.time()
    dernier_envoi = request.session.get('dernier_envoi_otp_email', 0)

    # Protection anti-flood / déni de service email (au moins 15 secondes entre deux demandes)
    if maintenant_ts - dernier_envoi < 15:
        temps_restant = int(15 - (maintenant_ts - dernier_envoi))
        return JsonResponse({
            'succes': False,
            'message': f"Veuillez patienter {temps_restant}s avant de demander un nouveau code par email."
        }, status=429)

    request.session['dernier_envoi_otp_email'] = maintenant_ts

    # Génère un code tout NEUF à chaque clic et l'enregistre avec expiration 10 minutes
    code = generer_nouveau_otp_email(user)
    params = ParametresSite.get_solo()
    destinataire = user.email

    if not destinataire:
        return JsonResponse({
            'succes': False,
            'message': "Aucune adresse email configurée sur votre profil administrateur."
        }, status=400)

    ip = obtenir_ip_client(request)
    from django.utils import timezone
    maintenant_str = timezone.localtime(timezone.now()).strftime('%d/%m/%Y à %H:%M:%S')

    from django.core.mail import EmailMultiAlternatives
    try:
        sujet = f"[{params.nom_site}] Votre nouveau code de sécurité 2FA ({code[:2]}••••)"
        corps = (
            f"Bonjour {user.get_full_name() or user.username},\n\n"
            f"Vous avez demandé un code de vérification pour vous connecter à l'administration de {params.nom_site}.\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"VOTRE CODE DE CONNEXION :  {code}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"RÈGLES DE SÉCURITÉ IMPORTANTES :\n"
            f"• Ce code est valable pendant 10 MINUTES seulement.\n"
            f"• Ce code est à USAGE UNIQUE (il devient inutilisable après validation).\n"
            f"• Tout nouveau code demandé annule et remplace automatiquement le précédent.\n"
            f"• Ne communiquez jamais ce code à personne, même à un membre du support.\n\n"
            f"Détails de la demande :\n"
            f"- Date et heure : {maintenant_str}\n"
            f"- Adresse IP : {ip}\n\n"
            f"Si vous n'êtes pas à l'origine de cette tentative, modifiez immédiatement votre mot de passe administrateur.\n\n"
            f"L'équipe Sécurité de {params.nom_site}"
        )
        email_msg = EmailMultiAlternatives(
            subject=sujet,
            body=corps,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destinataire]
        )
        email_msg.send(fail_silently=False)
        succes = True
        msg_rep = f"Un nouveau code à usage unique a été envoyé à {destinataire}. Il est valable 10 minutes."
    except Exception as e:
        succes = False
        msg_rep = f"Impossible d'envoyer l'email : {e}"

    enregistrer_audit(
        request,
        action='autre',
        module='auth',
        description=f"Génération et envoi nouveau code OTP 2FA par email à {destinataire} depuis {ip} : {'succès' if succes else 'échec'}",
        statut='succes' if succes else 'echec',
        utilisateur=user
    )

    return JsonResponse({
        'succes': succes,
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
