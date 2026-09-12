from django.urls import path
from . import views


app_name = 'export_pdf'

urlpatterns = [
    path('<int:cv_id>/', views.exporter_pdf, name='exporter_pdf'),
]
