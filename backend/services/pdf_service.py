"""
Service de génération PDF via Playwright (Chromium headless).
Produit un PDF haute fidélité identique au rendu navigateur,
en naviguant vers l'URL de prévisualisation du CV (images, fonts, CSS inclus).
"""
import io
import threading
from datetime import datetime

from django.template.loader import render_to_string
from django.core.files.base import ContentFile


def _generer_pdf_depuis_url(preview_url: str, session_cookie: dict) -> bytes:
    """
    Lance Playwright dans un thread dédié pour éviter les conflits asyncio.
    Navigue vers l'URL de preview avec le cookie de session Django.
    """
    result = {}

    def _run():
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-setuid-sandbox']
                )
                context = browser.new_context()

                # Injecter le cookie de session pour l'authentification
                if session_cookie:
                    context.add_cookies([session_cookie])

                page = context.new_page()
                page.goto(preview_url, wait_until='networkidle', timeout=30000)

                pdf_bytes = page.pdf(
                    format='A4',
                    print_background=True,
                    margin={
                        'top': '0',
                        'bottom': '0',
                        'left': '0',
                        'right': '0',
                    }
                )
                browser.close()
                result['pdf'] = pdf_bytes
        except Exception as e:
            result['error'] = str(e)

    t = threading.Thread(target=_run)
    t.start()
    t.join(timeout=60)

    if 'error' in result:
        raise RuntimeError(result['error'])
    if 'pdf' not in result:
        raise RuntimeError("Timeout ou échec de Playwright (> 60 s)")

    return result['pdf']


def _generer_pdf_depuis_html(html: str, base_url: str = None) -> bytes:
    """
    Fallback : génère un PDF depuis du HTML brut avec Playwright.
    """
    result = {}

    def _run():
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-setuid-sandbox']
                )
                page = browser.new_page()
                if base_url:
                    page.goto(base_url, wait_until='domcontentloaded', timeout=10000)
                page.set_content(html, wait_until='networkidle')
                pdf_bytes = page.pdf(
                    format='A4',
                    print_background=True,
                    margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'}
                )
                browser.close()
                result['pdf'] = pdf_bytes
        except Exception as e:
            result['error'] = str(e)

    t = threading.Thread(target=_run)
    t.start()
    t.join(timeout=60)

    if 'error' in result:
        raise RuntimeError(result['error'])
    if 'pdf' not in result:
        raise RuntimeError("Timeout Playwright (> 60 s)")
    return result['pdf']


def generer_pdf_cv(cv, utilisateur=None, request=None, enregistrer_export=True):
    """
    Génère un PDF haute fidélité pour un CV avec Playwright (Chromium headless).
    Utilise l'URL de prévisualisation du CV pour inclure images, polices et CSS.
    Retourne un tuple : (succes: bool, resultat: io.BytesIO | ExportPDF, message: str)
    """
    from export_pdf.models import ExportPDF
    from django.urls import reverse

    user = utilisateur or cv.utilisateur

    try:
        # Construire l'URL de prévisualisation absolue
        if request is not None:
            preview_path = reverse('cv:preview_cv', kwargs={'pk': cv.pk})
            preview_url = request.build_absolute_uri(preview_path)

            # Récupérer le cookie de session Django pour l'auth Playwright
            session_key = request.COOKIES.get('sessionid', '')
            domain = request.get_host().split(':')[0]
            session_cookie = {
                'name': 'sessionid',
                'value': session_key,
                'domain': domain,
                'path': '/',
                'httpOnly': True,
                'secure': False,
            } if session_key else None

            pdf_bytes = _generer_pdf_depuis_url(preview_url, session_cookie)
        else:
            # Fallback sans request : rendu HTML brut
            template_path = (
                cv.template.fichier_template
                if (cv.template and cv.template.fichier_template)
                else 'cv/modeles/moderne_aurora.html'
            )
            context = {
                'cv': cv,
                'sections': cv.sections.all().prefetch_related('elements'),
                'competences': cv.competences.all(),
                'langues': cv.langues.all(),
                'hobbies': cv.hobbies.all(),
                'social_links': cv.social_links.all(),
                'date_generation': datetime.now(),
                'is_pdf_export': True,
            }
            html = render_to_string(template_path, context)
            pdf_bytes = _generer_pdf_depuis_html(html)

        pdf_file = io.BytesIO(pdf_bytes)
        nom_base = f"cv_{cv.prenom}_{cv.nom}".strip('_') or f"cv_{cv.id}"
        nom_fichier = f"{nom_base}.pdf".replace(" ", "_").lower()

        if enregistrer_export:
            export_obj = ExportPDF(cv=cv, utilisateur=user, est_reussi=True)
            export_obj.fichier.save(nom_fichier, ContentFile(pdf_bytes))
            export_obj.save()
            return True, export_obj, "PDF généré et enregistré avec succès."
        else:
            pdf_file.seek(0)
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
