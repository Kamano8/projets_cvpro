import openpyxl
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from certificats.champs import (
    COLONNES_EXCEL_OBLIGATOIRES,
    COLONNES_EXCEL_OPTIONNELLES,
    cellule,
    colonnes_excel_actives,
    mapper_entetes_excel,
)
from certificats.models import Diplome
from services.pdf_service import generer_pdf_certificat


def _lettre_colonne(index):
    if index is None or index < 0:
        return '?'
    n = index + 1
    lettres = ''
    while n:
        n, r = divmod(n - 1, 26)
        lettres = chr(65 + r) + lettres
    return lettres


def traiter_excel_et_creer_diplomes(excel_file, formation, request=None):
    """
    Lit un fichier Excel (.xlsx) et crée ou met à jour les diplômes correspondants.
    Si une ligne n'a pas les champs obligatoires, l'import entier est bloqué.
    Un participant est identifié par son email au sein d'une formation.
    Retourne (count_traites, erreurs_lignes).
    """
    wb = openpyxl.load_workbook(excel_file)
    sheet = wb.active
    template = formation.template_diplome

    headers = []
    lignes_valides = []
    erreurs_lignes = []
    emails_vus = set()

    for i, row in enumerate(sheet.iter_rows(values_only=True)):
        if i == 0:
            headers = [str(h).strip() if h else f"Col_{j}" for j, h in enumerate(row)]
            continue
        if all(v is None or str(v).strip() == '' for v in row):
            continue
        lignes_valides.append((i + 1, row))

    mapping = mapper_entetes_excel(headers)

    for col in COLONNES_EXCEL_OBLIGATOIRES:
        if mapping.get(col['cle']) is None:
            erreurs_lignes.append(
                f"Colonne obligatoire manquante : « {col['entete']} ». "
                "Vérifiez les en-têtes de la première ligne."
            )

    if erreurs_lignes:
        return 0, erreurs_lignes

    participants = []
    for numero_ligne, row in lignes_valides:
        valeurs = {cle: cellule(row, idx) for cle, idx in mapping.items()}
        prenom, nom, email = valeurs.get('prenom', ''), valeurs.get('nom', ''), valeurs.get('email', '').lower()

        for col in COLONNES_EXCEL_OBLIGATOIRES:
            idx = mapping[col['cle']]
            valeur = valeurs.get(col['cle'], '')
            if col['cle'] == 'email':
                valeur = email
            if not valeur:
                erreurs_lignes.append(
                    f"Ligne {numero_ligne}, colonne {_lettre_colonne(idx)} ({col['entete']}) : valeur manquante."
                )

        if email:
            try:
                validate_email(email)
            except ValidationError:
                idx = mapping['email']
                erreurs_lignes.append(
                    f"Ligne {numero_ligne}, colonne {_lettre_colonne(idx)} (Email) : adresse invalide ({email})."
                )

            if email in emails_vus:
                idx = mapping['email']
                erreurs_lignes.append(
                    f"Ligne {numero_ligne}, colonne {_lettre_colonne(idx)} (Email) : doublon ({email})."
                )
            else:
                emails_vus.add(email)

        donnees_dynamiques = {}
        for col in COLONNES_EXCEL_OPTIONNELLES:
            if getattr(template, col['flag'], False):
                donnees_dynamiques[col['entete']] = valeurs.get(col['cle'], '')

        participants.append({
            'prenom': prenom,
            'nom': nom,
            'email': email,
            'donnees': donnees_dynamiques,
            'ligne': numero_ligne,
        })

    if erreurs_lignes:
        return 0, erreurs_lignes

    count = 0
    with transaction.atomic():
        for p in participants:
            diplome, _ = Diplome.objects.update_or_create(
                formation=formation,
                etudiant_email=p['email'],
                defaults={
                    'etudiant_prenom': p['prenom'],
                    'etudiant_nom': p['nom'],
                    'donnees': p['donnees'],
                },
            )
            if not generer_pdf_certificat(diplome, formation, request):
                erreurs_lignes.append(f"Ligne {p['ligne']} : le PDF n'a pas pu être généré.")
            count += 1

    return count, erreurs_lignes


def exporter_diplomes_excel(diplomes):
    """
    Génère un fichier Excel (.xlsx) contenant les données des diplômés.
    Retourne l'objet workbook.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Diplômés"

    headers = ["Prénom", "Nom", "Email", "Date de génération", "Numéro de série", "Numéro de certificat", "Email envoyé", "Statut Erreur"]

    donnees_keys = []
    seen = set()
    for d in diplomes:
        if isinstance(d.donnees, dict):
            for k in d.donnees.keys():
                if k not in seen:
                    donnees_keys.append(k)
                    seen.add(k)

    headers.extend(donnees_keys)
    ws.append(headers)

    for d in diplomes:
        row = [
            d.etudiant_prenom,
            d.etudiant_nom,
            d.etudiant_email,
            d.date_generation.strftime("%d/%m/%Y %H:%M") if d.date_generation else "",
            d.numero_serie,
            d.numero_certificat,
            "Oui" if d.email_envoye else "Non",
            d.email_erreur
        ]
        for k in donnees_keys:
            row.append(d.donnees.get(k, '') if isinstance(d.donnees, dict) else '')
        ws.append(row)

    return wb


def generer_modele_excel_vierge(template=None):
    """
    Génère un classeur Excel dont les colonnes correspondent aux champs activés.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Participants"

    colonnes = colonnes_excel_actives(template) if template is not None else [
        {'cle': 'prenom', 'entete': 'Prénom', 'obligatoire': True},
        {'cle': 'nom', 'entete': 'Nom', 'obligatoire': True},
        {'cle': 'email', 'entete': 'Email', 'obligatoire': True},
    ]
    exemples_par_cle = {
        'prenom': ['Jean', 'Marie', 'Alexandre'],
        'nom': ['Dupont', 'Curie', 'Martin'],
        'email': [
            'jean.dupont@example.com',
            'marie.curie@example.com',
            'alexandre.martin@example.com',
        ],
        'note': ['18/20', '19/20', '17/20'],
        'mention': ['Très bien', 'Excellent', 'Bien'],
        'date_naissance': ['14/05/1996', '02/11/1998', '28/07/1995'],
    }

    ws.append([c['entete'] for c in colonnes])
    for i in range(3):
        ws.append([exemples_par_cle.get(c['cle'], [''] * 3)[i] for c in colonnes])

    for idx in range(len(colonnes)):
        ws.column_dimensions[chr(65 + idx)].width = 22 if idx != 2 else 32

    return wb
