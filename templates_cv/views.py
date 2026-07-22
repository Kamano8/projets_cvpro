from django.shortcuts import render
from .models import TemplateCV


def liste_templates(request):
    templates = TemplateCV.objects.filter(est_actif=True)
    context = {
        'templates': templates,
        'titre': 'Templates de CV',
    }
    return render(request, 'templates_cv/liste_templates.html', context)
