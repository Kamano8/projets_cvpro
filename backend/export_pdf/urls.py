from django.urls import path
from . import views


app_name = 'export_pdf'

urlpatterns = [
    path('<int:cv_id>/', views.exporter_pdf, name='exporter_pdf'),
    path('<int:cv_id>/telecharger/', views.telecharger_pdf, name='telecharger_pdf'),
    path('<int:cv_id>/paiement/', views.paiement_telechargement, name='paiement_telechargement'),
    path('<int:cv_id>/paiement/initier/', views.initier_paiement, name='initier_paiement'),
    path('<int:cv_id>/paiement/confirmer/', views.confirmer_paiement, name='confirmer_paiement'),
    path('<int:cv_id>/paiement/retour/', views.retour_paiement, name='retour_paiement'),
    path('<int:cv_id>/historique/', views.historique_exports, name='historique_exports'),
    # Webhook Djomy – notification asynchrone de paiement
    path('djomy/webhook/', views.djomy_webhook, name='djomy_webhook'),
]
