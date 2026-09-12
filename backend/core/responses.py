from rest_framework.response import Response


class ApiResponse:
    """
    Format standardisé pour toutes les réponses de l'API.
    """
    @staticmethod
    def success(data=None, message="", status=200):
        return Response({
            "success": True,
            "message": message,
            "data": data,
            "errors": None
        }, status=status)

    @staticmethod
    def error(message="Une erreur est survenue", errors=None, status=400):
        return Response({
            "success": False,
            "message": message,
            "data": None,
            "errors": errors
        }, status=status)


# --- Raccourcis fonctionnels ---

def succes(message="", data=None, status=200):
    """Raccourci pour ApiResponse.success()."""
    return Response({
        "success": True,
        "message": message,
        "data": data,
        "errors": None,
    }, status=status)


def erreur(message="Une erreur est survenue", errors=None, status=400):
    """Raccourci pour ApiResponse.error()."""
    return Response({
        "success": False,
        "message": message,
        "data": None,
        "errors": errors,
    }, status=status)
