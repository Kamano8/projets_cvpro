"""
Routage d'URL pour l'espace d'administration ValoraPro (/gestion/).
"""

from django.urls import path
from . import views_auth, views_dashboard, views_parametres, views_journal

app_name = 'gestion'

urlpatterns = [
    # Tableau de bord principal
    path('', views_dashboard.dashboard_vue, name='dashboard'),

    # Authentification & 2FA
    path('connexion/', views_auth.connexion_admin_vue, name='connexion'),
    path('2fa/', views_auth.verification_2fa_vue, name='verification_2fa'),
    path('deconnexion/', views_auth.deconnexion_admin_vue, name='deconnexion'),

    # Paramètres de la plateforme (Singleton & Canaux de contact)
    path('parametres/', views_parametres.parametres_site_vue, name='parametres'),

    # Journal d'audit immuable
    path('journal/', views_journal.journal_audit_vue, name='journal_audit'),
]
