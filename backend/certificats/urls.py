from django.urls import path
from . import views
from . import views_assistant

app_name = 'certificats'

urlpatterns = [
    # Assistant IA de création
    path('assistant/', views_assistant.assistant_ia_vue, name='assistant_ia'),
    path('assistant/<int:brouillon_id>/', views_assistant.assistant_ia_reprendre, name='assistant_ia_reprendre'),
    path('assistant/api/upload/', views_assistant.api_assistant_upload, name='api_assistant_upload'),
    path('assistant/api/<int:brouillon_id>/corrections/', views_assistant.api_assistant_appliquer_corrections, name='api_assistant_appliquer_corrections'),
    path('assistant/api/<int:brouillon_id>/proposer-formation/', views_assistant.api_assistant_proposer_formation, name='api_assistant_proposer_formation'),
    path('assistant/api/<int:brouillon_id>/sauvegarder-formation/', views_assistant.api_assistant_sauvegarder_formation, name='api_assistant_sauvegarder_formation'),
    path('assistant/api/<int:brouillon_id>/recommander-modeles/', views_assistant.api_assistant_recommander_modeles, name='api_assistant_recommander_modeles'),
    path('assistant/api/<int:brouillon_id>/choisir-modele/', views_assistant.api_assistant_choisir_modele, name='api_assistant_choisir_modele'),
    path('assistant/api/<int:brouillon_id>/variantes-contenu/', views_assistant.api_assistant_generer_variantes_contenu, name='api_assistant_generer_variantes_contenu'),
    path('assistant/api/<int:brouillon_id>/sauvegarder-contenu/', views_assistant.api_assistant_sauvegarder_contenu, name='api_assistant_sauvegarder_contenu'),
    path('assistant/api/<int:brouillon_id>/recapitulatif/', views_assistant.api_assistant_recapitulatif, name='api_assistant_recapitulatif'),
    path('assistant/api/<int:brouillon_id>/signature/', views_assistant.api_assistant_televerser_signature, name='api_assistant_televerser_signature'),
    path('assistant/api/<int:brouillon_id>/valider-et-creer/', views_assistant.api_assistant_valider_et_creer, name='api_assistant_valider_et_creer'),
    path('assistant/api/<int:brouillon_id>/generer-batch/', views_assistant.api_assistant_generer_pdf_batch, name='api_assistant_generer_pdf_batch'),
    path('assistant/api/<int:brouillon_id>/email-test/', views_assistant.api_assistant_email_test, name='api_assistant_email_test'),

    # Vues Formations existantes
    path('', views.liste_formations, name='liste_formations'),
    path('dashboard/', views.dashboard_stats, name='dashboard_stats'),
    path('nouvelle/', views.creer_formation, name='creer_formation'),
    path('<int:formation_id>/', views.details_formation, name='details_formation'),
    path('<int:formation_id>/dashboard/', views.details_formation, name='dashboard'),
    path('<int:formation_id>/editeur/', views.editeur_certificat, name='editeur_certificat'),
    path('<int:formation_id>/galerie/', views.galerie_templates, name='galerie_templates'),
    path('<int:formation_id>/preview/<str:modele_nom>/', views.preview_certificat_template, name='preview_certificat_template'),
    path('<int:formation_id>/choisir-modele/<str:modele_nom>/', views.choisir_modele, name='choisir_modele'),
    path('<int:formation_id>/api/maj/', views.api_mettre_a_jour_certificat, name='api_maj_certificat'),
    path('<int:formation_id>/api/generer/', views.api_generer_masse, name='api_generer_masse'),
    path('<int:formation_id>/telecharger-zip/', views.telecharger_zip, name='telecharger_zip'),
    path('<int:formation_id>/telecharger-pdf-fusionne/', views.telecharger_pdf_fusionne, name='telecharger_pdf_fusionne'),
    path('<int:formation_id>/telecharger-modele-excel/', views.telecharger_modele_excel, name='telecharger_modele_excel'),
    path('<int:formation_id>/regenerer-pdfs/', views.regenerer_pdfs, name='regenerer_pdfs'),
    path('<int:formation_id>/regenerer-un-pdf/<int:diplome_id>/', views.regenerer_un_pdf, name='regenerer_un_pdf'),
    path('<int:formation_id>/envoyer-emails/', views.envoyer_certificats_email, name='envoyer_certificats_email'),
    path('<int:formation_id>/envoyer-un-email/<int:diplome_id>/', views.envoyer_un_email, name='envoyer_un_email'),
    path('<int:formation_id>/exporter-excel/', views.exporter_excel_diplomes, name='exporter_excel_diplomes'),
    path('<int:formation_id>/action-groupee/', views.action_groupee_diplomes, name='action_groupee_diplomes'),
    path('<int:formation_id>/ajouter-participant/', views.ajouter_diplome, name='ajouter_diplome'),
    path('<int:formation_id>/modifier-formation/', views.modifier_formation, name='modifier_formation'),
    path('<int:formation_id>/supprimer-formation/', views.supprimer_formation, name='supprimer_formation'),
    path('<int:formation_id>/supprimer-tous-diplomes/', views.supprimer_tous_diplomes, name='supprimer_tous_diplomes'),
    path('<int:formation_id>/supprimer/<int:diplome_id>/', views.supprimer_diplome, name='supprimer_diplome'),
    path('<int:formation_id>/modifier/<int:diplome_id>/', views.modifier_diplome, name='modifier_diplome'),
    path('<int:formation_id>/dupliquer/', views.dupliquer_formation, name='dupliquer_formation'),
    path('verify/<str:numero_serie>/', views.verifier_certificat, name='verifier_certificat'),
    path('verification/<uuid:uuid_certificat>/', views.verifier_certificat_uuid, name='verifier_certificat_uuid'),
]
