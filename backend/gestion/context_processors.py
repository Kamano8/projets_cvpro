"""
Context Processors pour injecter les Paramètres du site dans tous les templates ValoraPro.
"""

from .models import ParametresSite


def parametres_site_processor(request):
    """
    Rend disponible la variable `parametres_site` dans l'ensemble des templates.
    Utilise le cache optimisé via ParametresSite.get_solo().
    """
    try:
        params = ParametresSite.get_solo()
    except Exception:
        params = None

    return {
        'parametres_site': params,
    }
