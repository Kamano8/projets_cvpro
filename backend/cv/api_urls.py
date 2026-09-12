"""
URLs API — App CV
=================
Préfixe : /api/v1/cvs/
"""

from django.urls import path
from . import api_views

urlpatterns = [
    # === CVs ===
    path('', api_views.api_cv_list_create, name='cv_list_create'),
    path('<int:pk>/', api_views.api_cv_detail, name='cv_detail'),
    path('<int:pk>/dupliquer/', api_views.api_cv_dupliquer, name='cv_dupliquer'),
    path('<int:pk>/score/', api_views.api_cv_score, name='cv_score'),
    path('<int:pk>/photo/', api_views.api_cv_photo, name='cv_photo'),

    # === Sections ===
    path('<int:cv_pk>/sections/', api_views.api_section_create, name='section_create'),
    path('sections/<int:pk>/', api_views.api_section_detail, name='section_detail'),

    # === Éléments de section ===
    path('sections/<int:section_pk>/elements/', api_views.api_element_create, name='element_create'),
    path('elements/<int:pk>/', api_views.api_element_detail, name='element_detail'),

    # === Compétences ===
    path('<int:cv_pk>/competences/', api_views.api_competence_create, name='competence_create'),
    path('competences/<int:pk>/', api_views.api_competence_detail, name='competence_detail'),

    # === Langues ===
    path('<int:cv_pk>/langues/', api_views.api_langue_create, name='langue_create'),
    path('langues/<int:pk>/', api_views.api_langue_detail, name='langue_detail'),

    # === Hobbies ===
    path('<int:cv_pk>/hobbies/', api_views.api_hobbie_create, name='hobbie_create'),
    path('hobbies/<int:pk>/', api_views.api_hobbie_detail, name='hobbie_detail'),

    # === Liens sociaux ===
    path('<int:cv_pk>/socials/', api_views.api_social_create, name='social_create'),
    path('socials/<int:pk>/', api_views.api_social_detail, name='social_detail'),

    # === Assistant IA ===
    path('ia/', api_views.api_assistant_ia, name='assistant_ia'),
]
