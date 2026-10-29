"""
Gestion des Modules et Feature Flags de la Plateforme ValoraPro (/gestion/modules/).
Permet d'activer/désactiver globalement des fonctionnalités et de piloter les modèles de CV et de Certificats.
"""

from datetime import timedelta
from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cv.models import CV
from certificats.models import Diplome, Formation
from .audit import enregistrer_audit
from .models import ModulePlateforme, ParametresSite
from .permissions import admin_requis, super_admin_requis


@admin_requis
def liste_modules_vue(request):
    """Vue d'ensemble des modules de la plateforme, de leur état et de leurs volumes."""
    params = ParametresSite.get_solo()
    modules = ModulePlateforme.objects.all().order_by('ordre')
    il_y_a_7j = timezone.now() - timedelta(days=7)

    # Statistiques d'usage par module
    stats_modules = {
        'cv': {
            'total': CV.objects.count(),
            'recents_7j': CV.objects.filter(date_creation__gte=il_y_a_7j).count(),
            'modeles_disponibles': 24,
        },
        'certificats': {
            'total_formations': Formation.objects.count(),
            'total_diplomes': Diplome.objects.count(),
            'recents_7j': Diplome.objects.filter(date_creation__gte=il_y_a_7j).count(),
            'modeles_disponibles': 4,
        },
        'lettres': {
            'total': 0,
            'recents_7j': 0,
            'modeles_disponibles': 5,
        },
        'offres': {
            'total': 0,
            'recents_7j': 0,
            'modeles_disponibles': 0,
        },
        'candidatures': {
            'total': 0,
            'recents_7j': 0,
            'modeles_disponibles': 0,
        },
        'export_pdf': {
            'total': CV.objects.count() + Diplome.objects.count(),
            'recents_7j': 0,
            'modeles_disponibles': 0,
        }
    }

    # Liste des 4 modèles officiels de certificats
    modeles_certificats = [
        {'id': 'classique', 'nom': 'Classique Académique', 'description': 'Cadre institutionnel noble avec filet doré', 'statut': True},
        {'id': 'moderne', 'nom': 'Moderne Pro', 'description': 'Bandeau vertical bleu nuit et structure dynamique', 'statut': True},
        {'id': 'elegant', 'nom': 'Élégant Floral', 'description': 'Ornements floraux et calligraphie raffinée', 'statut': True},
        {'id': 'prestige', 'nom': 'Prestige Impérial', 'description': 'Double bordure dorée et couronnes royales', 'statut': True},
    ]

    # Modèles de CV phares
    modeles_cv_phares = [
        {'id': 'moderne', 'nom': 'Moderne', 'categorie': 'Polyvalent', 'statut': True},
        {'id': 'classique', 'nom': 'Classique', 'categorie': 'Traditionnel', 'statut': True},
        {'id': 'elegant', 'nom': 'Élégant', 'categorie': 'Cadre / Direction', 'statut': True},
        {'id': 'prestige', 'nom': 'Prestige', 'categorie': 'Luxe & Finance', 'statut': True},
        {'id': 'minimaliste', 'nom': 'Minimaliste', 'categorie': 'Épuré', 'statut': True},
        {'id': 'tech', 'nom': 'Tech Developer', 'categorie': 'Ingénierie & IT', 'statut': True},
        {'id': 'creative', 'nom': 'Créatif', 'categorie': 'Design & Art', 'statut': True},
        {'id': 'executive', 'nom': 'Executive', 'categorie': 'Management', 'statut': True},
    ]

    contexte = {
        'page_titre': "Gestion des Modules & Feature Flags",
        'params': params,
        'modules': modules,
        'stats_modules': stats_modules,
        'modeles_certificats': modeles_certificats,
        'modeles_cv_phares': modeles_cv_phares,
    }
    return render(request, 'gestion/modules_liste.html', contexte)


@super_admin_requis
@require_POST
def toggle_module_vue(request, module_id):
    """Bascule l'état d'activation d'un module (Feature Flag)."""
    module = get_object_or_404(ModulePlateforme, pk=module_id)
    module.est_actif = not module.est_actif
    module.save()

    action_code = 'activation_module' if module.est_actif else 'desactivation_module'
    statut_txt = "activé" if module.est_actif else "désactivé"

    enregistrer_audit(
        request,
        action=action_code,
        module='parametres',
        description=f"Le module '{module.nom}' ({module.code}) a été {statut_txt} globalement.",
        statut='succes'
    )

    messages.success(request, f"Le module « {module.nom} » est désormais {statut_txt}.")
    return redirect('gestion:liste_modules')
