"""
Service utilitaire pour le Journal d'Audit et la traçabilité de sécurité.
Fournit une méthode simple et infaillible pour journaliser toute action.
"""

import logging
from .models import JournalAudit

logger = logging.getLogger('gestion.audit')


def obtenir_ip_client(request):
    """Extrait l'adresse IP réelle du client en gérant les proxys inverses."""
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def obtenir_user_agent(request):
    """Extrait le User-Agent tronqué à 500 caractères."""
    if not request:
        return ""
    return request.META.get('HTTP_USER_AGENT', '')[:500]


def enregistrer_audit(
    request=None,
    action='autre',
    module='systeme',
    description='',
    statut='succes',
    utilisateur=None,
    cible_utilisateur=None,
    motif_justification='',
    donnees_avant=None,
    donnees_apres=None
):
    """
    Enregistre une entrée dans le Journal d'Audit immuable.
    Infaillible : ne fait jamais planter l'application appelante si l'audit échoue.
    """
    try:
        user = utilisateur
        if not user and request and hasattr(request, 'user') and request.user.is_authenticated:
            user = request.user

        ip = obtenir_ip_client(request)
        ua = obtenir_user_agent(request)

        entree = JournalAudit.objects.create(
            utilisateur=user,
            action=action,
            module=module,
            description=description,
            statut=statut,
            cible_utilisateur=cible_utilisateur,
            motif_justification=motif_justification,
            ip_adresse=ip,
            user_agent=ua,
            donnees_avant=donnees_avant,
            donnees_apres=donnees_apres
        )
        return entree
    except Exception as e:
        logger.error("Impossible d'enregistrer l'entrée d'audit : %s", e, exc_info=True)
        return None
