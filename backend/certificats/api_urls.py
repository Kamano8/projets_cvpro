"""
URLs API — App Certificats
===========================
Préfixe : /api/v1/formations/
"""

from django.urls import path
from . import api_views

urlpatterns = [
    # Formations
    path('', api_views.api_formation_list_create, name='formation_list_create'),
    path('<int:pk>/', api_views.api_formation_detail, name='formation_detail'),

    # Diplômes
    path('<int:pk>/diplomes/', api_views.api_diplomes_list, name='diplomes_list'),
    path('<int:pk>/diplomes/generer/', api_views.api_generer_pdfs, name='generer_pdfs'),
    path('<int:pk>/diplomes/envoyer/', api_views.api_envoyer_emails, name='envoyer_emails'),
    path('<int:pk>/import-excel/', api_views.api_import_excel, name='import_excel'),

    # Vérification d'authenticité (publique)
    path('verify/<str:numero_serie>/', api_views.api_verifier_diplome, name='verifier_diplome'),
]
