import io
import os
from datetime import datetime
from django.template.loader import render_to_string
from django.core.files.base import ContentFile
import PyPDF2
from xhtml2pdf import pisa
from certificats.champs import contexte_rendu

def generer_pdf_certificat(diplome, formation, request=None):
    """
    Génère un PDF pour un diplôme avec xhtml2pdf et le sauvegarde sur le disque.
    """
    template_diplome = formation.template_diplome
    template_path = f"certificats/modeles/{template_diplome.nom_modele_html}.html"
    context = contexte_rendu(diplome, formation, template_diplome, request=request)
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

def fusionner_pdfs(diplomes, formation=None, request=None):
    """
    Fusionne plusieurs certificats en un seul fichier PDF en mémoire.
    Génère automatiquement les PDFs manquants si la formation est fournie.
    Retourne un objet io.BytesIO contenant le PDF fusionné (positionné à 0), ou None si échec.
    """
    merger = PyPDF2.PdfMerger()
    fichiers_valides = 0
    for diplome in diplomes:
        # Si le PDF n'existe pas encore sur le disque et qu'on a la formation, on le génère
        if (not diplome.fichier_pdf or not os.path.exists(diplome.fichier_pdf.path)) and formation:
            generer_pdf_certificat(diplome, formation, request)

        if diplome.fichier_pdf and os.path.exists(diplome.fichier_pdf.path):
            try:
                merger.append(diplome.fichier_pdf.path)
                fichiers_valides += 1
            except Exception:
                pass

    if fichiers_valides == 0:
        try:
            merger.close()
        except Exception:
            pass
        return None

    output_buffer = io.BytesIO()
    merger.write(output_buffer)
    try:
        merger.close()
    except Exception:
        pass
    output_buffer.seek(0)
    return output_buffer


def generer_pdf_cv(cv, utilisateur=None, request=None, enregistrer_export=True):
    """
    Génère un PDF pour un CV avec xhtml2pdf et l'enregistre dans ExportPDF.
    Retourne un tuple : (succes: bool, resultat: io.BytesIO | ExportPDF, message: str)
    """
    from export_pdf.models import ExportPDF

    user = utilisateur or cv.utilisateur
    template_path = (
        cv.template.fichier_template
        if (cv.template and cv.template.fichier_template)
        else 'cv/modeles/moderne_aurora.html'
    )

    sections = cv.sections.all().prefetch_related('elements')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()
    social_links = cv.social_links.all()

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': social_links,
        'request': request,
        'date_generation': datetime.now(),
        'is_pdf_export': True,
    }

    try:
        html = render_to_string(template_path, context)
        pdf_file = io.BytesIO()
        pisa_status = pisa.CreatePDF(io.BytesIO(html.encode("UTF-8")), dest=pdf_file)

        if pisa_status.err:
            msg_err = f"Erreur de conversion PDF ({pisa_status.err} anomalies de parsing)"
            if enregistrer_export:
                ExportPDF.objects.create(
                    cv=cv,
                    utilisateur=user,
                    est_reussi=False,
                    message_erreur=msg_err
                )
            return False, None, msg_err

        pdf_file.seek(0)
        nom_base = f"cv_{cv.prenom}_{cv.nom}".strip('_') or f"cv_{cv.id}"
        nom_fichier = f"{nom_base}.pdf".replace(" ", "_").lower()

        if enregistrer_export:
            export_obj = ExportPDF(
                cv=cv,
                utilisateur=user,
                est_reussi=True,
            )
            export_obj.fichier.save(nom_fichier, ContentFile(pdf_file.read()))
            export_obj.save()
            pdf_file.seek(0)
            return True, export_obj, "PDF généré et enregistré avec succès."
        else:
            return True, pdf_file, "PDF généré avec succès en mémoire."

    except Exception as e:
        msg_err = f"Exception lors de la génération PDF : {str(e)}"
        if enregistrer_export:
            ExportPDF.objects.create(
                cv=cv,
                utilisateur=user,
                est_reussi=False,
                message_erreur=msg_err
            )
        return False, None, msg_err

