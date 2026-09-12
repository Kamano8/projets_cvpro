"""
URLs API — App Comptes
======================
Préfixe : /api/v1/auth/
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import api_views

urlpatterns = [
    # Inscription
    path('inscription/', api_views.api_inscription, name='inscription'),

    # Connexion JWT
    path('connexion/', TokenObtainPairView.as_view(), name='connexion'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Profil
    path('profil/', api_views.api_profil, name='profil'),

    # Changement de mot de passe
    path('changer-password/', api_views.api_changer_password, name='changer_password'),
]
