from django.contrib import admin
from .models import CV, Section, ElementSection


class ElementSectionInline(admin.TabularInline):
    model = ElementSection
    extra = 1
    fields = ['titre', 'sous_titre', 'date_debut', 'date_fin', 'est_en_cours', 'ordre']


class SectionInline(admin.StackedInline):
    model = Section
    extra = 1


@admin.register(CV)
class CVAdmin(admin.ModelAdmin):
    list_display = ['titre', 'utilisateur', 'poste_recherche', 'statut', 'est_premium', 'date_modification']
    list_filter = ['statut', 'est_premium', 'date_creation']
    search_fields = ['titre', 'poste_recherche', 'utilisateur__username']
    date_hierarchy = 'date_creation'
    inlines = [SectionInline]


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['titre', 'cv', 'type_section', 'ordre']
    list_filter = ['type_section']
    search_fields = ['titre', 'cv__titre']


@admin.register(ElementSection)
class ElementSectionAdmin(admin.ModelAdmin):
    list_display = ['titre', 'section', 'date_debut', 'date_fin', 'est_en_cours', 'ordre']
    list_filter = ['est_en_cours', 'date_debut']
    search_fields = ['titre', 'section__titre']