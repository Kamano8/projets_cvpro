from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from cv.models import CV


@login_required
def exporter_pdf(request, cv_id):
    """
    Affiche le CV en plein écran avec le dialogue d'impression du navigateur.
    L'utilisateur peut enregistrer en PDF via "Enregistrer en PDF" dans le dialogue d'impression.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    sections = cv.sections.all().prefetch_related('elements')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()

    template_path = cv.template.fichier_template if cv.template else 'cv/modeles/classique.html'

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': cv.social_links.all(),
        'titre': f'Exporter {cv.titre}',
        'template_path': template_path,
    }
    return render(request, 'export_pdf/exporter_pdf.html', context)
