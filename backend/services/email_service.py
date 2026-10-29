import os
import logging
from django.core.mail import EmailMessage
from django.conf import settings

from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def recharger_config_email():
    """Recharge à chaud le fichier .env pour prendre en compte les changements sans redémarrer Django."""
    try:
        base_dir = getattr(settings, 'BASE_DIR', None)
        if base_dir:
            env_file = Path(base_dir).parent / '.env'
            if env_file.exists():
                load_dotenv(env_file, override=True)
                settings.EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', getattr(settings, 'EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend'))
                settings.EMAIL_HOST = os.environ.get('EMAIL_HOST', getattr(settings, 'EMAIL_HOST', 'smtp.gmail.com'))
                settings.EMAIL_PORT = int(os.environ.get('EMAIL_PORT', getattr(settings, 'EMAIL_PORT', 587)))
                settings.EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
                settings.EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'False') == 'True'
                settings.EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '').strip()
                settings.EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '').replace(' ', '').strip()
                settings.DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL') or (
                    f'ValoraPro <{settings.EMAIL_HOST_USER}>' if settings.EMAIL_HOST_USER else 'ValoraPro <noreply@valorapro.com>'
                )
    except Exception as e:
        logger.warning("Impossible de recharger la configuration email depuis .env : %s", e)


class _FormatSafe(dict):
    """Dictionnaire qui retourne '{clé}' au lieu de lever KeyError pour les clés manquantes."""
    def __missing__(self, key):
        return f'{{{key}}}'


def envoyer_email_diplome(diplome, formation):
    """
    Envoie le certificat PDF d'un diplôme par email à l'étudiant.
    Lève une exception en cas d'échec (à gérer par l'appelant).
    """
    # Recharger la configuration email à chaud depuis .env
    recharger_config_email()

    template = formation.template_diplome

    # Vérification PDF présent et accessible
    if not diplome.fichier_pdf or not diplome.fichier_pdf.name:
        raise ValueError("Aucun fichier PDF associé à ce diplôme.")

    try:
        pdf_path = diplome.fichier_pdf.path
    except Exception:
        raise ValueError("Chemin du fichier PDF introuvable.")

    if not os.path.exists(pdf_path):
        raise ValueError(f"Le fichier PDF est introuvable sur le disque : {pdf_path}")

    # Vérification configuration email (uniquement si SMTP réel est activé)
    if 'smtp' in getattr(settings, 'EMAIL_BACKEND', '').lower():
        if not settings.EMAIL_HOST_USER:
            raise ValueError(
                "Adresse email expéditeur non configurée. "
                "Définissez EMAIL_HOST_USER dans le fichier .env"
            )
        if not settings.EMAIL_HOST_PASSWORD:
            raise ValueError(
                "Mot de passe email non configuré. "
                "Définissez EMAIL_HOST_PASSWORD dans le fichier .env"
            )

    # Détection automatique en temps réel de toute modification dans les paramètres
    try:
        formation.refresh_from_db()
    except Exception:
        pass

    try:
        if getattr(formation, 'template_diplome', None):
            formation.template_diplome.refresh_from_db()
    except Exception:
        pass

    template = formation.template_diplome

    # Récupération des informations fraîches du formateur (SaaS multi-tenant)
    formateur = getattr(formation, 'formateur', None)
    nom_formateur = "ValoraPro"
    reply_to = []

    if formateur:
        try:
            formateur.refresh_from_db()
        except Exception:
            pass

        nom_complet = formateur.get_full_name().strip() if hasattr(formateur, 'get_full_name') else ''
        nom_formateur = nom_complet if nom_complet else (getattr(formateur, 'username', '') or "ValoraPro")
        if getattr(formateur, 'email', None) and formateur.email.strip():
            reply_to = [f'"{nom_formateur}" <{formateur.email.strip()}>']

    variables = _FormatSafe(
        prenom=diplome.etudiant_prenom,
        nom=diplome.etudiant_nom,
        formation=formation.nom,
        formateur=nom_formateur,
        email_formateur=formateur.email.strip() if formateur and getattr(formateur, 'email', None) else '',
    )
    subject = template.sujet_email.format_map(variables)
    message = template.corps_email.format_map(variables)

    # Extraction de l'adresse technique d'envoi du serveur SaaS
    raw_from = getattr(settings, 'DEFAULT_FROM_EMAIL', '') or getattr(settings, 'EMAIL_HOST_USER', '')
    if '<' in raw_from and '>' in raw_from:
        technical_email = raw_from.split('<')[1].split('>')[0].strip()
    elif raw_from:
        technical_email = raw_from.strip()
    else:
        technical_email = 'noreply@valorapro.com'

    # Entête From personnalisé : "Amadou Kamano" <adresse_technique>
    from_header = f'"{nom_formateur}" <{technical_email}>'

    logger.info(
        "Envoi email certificat : From=%s (Reply-To=%s) -> To=%s (PDF: %s)",
        from_header, reply_to, diplome.etudiant_email, pdf_path
    )

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=from_header,
        to=[diplome.etudiant_email],
        reply_to=reply_to if reply_to else None,
    )
    email.attach_file(pdf_path)

    try:
        email.send(fail_silently=False)
    except Exception as e:
        err_msg = str(e)
        if "Connection unexpectedly closed" in err_msg or "535" in err_msg or "BadCredentials" in err_msg or "Username and Password not accepted" in err_msg:
            raise RuntimeError(
                "Identifiants SMTP rejetés par le serveur (535 Bad Credentials). "
                "Pour Gmail, activez la validation en 2 étapes sur votre compte Google et générez un mot de passe d'application sur "
                "https://myaccount.google.com/apppasswords puis mettez à jour EMAIL_HOST_PASSWORD dans le fichier .env"
            )
        elif "timed out" in err_msg.lower() or "timeout" in err_msg.lower():
            raise RuntimeError("Délai d'attente dépassé (timeout) lors de la connexion au serveur SMTP.")
        raise

    logger.info("Email envoyé avec succès à %s", diplome.etudiant_email)


def envoyer_tous_les_emails(formation):
    """
    Envoie par email les certificats générés pour une formation.
    Retourne (count_ok, erreurs) : nombre d'emails envoyés, nombre d'échecs.
    """
    diplomes = formation.diplomes.exclude(fichier_pdf='')

    count = 0
    erreurs = 0

    for diplome in diplomes:
        if not diplome.fichier_pdf:
            continue
        if diplome.email_envoye:
            continue

        try:
            envoyer_email_diplome(diplome, formation)
            diplome.email_envoye = True
            diplome.email_erreur = ''
            diplome.save(update_fields=['email_envoye', 'email_erreur'])
            count += 1
        except Exception as e:
            logger.error("Échec envoi email pour %s : %s", diplome.etudiant_email, str(e))
            diplome.email_erreur = str(e)[:499]
            diplome.save(update_fields=['email_erreur'])
            erreurs += 1

    return count, erreurs
