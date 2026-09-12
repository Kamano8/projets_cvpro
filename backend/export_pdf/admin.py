from django.contrib import admin
from .models import ExportPDF


@admin.register(ExportPDF)
class ExportPDFAdmin(admin.ModelAdmin):
    list_display = ['cv', 'utilisateur', 'date_export', 'est_reussi']
    list_filter = ['est_reussi', 'date_export']
    search_fields = ['cv__titre', 'utilisateur__username']
    date_hierarchy = 'date_export'
