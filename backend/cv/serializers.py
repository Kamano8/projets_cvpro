"""
Sérialiseurs — App CV
=====================
Gère la sérialisation de tous les modèles du CV :
CV, Section, ElementSection, Competence, Langue, Hobbie, SocialLink
"""

from rest_framework import serializers
from .models import CV, Section, ElementSection, Competence, Langue, Hobbie, SocialLink


class ElementSectionSerializer(serializers.ModelSerializer):
    periode_affiche = serializers.ReadOnlyField()

    class Meta:
        model = ElementSection
        fields = [
            'id', 'section', 'titre', 'sous_titre', 'description',
            'date_debut', 'date_fin', 'est_en_cours',
            'mois_debut', 'annee_debut', 'mois_fin', 'annee_fin',
            'lieu', 'pays', 'site_web',
            'niveau', 'pourcentage',
            'ordre', 'est_visible', 'periode_affiche',
        ]
        read_only_fields = ['id', 'periode_affiche']


class SectionSerializer(serializers.ModelSerializer):
    elements = ElementSectionSerializer(many=True, read_only=True)
    titre_affiche = serializers.ReadOnlyField()

    class Meta:
        model = Section
        fields = [
            'id', 'cv', 'type_section', 'titre', 'titre_personnalise',
            'description', 'ordre', 'est_visible', 'titre_affiche', 'elements',
        ]
        read_only_fields = ['id', 'titre_affiche']


class CompetenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competence
        fields = ['id', 'cv', 'nom', 'categorie', 'niveau', 'ordre']
        read_only_fields = ['id']


class LangueSerializer(serializers.ModelSerializer):
    niveau_display = serializers.CharField(source='get_niveau_display', read_only=True)

    class Meta:
        model = Langue
        fields = ['id', 'cv', 'nom', 'niveau', 'niveau_display', 'certificat', 'ordre']
        read_only_fields = ['id', 'niveau_display']


class HobbieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hobbie
        fields = ['id', 'cv', 'nom', 'icone', 'ordre']
        read_only_fields = ['id']


class SocialLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLink
        fields = ['id', 'cv', 'plateforme', 'url', 'ordre']
        read_only_fields = ['id']


class CVListSerializer(serializers.ModelSerializer):
    """Sérialiseur léger pour la liste des CVs (sans sous-ressources)."""

    nom_complet = serializers.ReadOnlyField()
    template_nom = serializers.CharField(source='template.nom', read_only=True, default=None)

    class Meta:
        model = CV
        fields = [
            'id', 'titre', 'statut', 'poste_recherche', 'nom_complet',
            'couleur_principale', 'template_nom',
            'date_creation', 'date_modification', 'nombre_vues', 'nombre_telechargements',
            'est_public',
        ]
        read_only_fields = fields


class CVDetailSerializer(serializers.ModelSerializer):
    """Sérialiseur complet pour le détail/édition d'un CV."""

    sections = SectionSerializer(many=True, read_only=True)
    competences = CompetenceSerializer(many=True, read_only=True)
    langues = LangueSerializer(many=True, read_only=True)
    hobbies = HobbieSerializer(many=True, read_only=True)
    social_links = SocialLinkSerializer(many=True, read_only=True)
    nom_complet = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    template_nom = serializers.CharField(source='template.nom', read_only=True, default=None)
    template_slug = serializers.CharField(source='template.slug', read_only=True, default=None)

    class Meta:
        model = CV
        fields = [
            'id', 'utilisateur', 'titre', 'poste_recherche', 'description',
            'prenom', 'nom', 'nom_complet', 'email', 'telephone',
            'adresse', 'ville', 'code_postal', 'pays',
            'date_naissance', 'lieu_naissance', 'nationalite', 'permis', 'etat_civil',
            'linkedin', 'site_web', 'age',
            'photo',
            'template_nom', 'template_slug',
            'couleur_principale', 'couleur_secondaire', 'couleur_entete',
            'police', 'taille_police', 'espacement_ligne',
            'espacement_paragraphes', 'espacement_sections', 'marges',
            'statut', 'est_premium', 'est_public', 'langue',
            'date_creation', 'date_modification', 'nombre_vues', 'nombre_telechargements',
            'sections', 'competences', 'langues', 'hobbies', 'social_links',
        ]
        read_only_fields = [
            'id', 'utilisateur', 'nom_complet', 'age', 'photo',
            'template_nom', 'template_slug', 'est_premium',
            'date_creation', 'date_modification', 'nombre_vues', 'nombre_telechargements',
            'sections', 'competences', 'langues', 'hobbies', 'social_links',
        ]


class CVCreateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la création d'un nouveau CV."""

    class Meta:
        model = CV
        fields = ['titre']

    def create(self, validated_data):
        from services.cv_service import creer_cv_pour_utilisateur
        utilisateur = self.context['request'].user
        cv = creer_cv_pour_utilisateur(utilisateur, titre=validated_data.get('titre', 'CV sans titre'))
        return cv


class CVUpdateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la mise à jour des informations d'un CV."""

    class Meta:
        model = CV
        fields = [
            'titre', 'poste_recherche', 'description',
            'prenom', 'nom', 'email', 'telephone',
            'adresse', 'ville', 'code_postal', 'pays',
            'date_naissance', 'lieu_naissance', 'nationalite', 'permis', 'etat_civil',
            'linkedin', 'site_web',
            'couleur_principale', 'couleur_secondaire', 'couleur_entete',
            'police', 'taille_police', 'espacement_ligne',
            'espacement_paragraphes', 'espacement_sections', 'marges',
            'statut', 'est_public', 'langue',
        ]
