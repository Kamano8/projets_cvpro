from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import ConnexionForm


app_name = 'comptes'

urlpatterns = [
    path('inscription/', views.inscription, name='inscription'),
    path('connexion/', views.connexion_vue, name='connexion'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    path('profil/', views.profil, name='profil'),
    path('changer-theme/', views.changer_theme, name='changer_theme'),
]
