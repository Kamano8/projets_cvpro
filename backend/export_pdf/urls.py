from django.urls import path
from . import views


app_name = 'export_pdf'

urlpatterns = [
    path('<int:cv_id>/', views.exporter_pdf, name='exporter_pdf'),
    path('<int:cv_id>/telecharger/', views.telecharger_pdf, name='telecharger_pdf'),
    path('<int:cv_id>/historique/', views.historique_exports, name='historique_exports'),
]
