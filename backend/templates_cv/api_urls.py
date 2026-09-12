"""
URLs API — App Templates CV
============================
Préfixe : /api/v1/templates/
"""

from django.urls import path
from . import api_views

urlpatterns = [
    path('', api_views.api_templates_list, name='templates_list'),
    path('<slug:slug>/', api_views.api_template_detail, name='template_detail'),
]
