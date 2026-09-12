from django.urls import path
from . import views

app_name = 'certificats'

urlpatterns = [
    path('', views.liste_formations, name='liste_formations'),
    path('dashboard/', views.dashboard_stats, name='dashboard_stats'),
    path('nouvelle/', views.creer_formation, name='creer_formation'),
    path('<int:formation_id>/', views.details_formation, name='details_formation'),
    path('<int:formation_id>/editeur/', views.editeur_certificat, name='editeur_certificat'),
    path('<int:formation_id>/galerie/', views.galerie_templates, name='galerie_templates'),
    path('<int:formation_id>/preview/<str:modele_nom>/', views.preview_certificat_template, name='preview_certificat_template'),
    path('<int:formation_id>/choisir-modele/<str:modele_nom>/', views.choisir_modele, name='choisir_modele'),
    path('<int:formation_id>/api/maj/', views.api_mettre_a_jour_certificat, name='api_maj_certificat'),
    path('<int:formation_id>/api/generer/', views.api_generer_masse, name='api_generer_masse'),
    path('<int:formation_id>/telecharger-zip/', views.telecharger_zip, name='telecharger_zip'),
    path('<int:formation_id>/telecharger-pdf-fusionne/', views.telecharger_pdf_fusionne, name='telecharger_pdf_fusionne'),
    path('<int:formation_id>/regenerer-pdfs/', views.regenerer_pdfs, name='regenerer_pdfs'),
    path('<int:formation_id>/regenerer-un-pdf/<int:diplome_id>/', views.regenerer_un_pdf, name='regenerer_un_pdf'),
    path('<int:formation_id>/envoyer-emails/', views.envoyer_certificats_email, name='envoyer_certificats_email'),
    path('<int:formation_id>/exporter-excel/', views.exporter_excel_diplomes, name='exporter_excel_diplomes'),
    path('<int:formation_id>/supprimer-formation/', views.supprimer_formation, name='supprimer_formation'),
    path('<int:formation_id>/supprimer/<int:diplome_id>/', views.supprimer_diplome, name='supprimer_diplome'),
    path('<int:formation_id>/modifier/<int:diplome_id>/', views.modifier_diplome, name='modifier_diplome'),
    path('<int:formation_id>/dupliquer/', views.dupliquer_formation, name='dupliquer_formation'),
    path('verify/<str:numero_serie>/', views.verifier_certificat, name='verifier_certificat'),
]
