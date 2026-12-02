from django.urls import path
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from . import views
from .forms import ConnexionForm


app_name = 'comptes'

urlpatterns = [
    path('inscription/', views.inscription, name='inscription'),
    path('connexion/', views.connexion_vue, name='connexion'),
    path('mot-de-passe/oublie/', views.UserPasswordResetView.as_view(
        success_url=reverse_lazy('comptes:password_reset_done'),
    ), name='password_reset'),
    path('mot-de-passe/oublie/termine/', auth_views.PasswordResetDoneView.as_view(
        template_name='comptes/password_reset_status.html',
        extra_context={'reset_complete': False},
    ), name='password_reset_done'),
    path('mot-de-passe/reinitialiser/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='comptes/password_reset_confirm.html',
        success_url=reverse_lazy('comptes:password_reset_complete'),
    ), name='password_reset_confirm'),
    path('mot-de-passe/reinitialiser/termine/', auth_views.PasswordResetCompleteView.as_view(
        template_name='comptes/password_reset_status.html',
        extra_context={'reset_complete': True},
    ), name='password_reset_complete'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    path('profil/', views.profil, name='profil'),
    path('changer-theme/', views.changer_theme, name='changer_theme'),
]
