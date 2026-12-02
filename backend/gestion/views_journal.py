"""
Consultation et exploration du Journal d'Audit immuable (/gestion/journal/).
Fournit une traçabilité intégrale, des filtres avancés et un export CSV contrôlé et journalisé.
"""

import csv
from datetime import datetime
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .models import JournalAudit, ParametresSite
from .permissions import admin_requis
from .audit import enregistrer_audit


@admin_requis
def journal_audit_vue(request):
    """Exploration paginée et filtrée du journal d'audit."""
    params = ParametresSite.get_solo()
    queryset = JournalAudit.objects.select_related('utilisateur', 'cible_utilisateur')

    # Filtres
    q = request.GET.get('q', '').strip()
    action = request.GET.get('action', '').strip()
    module = request.GET.get('module', '').strip()
    statut = request.GET.get('statut', '').strip()
    ip = request.GET.get('ip', '').strip()
    date_debut = request.GET.get('date_debut', '').strip()
    date_fin = request.GET.get('date_fin', '').strip()

    if q:
        queryset = queryset.filter(
            Q(description__icontains=q) |
            Q(motif_justification__icontains=q) |
            Q(utilisateur__username__icontains=q) |
            Q(cible_utilisateur__username__icontains=q) |
            Q(ip_adresse__icontains=q)
        )

    if action:
        queryset = queryset.filter(action=action)

    if module:
        queryset = queryset.filter(module=module)

    if statut:
        queryset = queryset.filter(statut=statut)

    if ip:
        queryset = queryset.filter(ip_adresse=ip)

    if date_debut:
        try:
            d_start = datetime.strptime(date_debut, '%Y-%m-%d')
            if timezone.is_naive(d_start):
                d_start = timezone.make_aware(d_start)
            queryset = queryset.filter(date_creation__gte=d_start)
        except ValueError:
            pass

    if date_fin:
        try:
            d_end = datetime.strptime(date_fin, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
            if timezone.is_naive(d_end):
                d_end = timezone.make_aware(d_end)
            queryset = queryset.filter(date_creation__lte=d_end)
        except ValueError:
            pass

    # Export CSV demandé ?
    if request.GET.get('export') == 'csv':
        enregistrer_audit(
            request,
            action='export_csv',
            module='securite',
            description=f"Export CSV du journal d'audit ({queryset.count()} enregistrements)",
            statut='succes',
            motif_justification=request.GET.get('motif_export', 'Export officiel de conformité et audit')
        )

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        nom_fichier = f"audit_CVPro_{timezone.now().strftime('%Y%m%d_%H%M%S')}.csv"
        response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
        
        # BOM UTF-8 pour Excel
        response.write('\ufeff')
        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'Date & Heure (UTC)',
            'Auteur',
            'Rôle Auteur',
            'Action',
            'Module',
            'Statut',
            'Adresse IP',
            'User Agent',
            'Utilisateur Ciblé',
            'Motif Justification (RGPD)',
            'Description'
        ])

        for entry in queryset[:5000]:
            auteur = entry.utilisateur.username if entry.utilisateur else "Système"
            role = entry.utilisateur.get_role_admin_display() if entry.utilisateur else "-"
            cible = entry.cible_utilisateur.username if entry.cible_utilisateur else "-"
            writer.writerow([
                entry.date_creation.strftime('%Y-%m-%d %H:%M:%S'),
                auteur,
                role,
                entry.get_action_display(),
                entry.get_module_display(),
                entry.get_statut_display(),
                entry.ip_adresse or '-',
                entry.user_agent or '-',
                cible,
                entry.motif_justification or '-',
                entry.description
            ])

        return response

    # Pagination standard (25 lignes / page)
    paginator = Paginator(queryset, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistiques rapides
    stats_statuts = {
        'total': queryset.count(),
        'alertes': queryset.filter(statut='alerte').count(),
        'echecs': queryset.filter(statut='echec').count(),
        'succes': queryset.filter(statut='succes').count(),
    }

    contexte = {
        'page_titre': "Journal d'Audit & Sécurité",
        'params': params,
        'page_obj': page_obj,
        'stats_statuts': stats_statuts,
        'actions_choices': JournalAudit.ACTIONS_CHOICES,
        'modules_choices': JournalAudit.MODULES_CHOICES,
        'statuts_choices': JournalAudit.STATUTS_CHOICES,
        'filtres': {
            'q': q,
            'action': action,
            'module': module,
            'statut': statut,
            'ip': ip,
            'date_debut': date_debut,
            'date_fin': date_fin,
        }
    }

    return render(request, 'gestion/journal_audit.html', contexte)
