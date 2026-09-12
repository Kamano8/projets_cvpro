import io
import os
from datetime import datetime
from django.template.loader import render_to_string
from django.core.files.base import ContentFile
import PyPDF2
from xhtml2pdf import pisa

def generer_pdf_certificat(diplome, formation, request=None):
    """
    Génère un PDF pour un diplôme avec xhtml2pdf et le sauvegarde sur le disque.
    """
    template_diplome = formation.template_diplome
    template_path = f"certificats/modeles/{template_diplome.nom_modele_html}.html"
    context = {
        'diplome': diplome,
        'formation': formation,
        'template': template_diplome,
        'date_generation': datetime.now(),
        'request': request,
    }
    html = render_to_string(template_path, context)

    pdf_file = io.BytesIO()
    pisa_status = pisa.CreatePDF(io.BytesIO(html.encode("UTF-8")), dest=pdf_file)

    if not pisa_status.err:
        pdf_file.seek(0)
        filename = (
            f"certificat_{diplome.etudiant_nom}_{diplome.etudiant_prenom}.pdf"
            .replace(" ", "_").lower()
        )
        diplome.fichier_pdf.save(filename, ContentFile(pdf_file.read()))
        return True
    return False

def fusionner_pdfs(diplomes):
    """
    Fusionne plusieurs certificats en un seul fichier PDF en mémoire.
    Retourne un objet io.BytesIO contenant le PDF fusionné, ou None si échec.
    """
    merger = PyPDF2.PdfMerger()
    fichiers_valides = 0
    for diplome in diplomes:
        if diplome.fichier_pdf and os.path.exists(diplome.fichier_pdf.path):
            merger.append(diplome.fichier_pdf.path)
            fichiers_valides += 1

    if fichiers_valides == 0:
        merger.close()
        return None

    output_buffer = io.BytesIO()
    merger.write(output_buffer)
    merger.close()
    output_buffer.seek(0)
    
    return output_buffer
