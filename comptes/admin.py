from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    """
    Configuration de l'administration pour le modèle Utilisateur.
    """
    list_display = ('username', 'email', 'first_name', 'last_name', 'est_premium', 'date_inscription')
    list_filter = ('est_premium', 'is_staff', 'is_active', 'date_inscription')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_inscription',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('telephone', 'adresse', 'ville', 'code_postal', 'pays', 'date_naissance', 'est_premium')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('telephone', 'adresse', 'ville', 'code_postal', 'pays', 'date_naissance', 'est_premium')
        }),
    )