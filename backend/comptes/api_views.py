"""
Vues API — App Comptes (authentification REST)
==============================================
Endpoints :
  POST /api/v1/auth/inscription/         → Créer un compte
  POST /api/v1/auth/connexion/           → Obtenir une paire de tokens JWT
  POST /api/v1/auth/token/refresh/       → Rafraîchir le token d'accès
  GET  /api/v1/auth/profil/              → Lire le profil
  PUT  /api/v1/auth/profil/              → Modifier le profil
  POST /api/v1/auth/changer-password/   → Changer le mot de passe
"""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from core.responses import succes, erreur
from .serializers import (
    InscriptionSerializer,
    ProfilUtilisateurSerializer,
    ChangerMotDePasseSerializer,
)

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def api_inscription(request):
    """
    Crée un nouveau compte utilisateur et retourne une paire de tokens JWT.
    """
    serializer = InscriptionSerializer(data=request.data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()
    refresh = RefreshToken.for_user(user)

    # Envoi de l'email de félicitations et bienvenue
    try:
        from services.email_service import envoyer_email_bienvenue
        envoyer_email_bienvenue(user, request=request)
    except Exception:
        pass

    return succes(
        "Compte créé avec succès. Bienvenue sur CVPro !",
        data={
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': ProfilUtilisateurSerializer(user).data,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET', 'PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def api_profil(request):
    """
    GET  → Retourne le profil de l'utilisateur connecté.
    PUT  → Met à jour le profil complet.
    PATCH → Met à jour partiellement le profil.
    """
    user = request.user

    if request.method == 'GET':
        serializer = ProfilUtilisateurSerializer(user)
        return succes(data=serializer.data)

    partial = request.method == 'PATCH'
    serializer = ProfilUtilisateurSerializer(user, data=request.data, partial=partial)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    serializer.save()
    return succes("Profil mis à jour avec succès.", data=serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_changer_password(request):
    """
    Change le mot de passe en vérifiant d'abord l'ancien.
    """
    serializer = ChangerMotDePasseSerializer(data=request.data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = request.user
    if not user.check_password(serializer.validated_data['ancien_password']):
        return erreur("Ancien mot de passe incorrect.", status=status.HTTP_400_BAD_REQUEST)

    user.set_password(serializer.validated_data['nouveau_password'])
    user.save()

    # Générer de nouveaux tokens pour ne pas déconnecter l'utilisateur
    refresh = RefreshToken.for_user(user)
    return succes(
        "Mot de passe modifié avec succès.",
        data={
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }
    )
