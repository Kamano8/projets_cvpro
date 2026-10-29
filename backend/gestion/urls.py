"""
Routage d'URL pour l'espace d'administration ValoraPro (/gestion/).
"""

from django.urls import path
from . import views_auth, views_dashboard, views_parametres, views_journal, views_utilisateurs, views_modules

app_name = 'gestion'

urlpatterns = [
    # Tableau de bord principal
    path('', views_dashboard.dashboard_vue, name='dashboard'),

    # Authentification & 2FA
    path('connexion/', views_auth.connexion_admin_vue, name='connexion'),
    path('2fa/', views_auth.verification_2fa_vue, name='verification_2fa'),
    path('deconnexion/', views_auth.deconnexion_admin_vue, name='deconnexion'),

    # Annuaire & Fiche Utilisateur (Détails activités, CVs, Certificats, Modération)
    path('utilisateurs/', views_utilisateurs.liste_utilisateurs_vue, name='liste_utilisateurs'),
    path('utilisateurs/<int:user_id>/', views_utilisateurs.fiche_utilisateur_vue, name='fiche_utilisateur'),
    path('utilisateurs/<int:user_id>/action/', views_utilisateurs.action_utilisateur_vue, name='action_utilisateur'),
    path('utilisateurs/<int:user_id>/consulter-contenu/', views_utilisateurs.consulter_contenu_prive_vue, name='consulter_contenu_prive'),

    # Modules & Feature Flags & Modèles
    path('modules/', views_modules.liste_modules_vue, name='liste_modules'),
    path('modules/<int:module_id>/toggle/', views_modules.toggle_module_vue, name='toggle_module'),

    # Paramètres de la plateforme (Singleton & Canaux de contact)
    path('parametres/', views_parametres.parametres_site_vue, name='parametres'),

    # Journal d'audit immuable
    path('journal/', views_journal.journal_audit_vue, name='journal_audit'),
]
