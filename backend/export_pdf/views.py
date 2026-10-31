from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib import messages

from cv.models import CV
from .models import ExportPDF
from services.pdf_service import generer_pdf_cv


@login_required
def exporter_pdf(request, cv_id):
    """
    Vue de prévisualisation et d'impression A4 haute fidélité.
    Affiche le CV avec une barre d'action permettant l'impression/sauvegarde
    PDF vectoriel via le navigateur, ou le téléchargement direct serveur.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    sections = cv.sections.all().prefetch_related('elements')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()
    social_links = cv.social_links.all()

    template_path = (
        cv.template.fichier_template
        if (cv.template and cv.template.fichier_template)
        else 'cv/modeles/moderne_aurora.html'
    )

    # Tracer l'intention d'export dans l'historique
    ExportPDF.objects.create(
        cv=cv,
        utilisateur=request.user,
        est_reussi=True,
    )

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': social_links,
        'titre': f'Exporter {cv.titre}',
        'template_path': template_path,
    }
    return render(request, 'export_pdf/exporter_pdf.html', context)


@login_required
def telecharger_pdf(request, cv_id):
    """
    Génération et téléchargement direct du PDF depuis le serveur.
    Retourne directement le flux binaire PDF au client HTTP.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    succes, export_ou_buffer, msg = generer_pdf_cv(
        cv=cv,
        utilisateur=request.user,
        request=request,
        enregistrer_export=True
    )

    if succes and export_ou_buffer:
        nom_base = f"cv_{cv.prenom}_{cv.nom}".strip('_') or f"cv_{cv.id}"
        nom_fichier = f"{nom_base}.pdf".replace(" ", "_").lower()

        # Si export_ou_buffer est une instance ExportPDF
        if hasattr(export_ou_buffer, 'fichier') and export_ou_buffer.fichier:
            export_ou_buffer.fichier.open('rb')
            contenu = export_ou_buffer.fichier.read()
            export_ou_buffer.fichier.close()
        elif hasattr(export_ou_buffer, 'getvalue'):
            contenu = export_ou_buffer.getvalue()
        else:
            messages.error(request, "Impossible de lire le fichier PDF généré.")
            return redirect('export_pdf:exporter_pdf', cv_id=cv.id)

        response = HttpResponse(contenu, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
        return response

    messages.error(request, f"Échec de la génération PDF côté serveur : {msg}")
    return redirect('export_pdf:exporter_pdf', cv_id=cv.id)


@login_required
def historique_exports(request, cv_id):
    """
    Retourne la liste des exports PDF réalisés pour ce CV.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    exports = cv.exports_pdf.filter(utilisateur=request.user).order_by('-date_export')[:20]

    data = [
        {
            'id': exp.id,
            'date': exp.date_export.strftime('%d/%m/%Y %H:%M'),
            'est_reussi': exp.est_reussi,
            'fichier_url': exp.fichier.url if exp.fichier else None,
            'erreur': exp.message_erreur,
        }
        for exp in exports
    ]
    return JsonResponse({'success': True, 'exports': data})
