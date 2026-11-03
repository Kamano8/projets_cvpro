from django.contrib import admin
from .models import ExportPDF, PaiementTelechargement


@admin.register(ExportPDF)
class ExportPDFAdmin(admin.ModelAdmin):
    list_display = ['cv', 'utilisateur', 'date_export', 'est_reussi']
    list_filter = ['est_reussi', 'date_export']
    search_fields = ['cv__titre', 'utilisateur__username']
    date_hierarchy = 'date_export'


@admin.register(PaiementTelechargement)
class PaiementTelechargementAdmin(admin.ModelAdmin):
    list_display = ['reference_transaction', 'utilisateur', 'cv', 'operateur', 'montant', 'devise', 'statut', 'date_paiement', 'date_validation']
    list_filter = ['statut', 'operateur', 'date_paiement']
    search_fields = ['reference_transaction', 'numero_paiement', 'utilisateur__username', 'utilisateur__email', 'cv__titre']
    readonly_fields = ['reference_transaction', 'date_paiement']
    date_hierarchy = 'date_paiement'

