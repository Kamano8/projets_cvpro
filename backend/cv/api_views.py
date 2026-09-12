"""
Vues API — App CV
=================
Endpoints REST pour la gestion complète des CVs.

CVs :
  GET    /api/v1/cvs/                      → Liste des CVs de l'utilisateur
  POST   /api/v1/cvs/                      → Créer un nouveau CV
  GET    /api/v1/cvs/<pk>/                 → Détail d'un CV
  PUT    /api/v1/cvs/<pk>/                 → Modifier un CV
  PATCH  /api/v1/cvs/<pk>/                 → Modifier partiellement un CV
  DELETE /api/v1/cvs/<pk>/                 → Supprimer un CV
  POST   /api/v1/cvs/<pk>/dupliquer/       → Dupliquer un CV
  GET    /api/v1/cvs/<pk>/score/           → Score de complétion
  POST   /api/v1/cvs/<pk>/photo/           → Uploader une photo
  DELETE /api/v1/cvs/<pk>/photo/           → Supprimer la photo

Sous-ressources :
  POST   /api/v1/cvs/<cv_pk>/sections/               → Créer une section
  PUT    /api/v1/cvs/sections/<pk>/                   → Modifier section
  DELETE /api/v1/cvs/sections/<pk>/                   → Supprimer section

  POST   /api/v1/cvs/sections/<section_pk>/elements/  → Créer élément
  GET    /api/v1/cvs/elements/<pk>/                   → Détail élément
  PUT    /api/v1/cvs/elements/<pk>/                   → Modifier élément
  DELETE /api/v1/cvs/elements/<pk>/                   → Supprimer élément

  POST   /api/v1/cvs/<cv_pk>/competences/             → Créer compétence
  PUT    /api/v1/cvs/competences/<pk>/                → Modifier compétence
  DELETE /api/v1/cvs/competences/<pk>/                → Supprimer compétence

  POST   /api/v1/cvs/<cv_pk>/langues/                 → Créer langue
  PUT    /api/v1/cvs/langues/<pk>/                    → Modifier langue
  DELETE /api/v1/cvs/langues/<pk>/                    → Supprimer langue

  POST   /api/v1/cvs/<cv_pk>/hobbies/                 → Créer hobby
  PUT    /api/v1/cvs/hobbies/<pk>/                    → Modifier hobby
  DELETE /api/v1/cvs/hobbies/<pk>/                    → Supprimer hobby

  POST   /api/v1/cvs/<cv_pk>/socials/                 → Créer lien social
  PUT    /api/v1/cvs/socials/<pk>/                    → Modifier lien social
  DELETE /api/v1/cvs/socials/<pk>/                    → Supprimer lien social

  POST   /api/v1/cvs/ia/                              → Assistant IA
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from core.responses import succes, erreur
from .models import CV, Section, ElementSection, Competence, Langue, Hobbie, SocialLink
from .serializers import (
    CVListSerializer,
    CVDetailSerializer,
    CVCreateSerializer,
    CVUpdateSerializer,
    SectionSerializer,
    ElementSectionSerializer,
    CompetenceSerializer,
    LangueSerializer,
    HobbieSerializer,
    SocialLinkSerializer,
)
from services.cv_service import dupliquer_cv, calculer_score_completion
from services.ai_service import appeler_service_ia, generer_reponse_mock


# ==============================================================================
# CVs
# ==============================================================================

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def api_cv_list_create(request):
    """
    GET  → Liste des CVs de l'utilisateur connecté.
    POST → Créer un nouveau CV avec sections par défaut.
    """
    if request.method == 'GET':
        cvs = CV.objects.filter(utilisateur=request.user).select_related('template')
        serializer = CVListSerializer(cvs, many=True)
        return succes(data=serializer.data)

    serializer = CVCreateSerializer(data=request.data, context={'request': request})
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    cv = serializer.save()
    return succes("CV créé avec succès.", data=CVDetailSerializer(cv).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_cv_detail(request, pk):
    """
    GET    → Détail complet du CV.
    PUT    → Modifier le CV.
    PATCH  → Modifier partiellement le CV.
    DELETE → Supprimer le CV.
    """
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    if request.method == 'GET':
        serializer = CVDetailSerializer(cv)
        return succes(data=serializer.data)

    if request.method == 'DELETE':
        titre = cv.titre
        cv.delete()
        return succes(f'Le CV "{titre}" a été supprimé.')

    partial = request.method == 'PATCH'
    serializer = CVUpdateSerializer(cv, data=request.data, partial=partial)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("CV mis à jour avec succès.", data=CVDetailSerializer(cv).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_cv_dupliquer(request, pk):
    """Duplique un CV existant et retourne le nouveau CV."""
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)
    nouveau_cv = dupliquer_cv(cv, request.user)
    return succes("CV dupliqué avec succès.", data=CVDetailSerializer(nouveau_cv).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_cv_score(request, pk):
    """Calcule et retourne le score de complétion d'un CV."""
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)
    result = calculer_score_completion(cv)
    return succes(data=result)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def api_cv_photo(request, pk):
    """
    POST   → Uploader/remplacer la photo de profil du CV.
    DELETE → Supprimer la photo de profil.
    """
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    if request.method == 'DELETE':
        if not cv.photo:
            return erreur("Aucune photo à supprimer.")
        cv.photo.delete()
        cv.photo = None
        cv.save()
        return succes("Photo supprimée.")

    # POST — validation et upload
    if 'photo' not in request.FILES:
        return erreur("Aucune photo envoyée.", status=status.HTTP_400_BAD_REQUEST)

    fichier = request.FILES['photo']
    TYPES_AUTORISES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
    EXTENSIONS_AUTORISEES = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
    TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo

    import os
    _, ext = os.path.splitext(fichier.name.lower())
    if ext not in EXTENSIONS_AUTORISEES:
        return erreur(f"Extension non autorisée ({ext}). Formats acceptés : JPG, PNG, WEBP, GIF.", status=status.HTTP_400_BAD_REQUEST)
    if fichier.content_type not in TYPES_AUTORISES:
        return erreur("Type de fichier non autorisé.", status=status.HTTP_400_BAD_REQUEST)
    if fichier.size > TAILLE_MAX:
        return erreur(f"Fichier trop volumineux ({fichier.size // 1024 // 1024} Mo). Maximum : 5 Mo.", status=status.HTTP_400_BAD_REQUEST)

    if cv.photo:
        try:
            cv.photo.delete(save=False)
        except Exception:
            pass

    cv.photo = fichier
    cv.save(update_fields=['photo'])
    return succes("Photo uploadée avec succès.", data={'photo_url': cv.photo.url})


# ==============================================================================
# Sections
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_section_create(request, cv_pk):
    """Créer une nouvelle section dans un CV."""
    cv = get_object_or_404(CV, pk=cv_pk, utilisateur=request.user)
    data = request.data.copy()
    data['cv'] = cv.pk
    serializer = SectionSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    section = serializer.save(cv=cv, ordre=cv.sections.count())
    return succes("Section créée.", data=SectionSerializer(section).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_section_detail(request, pk):
    """Lire, modifier ou supprimer une section."""
    section = get_object_or_404(Section, pk=pk, cv__utilisateur=request.user)

    if request.method == 'GET':
        return succes(data=SectionSerializer(section).data)

    if request.method == 'DELETE':
        section.delete()
        return succes("Section supprimée.")

    partial = request.method == 'PATCH'
    serializer = SectionSerializer(section, data=request.data, partial=partial)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Section mise à jour.", data=serializer.data)


# ==============================================================================
# Éléments de section
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_element_create(request, section_pk):
    """Créer un élément dans une section."""
    section = get_object_or_404(Section, pk=section_pk, cv__utilisateur=request.user)
    data = request.data.copy()
    data['section'] = section.pk
    serializer = ElementSectionSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    element = serializer.save(section=section, ordre=section.elements.count())
    return succes("Élément créé.", data=ElementSectionSerializer(element).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_element_detail(request, pk):
    """Lire, modifier ou supprimer un élément de section."""
    element = get_object_or_404(ElementSection, pk=pk, section__cv__utilisateur=request.user)

    if request.method == 'GET':
        return succes(data=ElementSectionSerializer(element).data)

    if request.method == 'DELETE':
        element.delete()
        return succes("Élément supprimé.")

    partial = request.method == 'PATCH'
    serializer = ElementSectionSerializer(element, data=request.data, partial=partial)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Élément mis à jour.", data=serializer.data)


# ==============================================================================
# Compétences
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_competence_create(request, cv_pk):
    cv = get_object_or_404(CV, pk=cv_pk, utilisateur=request.user)
    data = {**request.data, 'cv': cv.pk}
    serializer = CompetenceSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    obj = serializer.save(cv=cv, ordre=cv.competences.count())
    return succes("Compétence créée.", data=CompetenceSerializer(obj).data, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_competence_detail(request, pk):
    competence = get_object_or_404(Competence, pk=pk, cv__utilisateur=request.user)
    if request.method == 'DELETE':
        competence.delete()
        return succes("Compétence supprimée.")
    serializer = CompetenceSerializer(competence, data=request.data, partial=(request.method == 'PATCH'))
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Compétence mise à jour.", data=serializer.data)


# ==============================================================================
# Langues
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_langue_create(request, cv_pk):
    cv = get_object_or_404(CV, pk=cv_pk, utilisateur=request.user)
    data = {**request.data, 'cv': cv.pk}
    serializer = LangueSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    obj = serializer.save(cv=cv, ordre=cv.langues.count())
    return succes("Langue créée.", data=LangueSerializer(obj).data, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_langue_detail(request, pk):
    langue = get_object_or_404(Langue, pk=pk, cv__utilisateur=request.user)
    if request.method == 'DELETE':
        langue.delete()
        return succes("Langue supprimée.")
    serializer = LangueSerializer(langue, data=request.data, partial=(request.method == 'PATCH'))
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Langue mise à jour.", data=serializer.data)


# ==============================================================================
# Hobbies
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_hobbie_create(request, cv_pk):
    cv = get_object_or_404(CV, pk=cv_pk, utilisateur=request.user)
    data = {**request.data, 'cv': cv.pk}
    serializer = HobbieSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    obj = serializer.save(cv=cv, ordre=cv.hobbies.count())
    return succes("Hobby créé.", data=HobbieSerializer(obj).data, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_hobbie_detail(request, pk):
    hobbie = get_object_or_404(Hobbie, pk=pk, cv__utilisateur=request.user)
    if request.method == 'DELETE':
        hobbie.delete()
        return succes("Hobby supprimé.")
    serializer = HobbieSerializer(hobbie, data=request.data, partial=(request.method == 'PATCH'))
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Hobby mis à jour.", data=serializer.data)


# ==============================================================================
# Liens sociaux
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_social_create(request, cv_pk):
    cv = get_object_or_404(CV, pk=cv_pk, utilisateur=request.user)
    data = {**request.data, 'cv': cv.pk}
    serializer = SocialLinkSerializer(data=data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    obj = serializer.save(cv=cv, ordre=cv.social_links.count())
    return succes("Lien social créé.", data=SocialLinkSerializer(obj).data, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_social_detail(request, pk):
    social = get_object_or_404(SocialLink, pk=pk, cv__utilisateur=request.user)
    if request.method == 'DELETE':
        social.delete()
        return succes("Lien social supprimé.")
    serializer = SocialLinkSerializer(social, data=request.data, partial=(request.method == 'PATCH'))
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Lien social mis à jour.", data=serializer.data)


# ==============================================================================
# Assistant IA
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_assistant_ia(request):
    """
    Point d'entrée unique de l'Assistant IA pour le CV.
    Reçoit : action, texte, champ, mots_cles (optionnel)
    """
    action = request.data.get('action')
    texte = request.data.get('texte', '')
    champ = request.data.get('champ', '')
    mots_cles = request.data.get('mots_cles', '')

    if not action:
        return erreur("Action manquante.", status=status.HTTP_400_BAD_REQUEST)

    # Actions de diagnostic → moteur local direct
    if action in ['score', 'verifier']:
        res = generer_reponse_mock(action, texte, champ, mots_cles)
        return succes(data=res)

    # Actions d'écriture → Gemini / OpenAI / local
    try:
        res = appeler_service_ia(action, texte, champ, mots_cles)
        return succes(data=res)
    except Exception as e:
        return erreur(str(e), status=status.HTTP_500_INTERNAL_SERVER_ERROR)
