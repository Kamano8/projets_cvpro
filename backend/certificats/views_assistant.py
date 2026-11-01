"""
Vues et Endpoints API pour l'Assistant de Création avec l'IA
===========================================================
Parcours en 7 étapes :
1. Importer (Upload Excel + phrase descriptive)
2. Vérification de la liste (Anomalies, corrections un-par-un ou globales)
3. Proposition de la formation (Champs suggérés par l'IA + colonnes optionnelles)
4. Choix du modèle (3 modèles recommandés avec rendu réel + palette éditable)
5. Rédaction du contenu (3 variantes de félicitations et titres générées par l'IA)
6. Validation finale (Récap, 3 aperçus réels dont nom le plus long, signature obligatoire)
7. Génération & Livraison (Barre de progression, téléchargement ZIP/PDF, test email, envoi)
"""

import base64
import io
import json
import logging
from types import SimpleNamespace
from datetime import datetime

import openpyxl
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render, redirect
from django.template.loader import render_to_string
from django.views.decorators.http import require_GET, require_POST

from .models import Formation, DiplomeTemplate, Diplome, BrouillonAssistant
from .champs import (
    contexte_rendu,
    COLONNES_EXCEL_OBLIGATOIRES,
    COLONNES_EXCEL_OPTIONNELLES,
    mapper_entetes_excel,
    cellule
)
from services.ai_certificat_service import (
    analyser_et_controler_excel,
    proposer_formation_ia,
    recommander_modeles_ia,
    generer_variantes_contenu_ia
)
from services.pdf_service import generer_pdf_certificat
from services.email_service import envoyer_email_diplome

logger = logging.getLogger(__name__)


# ==============================================================================
# VUE PRINCIPALE DU WIZARD
# ==============================================================================

@login_required
def assistant_ia_vue(request):
    """Page principale du wizard Assistant IA en 7 étapes."""
    recommencer = request.GET.get('nouveau') == '1'
    brouillon_id = request.GET.get('brouillon_id')
    brouillon = None

    if brouillon_id and not recommencer:
        try:
            brouillon = BrouillonAssistant.objects.get(id=brouillon_id, formateur=request.user)
        except BrouillonAssistant.DoesNotExist:
            pass

    # Si aucun spécifié et pas de demande expresse de nouveau départ
    if not brouillon and not recommencer:
        brouillon = BrouillonAssistant.objects.filter(
            formateur=request.user,
            est_termine=False
        ).order_by('-date_modification').first()

    context = {
        'titre': "Créer une formation avec l'IA",
        'brouillon': brouillon,
        'brouillon_id': brouillon.id if brouillon else '',
        'etape_initiale': brouillon.etape_courante if brouillon else 1,
    }
    return render(request, 'certificats/assistant_ia.html', context)


@login_required
def assistant_ia_reprendre(request, brouillon_id):
    """Reprendre un brouillon existant."""
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    return redirect(f"/certificats/assistant/?brouillon_id={brouillon.id}")


# ==============================================================================
# ÉTAPE 1 : IMPORT EXCEL & INITIALISATION DU BROUILLON
# ==============================================================================

@login_required
@require_POST
def api_assistant_upload(request):
    """
    Étape 1 : Réception du fichier .xlsx et de la description optionnelle.
    Crée la formation brouillon et extrait les données brutes.
    """
    fichier = request.FILES.get('fichier_excel')
    description_phrase = request.POST.get('description_phrase', '').strip()

    if not fichier:
        return JsonResponse({'erreur': "Veuillez sélectionner un fichier Excel (.xlsx)."}, status=400)

    if not fichier.name.lower().endswith(('.xlsx', '.xlsm')):
        return JsonResponse({'erreur': "Format non supporté. Veuillez importer un fichier .xlsx valide."}, status=400)

    try:
        # Lecture du classeur Excel
        wb = openpyxl.load_workbook(fichier, data_only=True)
        sheet = wb.active

        headers = []
        rows = []

        for i, row in enumerate(sheet.iter_rows(values_only=True)):
            if i == 0:
                headers = [str(h).strip() if h is not None else f"Colonne_{j+1}" for j, h in enumerate(row)]
                continue
            if all(c is None or str(c).strip() == '' for c in row):
                continue
            rows.append([c if c is not None else '' for c in row])

        if not headers or not rows:
            return JsonResponse({'erreur': "Le fichier Excel semble vide ou ne contient aucune ligne de données."}, status=400)

        # Contrôle et analyse de la liste
        analyse = analyser_et_controler_excel(headers, rows)

        # Création ou réutilisation d'une Formation brouillon
        formation = Formation.objects.create(
            formateur=request.user,
            nom=description_phrase.title() if (description_phrase and len(description_phrase) < 100) else "Formation Brouillon IA",
            organisme=request.user.get_full_name() or request.user.username or "ValoraPro",
            duree="35 heures",
            date_session=datetime.now().date()
        )
        template = DiplomeTemplate.objects.create(
            formation=formation,
            nom_modele_html='moderne'
        )

        # Sauvegarde du brouillon
        brouillon = BrouillonAssistant.objects.create(
            formateur=request.user,
            formation=formation,
            etape_courante=2,
            fichier_excel=fichier,
            nom_fichier_original=fichier.name,
            description_phrase=description_phrase,
            donnees_etapes={
                'headers': headers,
                'rows': rows,
                'analyse': analyse,
                'corrections_appliquees': []
            }
        )

        return JsonResponse({
            'succes': True,
            'brouillon_id': brouillon.id,
            'etape_courante': 2,
            'total_etudiants': len(rows),
            'analyse': analyse,
            'nom_fichier': fichier.name,
            'description_phrase': description_phrase
        })

    except Exception as e:
        logger.exception("Erreur lors de l'upload du fichier Excel dans l'assistant IA.")
        return JsonResponse({'erreur': f"Erreur lors de la lecture du fichier : {str(e)}"}, status=500)


# ==============================================================================
# ÉTAPE 2 : VÉRIFICATION ET APPLICATION DES CORRECTIONS
# ==============================================================================

@login_required
@require_POST
def api_assistant_appliquer_corrections(request, brouillon_id):
    """
    Étape 2 : Applique les corrections choisies par l'utilisateur (un par un ou en masse).
    Revalide la liste et retourne le nouvel état.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    
    try:
        data = json.loads(request.body.decode('utf-8'))
        actions = data.get('corrections', [])  # [{'id': '...', 'action': 'accepter'|'rejeter', 'valeur': '...'}]

        donnees = brouillon.donnees_etapes
        headers = donnees.get('headers', [])
        rows = donnees.get('rows', [])
        mapping = donnees.get('analyse', {}).get('mapping_colonnes', {})

        idx_prenom = mapping.get('prenom')
        idx_nom = mapping.get('nom')
        idx_email = mapping.get('email')

        corrections_map = {a['id']: a for a in actions if a.get('action') == 'accepter'}

        # Application des corrections sur les lignes
        for num_ligne, row in enumerate(rows, start=2):
            # Prénom
            id_p = f"warn_{num_ligne}_prenom_casse"
            if id_p in corrections_map and idx_prenom is not None and idx_prenom < len(row):
                row[idx_prenom] = corrections_map[id_p].get('valeur', row[idx_prenom])

            # Nom
            id_n = f"warn_{num_ligne}_nom_casse"
            if id_n in corrections_map and idx_nom is not None and idx_nom < len(row):
                row[idx_nom] = corrections_map[id_n].get('valeur', row[idx_nom])

            # Email
            id_e = f"err_{num_ligne}_email_invalide"
            if id_e in corrections_map and idx_email is not None and idx_email < len(row):
                row[idx_email] = corrections_map[id_e].get('valeur', row[idx_email])

        # Réanalyse complète
        nouvelle_analyse = analyser_et_controler_excel(headers, rows)
        donnees['rows'] = rows
        donnees['analyse'] = nouvelle_analyse
        donnees['corrections_appliquees'].extend([a['id'] for a in actions if a.get('action') == 'accepter'])
        
        brouillon.donnees_etapes = donnees
        brouillon.save(update_fields=['donnees_etapes', 'date_modification'])

        return JsonResponse({
            'succes': True,
            'analyse': nouvelle_analyse,
            'total_etudiants': len(rows),
            'peut_continuer': nouvelle_analyse['valide']
        })

    except Exception as e:
        logger.exception("Erreur lors de l'application des corrections.")
        return JsonResponse({'erreur': str(e)}, status=500)


# ==============================================================================
# ÉTAPE 3 : PROPOSITION ET CONFIGURATION DE LA FORMATION
# ==============================================================================

@login_required
@require_GET
def api_assistant_proposer_formation(request, brouillon_id):
    """
    Étape 3 : Demande à l'IA de proposer nom, dates, durée, description,
    et suggère l'activation des colonnes optionnelles détectées.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    donnees = brouillon.donnees_etapes
    headers = donnees.get('headers', [])
    rows = donnees.get('rows', [])
    desc = brouillon.description_phrase
    formateur_nom = request.user.get_full_name() or request.user.username

    # Appel au service IA pour la proposition
    proposition = proposer_formation_ia(headers, desc, formateur_nom, len(rows))
    
    # Colonnes optionnelles présentes dans l'Excel
    cols_opt = donnees.get('analyse', {}).get('colonnes_optionnelles_trouvees', [])

    return JsonResponse({
        'succes': True,
        'proposition': proposition,
        'colonnes_optionnelles_trouvees': cols_opt,
        'nb_etudiants': len(rows)
    })


@login_required
@require_POST
def api_assistant_sauvegarder_formation(request, brouillon_id):
    """
    Étape 3 : Enregistre les métadonnées de la formation validées/éditées par l'utilisateur.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    
    try:
        data = json.loads(request.body.decode('utf-8'))
        formation = brouillon.formation

        formation.nom = data.get('nom', formation.nom).strip()
        formation.duree = data.get('duree', '').strip()
        formation.programme = data.get('description', '').strip()
        
        if data.get('date_debut'):
            try:
                formation.date_debut = datetime.strptime(data['date_debut'], '%Y-%m-%d').date()
            except ValueError:
                pass
        if data.get('date_fin'):
            try:
                formation.date_fin = datetime.strptime(data['date_fin'], '%Y-%m-%d').date()
                formation.date_session = formation.date_fin
                formation.date_delivrance = formation.date_fin
            except ValueError:
                pass

        formation.save()

        # Mise à jour des flags des colonnes optionnelles sur le template
        template = formation.template_diplome
        template.afficher_note = bool(data.get('activer_note'))
        template.afficher_mention = bool(data.get('activer_mention'))
        template.afficher_date_naissance = bool(data.get('activer_date_naissance'))
        template.save()

        brouillon.etape_courante = 4
        donnees = brouillon.donnees_etapes
        donnees['etape3'] = data
        brouillon.donnees_etapes = donnees
        brouillon.save(update_fields=['etape_courante', 'donnees_etapes', 'date_modification'])

        return JsonResponse({'succes': True, 'etape_courante': 4})

    except Exception as e:
        logger.exception("Erreur lors de la sauvegarde de la formation.")
        return JsonResponse({'erreur': str(e)}, status=500)


# ==============================================================================
# ÉTAPE 4 : RECOMMANDATION ET CHOIX DU MODÈLE
# ==============================================================================

@login_required
@require_GET
def api_assistant_recommander_modeles(request, brouillon_id):
    """
    Étape 4 : Propose 3 modèles graphiques avec justification pédagogique
    et fournit les données réelles du 1er étudiant pour l'aperçu dynamique.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation
    donnees = brouillon.donnees_etapes
    rows = donnees.get('rows', [])
    mapping = donnees.get('analyse', {}).get('mapping_colonnes', {})

    # Recommandations IA
    modeles = recommander_modeles_ia(formation.nom, formation.programme or brouillon.description_phrase)

    # Données réelles du premier étudiant pour l'aperçu
    premier_etudiant = {
        'prenom': 'Tamba Amadou',
        'nom': 'KAMANO',
        'email': 'amadoukamano224@gmail.com'
    }
    if rows:
        row0 = rows[0]
        idx_p = mapping.get('prenom')
        idx_n = mapping.get('nom')
        idx_e = mapping.get('email')
        premier_etudiant = {
            'prenom': str(row0[idx_p]) if (idx_p is not None and idx_p < len(row0)) else 'Tamba Amadou',
            'nom': str(row0[idx_n]) if (idx_n is not None and idx_n < len(row0)) else 'KAMANO',
            'email': str(row0[idx_e]) if (idx_e is not None and idx_e < len(row0)) else 'amadoukamano224@gmail.com'
        }

    return JsonResponse({
        'succes': True,
        'modeles': modeles,
        'premier_etudiant': premier_etudiant,
        'modele_actuel': formation.template_diplome.nom_modele_html,
        'couleurs_actuelles': {
            'primaire': formation.template_diplome.couleur_principale,
            'secondaire': formation.template_diplome.couleur_secondaire,
            'accent': formation.template_diplome.couleur_entete
        }
    })


@login_required
@require_POST
def api_assistant_choisir_modele(request, brouillon_id):
    """
    Étape 4 : Sauvegarde le modèle choisi et la palette de couleurs personnalisée.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    
    try:
        data = json.loads(request.body.decode('utf-8'))
        template = brouillon.formation.template_diplome

        nom_modele = data.get('nom_modele_html', 'moderne')
        if nom_modele in ['classique', 'elegant', 'moderne', 'prestige']:
            template.nom_modele_html = nom_modele

        if data.get('couleur_primaire'):
            template.couleur_principale = data['couleur_primaire']
        if data.get('couleur_secondaire'):
            template.couleur_secondaire = data['couleur_secondaire']
        if data.get('couleur_accent'):
            template.couleur_entete = data['couleur_accent']
        if data.get('police'):
            template.police = data['police']

        template.save()

        brouillon.etape_courante = 5
        donnees = brouillon.donnees_etapes
        donnees['etape4'] = data
        brouillon.donnees_etapes = donnees
        brouillon.save(update_fields=['etape_courante', 'donnees_etapes', 'date_modification'])

        return JsonResponse({'succes': True, 'etape_courante': 5})

    except Exception as e:
        logger.exception("Erreur lors du choix du modèle.")
        return JsonResponse({'erreur': str(e)}, status=500)


# ==============================================================================
# ÉTAPE 5 : RÉDACTION DU CONTENU & VARIANTES
# ==============================================================================

@login_required
@require_GET
def api_assistant_generer_variantes_contenu(request, brouillon_id):
    """
    Étape 5 : Génère 3 variantes rédactionnelles distinctes pour le certificat.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation

    variantes = generer_variantes_contenu_ia(
        formation.nom,
        formation.programme or brouillon.description_phrase
    )

    template = formation.template_diplome

    return JsonResponse({
        'succes': True,
        'variantes': variantes,
        'texte_actuel': {
            'titre_principal': template.titre_principal,
            'texte_intro': template.texte_intro,
            'texte_felicitations': template.texte_felicitations
        }
    })


@login_required
@require_POST
def api_assistant_sauvegarder_contenu(request, brouillon_id):
    """
    Étape 5 : Sauvegarde la variante ou les textes personnalisés par l'utilisateur.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)

    try:
        data = json.loads(request.body.decode('utf-8'))
        template = brouillon.formation.template_diplome

        if data.get('titre_principal'):
            template.titre_principal = data['titre_principal'].strip()
        if data.get('texte_intro'):
            template.texte_intro = data['texte_intro'].strip()
        if data.get('texte_felicitations'):
            template.texte_felicitations = data['texte_felicitations'].strip()

        template.save()

        brouillon.etape_courante = 6
        donnees = brouillon.donnees_etapes
        donnees['etape5'] = data
        brouillon.donnees_etapes = donnees
        brouillon.save(update_fields=['etape_courante', 'donnees_etapes', 'date_modification'])

        return JsonResponse({'succes': True, 'etape_courante': 6})

    except Exception as e:
        logger.exception("Erreur lors de la sauvegarde du contenu.")
        return JsonResponse({'erreur': str(e)}, status=500)


# ==============================================================================
# ÉTAPE 6 : VALIDATION FINALE, APERÇUS RÉELS & SIGNATURE OBLIGATOIRE
# ==============================================================================

def _construire_etudiant_fake(row, mapping):
    """Construit un objet SimpleNamespace simulant un Diplôme pour contexte_rendu."""
    idx_p = mapping.get('prenom')
    idx_n = mapping.get('nom')
    idx_e = mapping.get('email')

    prenom = str(row[idx_p]) if (idx_p is not None and idx_p < len(row)) else 'Prénom'
    nom = str(row[idx_n]) if (idx_n is not None and idx_n < len(row)) else 'NOM'
    email = str(row[idx_e]) if (idx_e is not None and idx_e < len(row)) else 'etudiant@email.com'

    donnees = {}
    for col in COLONNES_EXCEL_OPTIONNELLES:
        idx_opt = mapping.get(col['cle'])
        if idx_opt is not None and idx_opt < len(row):
            donnees[col['entete']] = str(row[idx_opt] or col.get('exemple', ''))

    return SimpleNamespace(
        etudiant_prenom=prenom,
        etudiant_nom=nom,
        etudiant_email=email,
        numero_serie="CERT-PREVIEW-01",
        donnees=donnees,
        qr_code=None,
        fichier_pdf=None,
        date_creation=datetime.now()
    )


@login_required
@require_GET
def api_assistant_recapitulatif(request, brouillon_id):
    """
    Étape 6 : Fournit le récapitulatif complet et le rendu HTML des 3 certificats types :
    1) Premier étudiant
    2) Étudiant avec le nom le plus long (test de débordement graphique)
    3) Dernier étudiant
    Vérifie également la présence de la signature obligatoire.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation
    template = formation.template_diplome

    donnees = brouillon.donnees_etapes
    rows = donnees.get('rows', [])
    mapping = donnees.get('analyse', {}).get('mapping_colonnes', {})

    if not rows:
        return JsonResponse({'erreur': "Aucune donnée d'étudiant trouvée dans le brouillon."}, status=400)

    # 1. Premier étudiant
    row_premier = rows[0]
    
    # 2. Étudiant avec le nom complet le plus long
    idx_p = mapping.get('prenom', 0)
    idx_n = mapping.get('nom', 1)
    
    def taille_nom(r):
        p = str(r[idx_p]) if idx_p is not None and idx_p < len(r) else ''
        n = str(r[idx_n]) if idx_n is not None and idx_n < len(r) else ''
        return len(p) + len(n)

    row_long = max(rows, key=taille_nom)

    # 3. Dernier étudiant
    row_dernier = rows[-1]

    # Rendu des aperçus HTML
    template_path = f"certificats/modeles/{template.nom_modele_html}.html"

    etudiants_apercus = [
        {
            'type': 'premier',
            'titre': 'Premier étudiant',
            'description': f"{row_premier[idx_p]} {row_premier[idx_n]}",
            'html': render_to_string(
                template_path,
                contexte_rendu(_construire_etudiant_fake(row_premier, mapping), formation, template, request=request, is_preview=True),
                request=request
            )
        },
        {
            'type': 'plus_long',
            'titre': 'Nom le plus long (test de mise en page)',
            'description': f"{row_long[idx_p]} {row_long[idx_n]} ({taille_nom(row_long)} caractères)",
            'html': render_to_string(
                template_path,
                contexte_rendu(_construire_etudiant_fake(row_long, mapping), formation, template, request=request, is_preview=True),
                request=request
            )
        },
        {
            'type': 'dernier',
            'titre': 'Dernier étudiant',
            'description': f"{row_dernier[idx_p]} {row_dernier[idx_n]}",
            'html': render_to_string(
                template_path,
                contexte_rendu(_construire_etudiant_fake(row_dernier, mapping), formation, template, request=request, is_preview=True),
                request=request
            )
        }
    ]

    has_signature = bool(template.signature_formateur and hasattr(template.signature_formateur, 'url'))

    return JsonResponse({
        'succes': True,
        'formation': {
            'id': formation.id,
            'nom': formation.nom,
            'duree': formation.duree,
            'date_session': formation.date_session.strftime('%d/%m/%Y') if formation.date_session else '',
            'modele': template.get_nom_modele_html_display() if hasattr(template, 'get_nom_modele_html_display') else template.nom_modele_html,
            'nom_modele_html': template.nom_modele_html
        },
        'total_etudiants': len(rows),
        'has_signature': has_signature,
        'signature_url': template.signature_formateur.url if has_signature else '',
        'apercus': etudiants_apercus
    })


@login_required
@require_POST
def api_assistant_televerser_signature(request, brouillon_id):
    """
    Étape 6 : Téléverse une image de signature ou enregistre le tracé du canvas (Base64).
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    template = brouillon.formation.template_diplome

    # Cas 1 : Fichier image téléversé
    fichier = request.FILES.get('signature_fichier')
    if fichier:
        template.signature_formateur = fichier
        template.save(update_fields=['signature_formateur'])
        return JsonResponse({
            'succes': True,
            'signature_url': template.signature_formateur.url
        })

    # Cas 2 : Tracé dessin base64 (depuis le canvas)
    try:
        data = json.loads(request.body.decode('utf-8'))
        base64_data = data.get('signature_base64', '')
        if base64_data and 'base64,' in base64_data:
            format_part, imgstr = base64_data.split(';base64,')
            data_bytes = base64.b64decode(imgstr)
            nom_fichier = f"signature_assistant_{brouillon.formation.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
            template.signature_formateur.save(nom_fichier, ContentFile(data_bytes), save=True)
            return JsonResponse({
                'succes': True,
                'signature_url': template.signature_formateur.url
            })
    except Exception as e:
        logger.exception("Erreur lors de l'enregistrement de la signature base64.")

    return JsonResponse({'erreur': "Aucune signature fournie."}, status=400)


@login_required
@require_POST
def api_assistant_valider_et_creer(request, brouillon_id):
    """
    Étape 6 : Validation finale et création atomique des enregistrements Diplome en base.
    Bloque formellement si la signature est absente.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation
    template = formation.template_diplome

    # Vérification stricte de la signature
    if not template.signature_formateur:
        return JsonResponse({
            'erreur': "La signature du formateur est obligatoire pour valider les certificats.",
            'bloquant_signature': True
        }, status=400)

    donnees = brouillon.donnees_etapes
    rows = donnees.get('rows', [])
    mapping = donnees.get('analyse', {}).get('mapping_colonnes', {})

    idx_p = mapping.get('prenom')
    idx_n = mapping.get('nom')
    idx_e = mapping.get('email')

    crees = 0
    deja_existants = 0

    # Création idempotente et atomique
    for row in rows:
        prenom = str(row[idx_p]).strip() if (idx_p is not None and idx_p < len(row)) else ''
        nom = str(row[idx_n]).strip() if (idx_n is not None and idx_n < len(row)) else ''
        email = str(row[idx_e]).strip().lower() if (idx_e is not None and idx_e < len(row)) else ''

        if not prenom or not nom or not email:
            continue

        donnees_supp = {}
        for col in COLONNES_EXCEL_OPTIONNELLES:
            idx_opt = mapping.get(col['cle'])
            if idx_opt is not None and idx_opt < len(row) and row[idx_opt] is not None:
                donnees_supp[col['entete']] = str(row[idx_opt]).strip()

        diplome, created = Diplome.objects.get_or_create(
            formation=formation,
            etudiant_email=email,
            defaults={
                'etudiant_nom': nom,
                'etudiant_prenom': prenom,
                'donnees': donnees_supp,
            }
        )
        if created:
            crees += 1
        else:
            # Mise à jour des données au cas où
            diplome.etudiant_nom = nom
            diplome.etudiant_prenom = prenom
            diplome.donnees = donnees_supp
            diplome.save()
            deja_existants += 1

    brouillon.etape_courante = 7
    brouillon.est_termine = True
    brouillon.save(update_fields=['etape_courante', 'est_termine', 'date_modification'])

    total = Diplome.objects.filter(formation=formation).count()

    return JsonResponse({
        'succes': True,
        'crees': crees,
        'deja_existants': deja_existants,
        'total': total,
        'etape_courante': 7,
        'formation_id': formation.id
    })


# ==============================================================================
# ÉTAPE 7 : GÉNÉRATION DES PDFS & LIVRAISON
# ==============================================================================

@login_required
@require_POST
def api_assistant_generer_pdf_batch(request, brouillon_id):
    """
    Étape 7 : Génération atomique et reprenable des PDFs par paquet de 5
    pour alimenter la barre de progression temps réel sans bloquer le serveur.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation

    # Tous les diplômes de la formation
    total_diplomes = Diplome.objects.filter(formation=formation)
    total_count = total_diplomes.count()

    # Diplômes nécessitant une génération
    a_generer = [d for d in total_diplomes if not d.fichier_pdf or not d.fichier_pdf.name]
    
    # Traitement du prochain lot (5 par batch)
    lot = a_generer[:5]
    for diplome in lot:
        try:
            generer_pdf_certificat(diplome, formation, request=request)
        except Exception as e:
            logger.exception("Erreur lors de la génération PDF du diplôme %s", diplome.id)

    # Re-comptage
    generes_count = sum(1 for d in total_diplomes if d.fichier_pdf and d.fichier_pdf.name)
    termine = (generes_count >= total_count)
    pourcentage = int((generes_count / total_count * 100)) if total_count > 0 else 100

    return JsonResponse({
        'succes': True,
        'termine': termine,
        'generes': generes_count,
        'total': total_count,
        'pourcentage': pourcentage,
        'restants': max(0, total_count - generes_count),
        'formation_id': formation.id
    })


@login_required
@require_POST
def api_assistant_email_test(request, brouillon_id):
    """
    Étape 7 : Envoie un email de test au formateur connecté avec le premier certificat généré.
    """
    brouillon = get_object_or_404(BrouillonAssistant, id=brouillon_id, formateur=request.user)
    formation = brouillon.formation

    diplome = Diplome.objects.filter(formation=formation).first()
    if not diplome:
        return JsonResponse({'erreur': "Aucun diplôme trouvé pour cette formation."}, status=400)

    if not diplome.fichier_pdf or not diplome.fichier_pdf.name:
        generer_pdf_certificat(diplome, formation, request=request)

    destinataire = request.user.email
    if not destinataire:
        return JsonResponse({'erreur': "Votre compte utilisateur n'a pas d'adresse email renseignée."}, status=400)

    try:
        # Création temporaire d'une copie fictive pointant vers l'email du formateur
        fake_diplome = SimpleNamespace(
            etudiant_prenom=diplome.etudiant_prenom,
            etudiant_nom=diplome.etudiant_nom,
            etudiant_email=destinataire,
            fichier_pdf=diplome.fichier_pdf
        )
        envoyer_email_diplome(fake_diplome, formation)
        return JsonResponse({
            'succes': True,
            'message': f"Email de test envoyé avec succès à {destinataire}."
        })
    except Exception as e:
        logger.exception("Erreur lors de l'envoi de l'email de test.")
        return JsonResponse({'erreur': f"Échec de l'envoi : {str(e)}"}, status=500)
