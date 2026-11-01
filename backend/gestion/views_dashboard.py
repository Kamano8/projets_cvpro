"""
Tableau de bord central de l'administration ValoraPro (/gestion/).
Fournit une vue d'ensemble des métriques de la plateforme et du journal d'audit.
"""

from datetime import timedelta
from django.db.models import Count, Q
from django.shortcuts import render
from django.utils import timezone

from comptes.models import Utilisateur
from cv.models import CV
from certificats.models import Diplome, Formation
from .models import ParametresSite, JournalAudit
from .permissions import admin_requis


@admin_requis
def dashboard_vue(request):
    """Vue principale du tableau de bord d'administration."""
    params = ParametresSite.get_solo()
    now = timezone.now()
    aujourdhui = now.date()
    il_y_a_7_jours = now - timedelta(days=7)
    il_y_a_24h = now - timedelta(hours=24)

    # Métriques Utilisateurs
    total_utilisateurs = Utilisateur.objects.count()
    nouveaux_7_jours = Utilisateur.objects.filter(date_inscription__gte=il_y_a_7_jours).count()
    utilisateurs_actifs_24h = Utilisateur.objects.filter(last_login__gte=il_y_a_24h).count()
    comptes_suspendus = Utilisateur.objects.filter(est_suspendu=True).count()

    # Métriques Contenu
    total_cvs = CV.objects.count()
    cvs_recents = CV.objects.filter(date_creation__gte=il_y_a_7_jours).count()
    
    total_formations = Formation.objects.count()
    total_certificats = Diplome.objects.count()

    # Métriques Sécurité
    echecs_24h = JournalAudit.objects.filter(
        statut__in=['echec', 'alerte'],
        date_creation__gte=il_y_a_24h
    ).count()

    admins_avec_2fa = Utilisateur.objects.filter(
        role_admin__in=[Utilisateur.ROLE_SUPER_ADMIN, Utilisateur.ROLE_SUPPORT, Utilisateur.ROLE_ANALYSTE],
        totp_active=True
    ).count()
    total_admins = Utilisateur.objects.filter(
        role_admin__in=[Utilisateur.ROLE_SUPER_ADMIN, Utilisateur.ROLE_SUPPORT, Utilisateur.ROLE_ANALYSTE]
    ).count()

    # Dernier flux d'audit (10 dernières actions)
    flux_audit = JournalAudit.objects.select_related('utilisateur', 'cible_utilisateur')[:10]

    # Derniers clients inscrits (utilisateurs standard uniquement)
    derniers_clients = Utilisateur.objects.filter(
        role_admin=Utilisateur.ROLE_UTILISATEUR
    ).annotate(
        nb_cvs=Count('cvs', distinct=True),
        nb_formations=Count('formations', distinct=True)
    ).order_by('-date_inscription')[:10]

    # Codes de secours affichés une seule fois après configuration 2FA
    nouveaux_codes_secours = request.session.pop('nouveaux_codes_secours', None)

    contexte = {
        'page_titre': 'Tableau de bord',
        'params': params,
        'kpi': {
            'total_utilisateurs': total_utilisateurs,
            'nouveaux_7_jours': nouveaux_7_jours,
            'actifs_24h': utilisateurs_actifs_24h,
            'comptes_suspendus': comptes_suspendus,
            'total_cvs': total_cvs,
            'cvs_recents': cvs_recents,
            'total_formations': total_formations,
            'total_certificats': total_certificats,
            'echecs_24h': echecs_24h,
            'admins_avec_2fa': admins_avec_2fa,
            'total_admins': total_admins,
        },
        'flux_audit': flux_audit,
        'derniers_clients': derniers_clients,
        'nouveaux_codes_secours': nouveaux_codes_secours,
    }

    return render(request, 'gestion/dashboard.html', contexte)
