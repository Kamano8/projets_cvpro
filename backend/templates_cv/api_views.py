"""
Vues API — App Templates CV
============================
Endpoints :
  GET /api/v1/templates/            → Liste des templates actifs
  GET /api/v1/templates/<slug>/     → Détail d'un template
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

from core.responses import succes, erreur
from .models import TemplateCV
from .serializers import TemplateCVSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def api_templates_list(request):
    """Retourne la liste des templates CV actifs."""
    templates = TemplateCV.objects.filter(est_actif=True)
    serializer = TemplateCVSerializer(templates, many=True, context={'request': request})
    return succes(data=serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_template_detail(request, slug):
    """Retourne le détail d'un template CV par son slug."""
    from django.shortcuts import get_object_or_404
    template = get_object_or_404(TemplateCV, slug=slug, est_actif=True)
    serializer = TemplateCVSerializer(template, context={'request': request})
    return succes(data=serializer.data)
