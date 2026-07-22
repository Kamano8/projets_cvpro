from django.contrib import admin
from .models import TemplateCV


@admin.register(TemplateCV)
class TemplateCVAdmin(admin.ModelAdmin):
    list_display = ['nom', 'categorie', 'est_premium', 'est_actif', 'date_creation']
    list_filter = ['categorie', 'est_premium', 'est_actif']
    search_fields = ['nom', 'description']
    prepopulated_fields = {'slug': ('nom',)}