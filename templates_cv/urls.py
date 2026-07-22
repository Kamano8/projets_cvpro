from django.urls import path
from . import views


app_name = 'templates_cv'

urlpatterns = [
    path('', views.liste_templates, name='liste_templates'),
]
