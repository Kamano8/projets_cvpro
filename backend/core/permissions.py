from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsOwnerOrReadOnly(BasePermission):
    """
    Permission personnalisée pour autoriser uniquement les propriétaires d'un objet à l'éditer.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        # La plupart de nos modèles ont un champ 'utilisateur'
        return getattr(obj, 'utilisateur', None) == request.user

class IsPremiumUser(BasePermission):
    """
    Permission pour les utilisateurs ayant un compte premium.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, 'est_premium', False))
