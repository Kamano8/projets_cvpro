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
                    f'CVPro <{settings.EMAIL_HOST_USER}>' if settings.EMAIL_HOST_USER else 'CVPro <noreply@CVPro.com>'
                )
    except Exception as e:
        logger.warning("Impossible de recharger la configuration email depuis .env : %s", e)




def envoyer_email_bienvenue(user, request=None):
    """
    Envoie un email de félicitations et de bienvenue au nouvel utilisateur.
    Formaté en HTML responsive riche avec alternative en texte brut.
    Ne bloque pas l'inscription en cas d'erreur réseau / SMTP.
    """
    if not getattr(user, 'email', None) or not user.email.strip():
        logger.warning("Impossible d'envoyer l'email de bienvenue : utilisateur %s sans email.", getattr(user, 'username', 'inconnu'))
        return False

    recharger_config_email()

    try:
        from gestion.models import ParametresSite
        params = ParametresSite.get_solo()
        nom_site = params.nom_site or "ValoraPro"
        email_support = params.email_support or settings.DEFAULT_FROM_EMAIL
    except Exception:
        nom_site = "ValoraPro"
        email_support = getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@valorapro.com')

    prenom = (user.first_name or user.username).capitalize()
    nom = (user.last_name or '').upper()
    nom_complet = f"{prenom} {nom}".strip()

    if request:
        base_url = request.build_absolute_uri('/')[:-1]
    else:
        base_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8100').rstrip('/')

    lien_connexion = f"{base_url}/comptes/connexion/"
    lien_cv = f"{base_url}/cv/"

    sujet = f"🎉 Félicitations et bienvenue sur {nom_site}, {prenom} !"

    corps_texte = f"""Bonjour {nom_complet},

Félicitations ! Votre compte sur {nom_site} a été créé avec succès.

Nous sommes ravis de vous compter parmi nos membres. Vous avez désormais accès à l'ensemble de nos outils professionnels :
• Plus de 32 modèles de CV uniques et modernes adaptés à chaque profil
• Éditeur en temps réel haute performance et personnalisation avancée
• Export PDF haute définition prêt à l'emploi

Accédez dès maintenant à votre espace pour concevoir votre premier document :
{lien_cv}

Vos identifiants de compte :
• Identifiant : {user.username}
• Adresse email : {user.email}

Si vous avez la moindre question, n'hésitez pas à nous contacter à {email_support}.

À très bientôt,
L'équipe {nom_site}
"""

    corps_html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{sujet}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #0c1017; font-family: 'Segoe UI', Helvetica, Arial, sans-serif; color: #334155;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #0c1017; padding: 30px 15px;">
        <tr>
            <td align="center">
                <table role="presentation" width="100%" style="max-width: 620px; background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.35);">
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0a0e17 100%); padding: 40px 30px; text-align: center; border-bottom: 3px solid #d4af37;">
                            <div style="display: inline-block; padding: 4px 14px; background: rgba(212, 175, 55, 0.15); border: 1px solid rgba(212, 175, 55, 0.4); border-radius: 20px; color: #ffd700; font-size: 11px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; margin-bottom: 12px;">
                                BIENVENUE DANS VOTRE ESPACE
                            </div>
                            <h1 style="margin: 0; color: #ffffff; font-size: 26px; font-weight: 800; letter-spacing: 1px;">
                                {nom_site}
                            </h1>
                            <p style="margin: 8px 0 0 0; color: #94a3b8; font-size: 13px;">
                                Plateforme Professionnelle de Création de CV d'Excellence
                            </p>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 35px 32px 25px 32px;">
                            <h2 style="margin: 0 0 16px 0; color: #0f172a; font-size: 20px; font-weight: 700;">
                                Félicitations {prenom} ! 🎉
                            </h2>
                            <p style="margin: 0 0 18px 0; font-size: 14.5px; line-height: 1.65; color: #475569;">
                                Votre compte a été créé avec succès. Toute l'équipe de <strong>{nom_site}</strong> vous félicite et vous souhaite la bienvenue pour sublimer votre profil et vos réussites professionnelles.
                            </p>

                            <table role="presentation" width="100%" style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; margin: 20px 0; padding: 16px 20px;">
                                <tr>
                                    <td>
                                        <div style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px;">
                                            VOS INFORMATIONS DE CONNEXION
                                        </div>
                                        <div style="font-size: 14px; color: #0f172a; margin-bottom: 5px;">
                                            <strong>Identifiant :</strong> {user.username}
                                        </div>
                                        <div style="font-size: 14px; color: #0f172a;">
                                            <strong>Email :</strong> {user.email}
                                        </div>
                                    </td>
                                </tr>
                            </table>

                            <div style="font-size: 14px; font-weight: 700; color: #0f172a; margin: 24px 0 12px 0;">
                                Vos fonctionnalités à disposition :
                            </div>

                            <table role="presentation" width="100%" style="margin-bottom: 25px;">
                                <tr>
                                    <td style="padding: 8px 0; font-size: 13.5px; line-height: 1.5; color: #334155;">
                                        ✨ <strong>32 Modèles de CV Uniques :</strong> Étudiants, Modernes ou Professionnels adaptés à chaque étape de votre carrière.
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding: 8px 0; font-size: 13.5px; line-height: 1.5; color: #334155;">
                                        🎨 <strong>Personnalisation Totale :</strong> Choix des palettes de couleurs, typographies soignées et agencements dynamiques.
                                    </td>
                                </tr>
                                <tr>
                                    <td style="padding: 8px 0; font-size: 13.5px; line-height: 1.5; color: #334155;">
                                        ⚡ <strong>Export PDF HD :</strong> Impression et téléchargement optimisés aux standards de recrutement internationaux.
                                    </td>
                                </tr>
                            </table>

                            <div style="text-align: center; margin: 30px 0 20px 0;">
                                <a href="{lien_cv}" target="_blank" style="display: inline-block; background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; text-decoration: none; padding: 13px 32px; border-radius: 6px; font-size: 14px; font-weight: 700; letter-spacing: 0.5px; box-shadow: 0 4px 12px rgba(37,99,235,0.35);">
                                    Accéder à mon espace →
                                </a>
                            </div>
                        </td>
                    </tr>
                    <tr>
                        <td style="background-color: #f1f5f9; padding: 22px 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                            <p style="margin: 0 0 6px 0; font-size: 12px; color: #64748b;">
                                Besoin d'aide ? Écrivez-nous à <a href="mailto:{email_support}" style="color: #2563eb; text-decoration: none;">{email_support}</a>
                            </p>
                            <p style="margin: 0; font-size: 11px; color: #94a3b8;">
                                © {nom_site} — Tous droits réservés.
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

    raw_from = getattr(settings, 'DEFAULT_FROM_EMAIL', '') or getattr(settings, 'EMAIL_HOST_USER', '')
    if '<' in raw_from and '>' in raw_from:
        technical_email = raw_from.split('<')[1].split('>')[0].strip()
    elif raw_from:
        technical_email = raw_from.strip()
    else:
        technical_email = 'noreply@valorapro.com'

    from_header = f'"{nom_site}" <{technical_email}>'

    try:
        from django.core.mail import EmailMultiAlternatives
        email_msg = EmailMultiAlternatives(
            subject=sujet,
            body=corps_texte,
            from_email=from_header,
            to=[user.email.strip()],
            reply_to=[email_support] if email_support else None
        )
        email_msg.attach_alternative(corps_html, "text/html")
        email_msg.send(fail_silently=False)
        logger.info("Email de bienvenue envoyé avec succès à %s", user.email)
        return True
    except Exception as e:
        logger.error("Erreur lors de l'envoi de l'email de bienvenue à %s : %s", user.email, str(e))
        return False

