from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
    """
    Permet l'authentification avec soit le nom d'utilisateur, soit l'adresse email.
    Supporte la casse insensible pour l'email et le nom d'utilisateur.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)

        if not username or not password:
            return None

        identifiant = username.strip()
        try:
            user = UserModel.objects.filter(
                Q(username__iexact=identifiant) | Q(email__iexact=identifiant)
            ).first()
        except Exception:
            return None

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
