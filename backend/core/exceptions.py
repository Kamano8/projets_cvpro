from rest_framework.views import exception_handler
from .responses import ApiResponse

def custom_exception_handler(exc, context):
    """
    Handler global des exceptions pour renvoyer le format ApiResponse standardisé.
    """
    response = exception_handler(exc, context)

    if response is not None:
        return ApiResponse.error(
            message="Erreur de validation" if response.status_code == 400 else "Erreur",
            errors=response.data,
            status=response.status_code
        )
    
    # Exception non gérée par DRF
    return None
