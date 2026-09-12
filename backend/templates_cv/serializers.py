"""
Sérialiseurs — App Templates CV
================================
"""

from rest_framework import serializers
from .models import TemplateCV


class TemplateCVSerializer(serializers.ModelSerializer):
    categorie_display = serializers.CharField(source='get_categorie_display', read_only=True)
    image_preview_url = serializers.SerializerMethodField()

    class Meta:
        model = TemplateCV
        fields = [
            'id', 'nom', 'slug', 'description',
            'couleur_defaut', 'categorie', 'categorie_display',
            'est_actif', 'est_premium', 'fichier_template',
            'image_preview', 'image_preview_url',
            'ordre', 'date_creation',
        ]
        read_only_fields = ['id', 'date_creation', 'categorie_display', 'image_preview_url']

    def get_image_preview_url(self, obj):
        request = self.context.get('request')
        if obj.image_preview and request:
            return request.build_absolute_uri(obj.image_preview.url)
        return None
