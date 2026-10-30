from django.shortcuts import render
from .models import TemplateCV


def liste_templates(request):
    categorie = request.GET.get('categorie')
    if categorie in ['etudiants', 'modernes', 'professionnels']:
        templates = TemplateCV.objects.filter(est_actif=True, categorie=categorie).order_by('ordre')
    else:
        templates = TemplateCV.objects.filter(est_actif=True).order_by('ordre')

    context = {
        'templates': templates,
        'categorie_active': categorie or 'all',
        'titre': 'Modèles de CV',
    }
    return render(request, 'templates_cv/liste_templates.html', context)
