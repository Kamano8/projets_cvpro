"""
Routage d'URL pour l'espace d'administration CVPro (/gestion/).
"""

from django.urls import path
from django.urls import reverse_lazy
from django.contrib.auth import views as auth_views
from . import (
    views_auth, views_dashboard, views_parametres, views_journal,
    views_utilisateurs, views_modules, views_support, views_campagnes
)

app_name = 'gestion'

urlpatterns = [
    # Tableau de bord principal
    path('', views_dashboard.dashboard_vue, name='dashboard'),

    # Authentification & 2FA
    path('connexion/', views_auth.connexion_admin_vue, name='connexion'),
    path('mot-de-passe/oublie/', views_auth.AdminPasswordResetView.as_view(
        success_url=reverse_lazy('gestion:password_reset_done'),
    ), name='password_reset'),
    path('mot-de-passe/oublie/termine/', auth_views.PasswordResetDoneView.as_view(
        template_name='gestion/password_reset_status.html',
        extra_context={'reset_complete': False},
    ), name='password_reset_done'),
    path('mot-de-passe/reinitialiser/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='gestion/password_reset_confirm.html',
        success_url=reverse_lazy('gestion:password_reset_complete'),
    ), name='password_reset_confirm'),
    path('mot-de-passe/reinitialiser/termine/', auth_views.PasswordResetCompleteView.as_view(
        template_name='gestion/password_reset_status.html',
        extra_context={'reset_complete': True},
    ), name='password_reset_complete'),
    path('2fa/', views_auth.verification_2fa_vue, name='verification_2fa'),
    path('2fa/whatsapp/', views_auth.envoyer_code_whatsapp_vue, name='envoyer_code_whatsapp'),
    path('2fa/email-secours/', views_auth.envoyer_code_email_vue, name='envoyer_code_email'),
    path('deconnexion/', views_auth.deconnexion_admin_vue, name='deconnexion'),

    # Annuaire & Fiche Utilisateur (Détails activités, CVs, Modération)
    path('utilisateurs/', views_utilisateurs.liste_utilisateurs_vue, name='liste_utilisateurs'),
    path('utilisateurs/<int:user_id>/', views_utilisateurs.fiche_utilisateur_vue, name='fiche_utilisateur'),
    path('utilisateurs/<int:user_id>/action/', views_utilisateurs.action_utilisateur_vue, name='action_utilisateur'),
    path('utilisateurs/<int:user_id>/consulter-contenu/', views_utilisateurs.consulter_contenu_prive_vue, name='consulter_contenu_prive'),

    # Modules & Feature Flags & Modèles
    path('modules/', views_modules.liste_modules_vue, name='liste_modules'),
    path('modules/<int:module_id>/toggle/', views_modules.toggle_module_vue, name='toggle_module'),

    # Support, Assistance & Contact (Public + Admin)
    path('contact/envoyer/', views_support.creer_ticket_public_vue, name='creer_ticket_public'),
    path('support/', views_support.liste_tickets_vue, name='liste_tickets'),
    path('support/<int:ticket_id>/', views_support.detail_ticket_vue, name='detail_ticket'),

    # Messagerie & Campagnes segmentées
    path('campagnes/', views_campagnes.liste_campagnes_vue, name='liste_campagnes'),
    path('campagnes/nouvelle/', views_campagnes.creer_campagne_vue, name='creer_campagne'),
    path('campagnes/estimer-segment/', views_campagnes.estimer_segment_vue, name='estimer_segment'),
    path('campagnes/<int:campagne_id>/', views_campagnes.detail_campagne_vue, name='detail_campagne'),

    # Paramètres de la plateforme (Singleton & Canaux de contact)
    path('parametres/', views_parametres.parametres_site_vue, name='parametres'),

    # Journal d'audit immuable
    path('journal/', views_journal.journal_audit_vue, name='journal_audit'),
]

