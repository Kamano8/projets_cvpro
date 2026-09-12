from django.urls import path, re_path
from . import views


app_name = 'cv'

urlpatterns = [
    # Pages principales
    path('', views.accueil, name='accueil'),
    path('tableau-de-bord/', views.tableau_de_bord, name='tableau_de_bord'),
    path('mes-cv/', views.liste_cv, name='liste_cv'),
    re_path(r'^cv/?$', views.liste_cv, name='cv_liste_alias'),
    path('cv/nouveau/', views.creer_cv, name='creer_cv'),
    path('cv/<int:pk>/', views.detail_cv, name='detail_cv'),
    path('cv/<int:pk>/editeur/', views.editeur_cv, name='editeur'),
    path('cv/<int:pk>/modifier/', views.modifier_cv, name='modifier_cv'),
    path('cv/<int:pk>/supprimer/', views.supprimer_cv, name='supprimer_cv'),

    # Prévisualisation template (pour les miniatures iframe)
    path('template/<slug:slug>/preview/', views.preview_template, name='preview_template'),
    path('cv/<int:pk>/preview/', views.preview_cv, name='preview_cv'),

    # API CV
    path('api/cv/<int:pk>/maj/', views.api_mettre_a_jour_cv, name='api_maj_cv'),
    path('api/cv/<int:pk>/photo/', views.api_upload_photo, name='api_upload_photo'),
    path('api/cv/<int:pk>/photo/supprimer/', views.api_supprimer_photo, name='api_supprimer_photo'),
    path('api/assistant-ia/', views.api_assistant_ia, name='api_assistant_ia'),

    # API Elements
    path('api/section/<int:section_id>/ajouter-element/', views.api_ajouter_element, name='api_ajouter_element'),
    path('api/element/<int:element_id>/', views.api_get_element, name='api_get_element'),
    path('api/element/<int:element_id>/modifier/', views.api_modifier_element, name='api_modifier_element'),
    path('api/element/<int:element_id>/supprimer/', views.api_supprimer_element, name='api_supprimer_element'),

    # API Competences
    path('api/cv/<int:cv_id>/competence/ajouter/', views.api_ajouter_competence, name='api_ajouter_competence'),
    path('api/competence/<int:competence_id>/modifier/', views.api_modifier_competence, name='api_modifier_competence'),
    path('api/competence/<int:competence_id>/supprimer/', views.api_supprimer_competence, name='api_supprimer_competence'),

    # API Langues
    path('api/cv/<int:cv_id>/langue/ajouter/', views.api_ajouter_langue, name='api_ajouter_langue'),
    path('api/langue/<int:langue_id>/modifier/', views.api_modifier_langue, name='api_modifier_langue'),
    path('api/langue/<int:langue_id>/supprimer/', views.api_supprimer_langue, name='api_supprimer_langue'),

    # API Hobbies
    path('api/cv/<int:cv_id>/hobbie/ajouter/', views.api_ajouter_hobbie, name='api_ajouter_hobbie'),
    path('api/hobbie/<int:hobbie_id>/modifier/', views.api_modifier_hobbie, name='api_modifier_hobbie'),
    path('api/hobbie/<int:hobbie_id>/supprimer/', views.api_supprimer_hobbie, name='api_supprimer_hobbie'),

    # API Social
    path('api/cv/<int:cv_id>/social/ajouter/', views.api_ajouter_social, name='api_ajouter_social'),
    path('api/social/<int:social_id>/supprimer/', views.api_supprimer_social, name='api_supprimer_social'),
]
