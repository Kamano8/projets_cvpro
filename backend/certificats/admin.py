from django.contrib import admin

from .models import Formation, DiplomeTemplate, Diplome

@admin.register(Formation)
class FormationAdmin(admin.ModelAdmin):
    list_display = ("id", "nom", "organisme", "formateur", "date_creation", "date_session")
    search_fields = ("nom", "formateur__username")
    list_filter = ("date_creation", "date_session")

@admin.register(DiplomeTemplate)
class DiplomeTemplateAdmin(admin.ModelAdmin):
    list_display = ("id", "formation", "mode", "nom_modele_html")
    list_filter = ("mode",)
    search_fields = ("nom_modele_html",)

@admin.register(Diplome)
class DiplomeAdmin(admin.ModelAdmin):
    list_display = ("id", "formation", "etudiant_prenom", "etudiant_nom", "numero_serie", "date_generation", "email_envoye")
    list_filter = ("date_generation", "email_envoye")
    search_fields = ("etudiant_prenom", "etudiant_nom", "numero_serie")
