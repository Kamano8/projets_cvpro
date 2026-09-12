"""
Vues API — App Certificats (Formations & Diplômes)
===================================================
Endpoints :
  GET    /api/v1/formations/                          → Liste des formations du formateur
  POST   /api/v1/formations/                          → Créer une formation
  GET    /api/v1/formations/<pk>/                     → Détail d'une formation
  PUT    /api/v1/formations/<pk>/                     → Modifier une formation
  DELETE /api/v1/formations/<pk>/                     → Supprimer une formation
  GET    /api/v1/formations/<pk>/diplomes/            → Liste des diplômes d'une formation
  POST   /api/v1/formations/<pk>/diplomes/generer/    → Générer les PDFs manquants
  POST   /api/v1/formations/<pk>/diplomes/envoyer/    → Envoyer les diplômes par email
  POST   /api/v1/formations/<pk>/import-excel/        → Importer depuis Excel
  GET    /api/v1/formations/verify/<numero_serie>/    → Vérifier l'authenticité d'un diplôme
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404

from core.responses import succes, erreur
from .models import Formation, Diplome
from .serializers import (
    FormationListSerializer,
    FormationDetailSerializer,
    FormationCreateSerializer,
    DiplomeSerializer,
)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def api_formation_list_create(request):
    """
    GET  → Liste des formations du formateur connecté.
    POST → Créer une nouvelle formation.
    """
    if request.method == 'GET':
        formations = Formation.objects.filter(formateur=request.user)
        serializer = FormationListSerializer(formations, many=True)
        return succes(data=serializer.data)

    serializer = FormationCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    formation = serializer.save(formateur=request.user)
    return succes("Formation créée avec succès.", data=FormationDetailSerializer(formation).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def api_formation_detail(request, pk):
    """Lire, modifier ou supprimer une formation."""
    formation = get_object_or_404(Formation, pk=pk, formateur=request.user)

    if request.method == 'GET':
        return succes(data=FormationDetailSerializer(formation).data)

    if request.method == 'DELETE':
        nom = formation.nom
        formation.delete()
        return succes(f'La formation "{nom}" a été supprimée.')

    partial = request.method == 'PATCH'
    serializer = FormationCreateSerializer(formation, data=request.data, partial=partial)
    if not serializer.is_valid():
        return erreur("Données invalides.", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return succes("Formation mise à jour.", data=FormationDetailSerializer(formation).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_diplomes_list(request, pk):
    """Liste les diplômes d'une formation."""
    formation = get_object_or_404(Formation, pk=pk, formateur=request.user)
    diplomes = formation.diplomes.all()
    serializer = DiplomeSerializer(diplomes, many=True)
    return succes(data=serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_generer_pdfs(request, pk):
    """Génère (ou regénère) les PDFs manquants pour une formation."""
    formation = get_object_or_404(Formation, pk=pk, formateur=request.user)
    from services.pdf_service import generer_pdf_certificat

    diplomes_sans_pdf = formation.diplomes.filter(fichier_pdf='')
    generes = 0
    erreurs = []

    for diplome in diplomes_sans_pdf:
        try:
            generer_pdf_certificat(diplome, formation, request)
            generes += 1
        except Exception as e:
            erreurs.append(f"{diplome.etudiant_prenom} {diplome.etudiant_nom}: {str(e)}")

    return succes(
        f"{generes} PDF(s) générés.",
        data={'generes': generes, 'erreurs': erreurs}
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_envoyer_emails(request, pk):
    """Envoie les diplômes par email aux étudiants qui ne les ont pas encore reçus."""
    formation = get_object_or_404(Formation, pk=pk, formateur=request.user)
    from services.email_service import envoyer_email_diplome

    diplomes_a_envoyer = formation.diplomes.filter(email_envoye=False, fichier_pdf__isnull=False).exclude(fichier_pdf='')
    envoyes = 0
    erreurs = []

    for diplome in diplomes_a_envoyer:
        try:
            envoyer_email_diplome(diplome, formation)
            diplome.email_envoye = True
            diplome.email_erreur = ''
            diplome.save(update_fields=['email_envoye', 'email_erreur'])
            envoyes += 1
        except Exception as e:
            diplome.email_erreur = str(e)
            diplome.save(update_fields=['email_erreur'])
            erreurs.append(f"{diplome.etudiant_prenom} {diplome.etudiant_nom}: {str(e)}")

    return succes(
        f"{envoyes} email(s) envoyé(s).",
        data={'envoyes': envoyes, 'erreurs': erreurs}
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def api_import_excel(request, pk):
    """Importe des diplômes depuis un fichier Excel."""
    formation = get_object_or_404(Formation, pk=pk, formateur=request.user)

    if 'fichier' not in request.FILES:
        return erreur("Aucun fichier Excel fourni.", status=status.HTTP_400_BAD_REQUEST)

    fichier = request.FILES['fichier']
    from services.excel_service import traiter_excel_et_creer_diplomes

    try:
        result = traiter_excel_et_creer_diplomes(fichier, formation, request)
        return succes(
            f"{result.get('crees', 0)} diplôme(s) créé(s) depuis Excel.",
            data=result
        )
    except Exception as e:
        return erreur(f"Erreur lors de l'import Excel : {str(e)}", status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_verifier_diplome(request, numero_serie):
    """Vérifie l'authenticité d'un diplôme (accès public)."""
    try:
        diplome = Diplome.objects.select_related('formation').get(numero_serie=numero_serie)
        return succes(data={
            'valide': True,
            'etudiant': f"{diplome.etudiant_prenom} {diplome.etudiant_nom}",
            'formation': diplome.formation.nom,
            'date_generation': diplome.date_generation,
            'numero_serie': diplome.numero_serie,
        })
    except Diplome.DoesNotExist:
        return erreur("Certificat non trouvé ou invalide.", status=status.HTTP_404_NOT_FOUND)
