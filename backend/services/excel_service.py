import openpyxl
from certificats.models import Diplome
from services.pdf_service import generer_pdf_certificat

def traiter_excel_et_creer_diplomes(excel_file, formation, request=None):
    """
    Lit un fichier Excel (.xlsx) et crée les diplômes correspondants.
    Colonnes attendues : Prénom | Nom | Email | (colonnes dynamiques optionnelles)
    Retourne (count_ok, erreurs_lignes) : nombre de diplômes créés, liste d'erreurs.
    """
    wb = openpyxl.load_workbook(excel_file)
    sheet = wb.active

    headers = []
    count = 0
    erreurs_lignes = []

    for i, row in enumerate(sheet.iter_rows(values_only=True)):
        if i == 0:
            headers = [str(h).strip() if h else f"Col_{j}" for j, h in enumerate(row)]
            continue

        if all(v is None or str(v).strip() == '' for v in row):
            continue

        prenom = str(row[0]).strip() if len(row) > 0 and row[0] else ''
        nom = str(row[1]).strip() if len(row) > 1 and row[1] else ''
        email = str(row[2]).strip() if len(row) > 2 and row[2] else ''

        if not (prenom and nom and email):
            erreurs_lignes.append(f"Ligne {i + 1} : Prénom, Nom ou Email manquant.")
            continue

        donnees_dynamiques = {}
        if len(row) > 3:
            for j in range(3, len(row)):
                if j < len(headers):
                    donnees_dynamiques[headers[j]] = str(row[j]) if row[j] is not None else ''

        diplome = Diplome.objects.create(
            formation=formation,
            etudiant_prenom=prenom,
            etudiant_nom=nom,
            etudiant_email=email,
            donnees=donnees_dynamiques
        )
        generer_pdf_certificat(diplome, formation, request)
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

    headers = ["Prénom", "Nom", "Email", "Date de génération", "Numéro de série", "Email envoyé", "Statut Erreur"]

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
            "Oui" if d.email_envoye else "Non",
            d.email_erreur
        ]
        for k in donnees_keys:
            row.append(d.donnees.get(k, '') if isinstance(d.donnees, dict) else '')
        ws.append(row)

    return wb
