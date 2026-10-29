"""
Gestion des Utilisateurs de la Plateforme ValoraPro (/gestion/utilisateurs/).
Annuaire, métriques par utilisateur (CVs, Certificats), fiche détaillée, modération et traçabilité RGPD.
"""

import csv
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from cv.models import CV
from certificats.models import Diplome, Formation
from .audit import enregistrer_audit
from .models import JournalAudit, ParametresSite
from .permissions import admin_requis, super_admin_requis, non_analyste_requis

Utilisateur = get_user_model()


@admin_requis
def liste_utilisateurs_vue(request):
    """
    Annuaire complet des utilisateurs avec recherche, filtres et volumes d'activité (CVs, Formations).
    """
    params = ParametresSite.get_solo()
    now = timezone.now()

    # Base queryset annotée avec les compteurs
    queryset = Utilisateur.objects.annotate(
        nb_cvs=Count('cvs', distinct=True),
        nb_formations=Count('formations', distinct=True)
    ).order_by('-date_joined')

    # Filtres
    q = request.GET.get('q', '').strip()
    role = request.GET.get('role', '').strip()
    statut = request.GET.get('statut', '').strip()
    activite = request.GET.get('activite', '').strip()
    tri = request.GET.get('tri', '').strip()

    if q:
        queryset = queryset.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q) |
            Q(telephone__icontains=q) |
            Q(ville__icontains=q)
        )

    if role:
        queryset = queryset.filter(role_admin=role)

    if statut == 'actif':
        queryset = queryset.filter(is_active=True, est_suspendu=False)
    elif statut == 'suspendu':
        queryset = queryset.filter(est_suspendu=True)
    elif statut == 'inactif':
        queryset = queryset.filter(is_active=False)

    if activite == 'actif_24h':
        queryset = queryset.filter(last_login__gte=now - timedelta(hours=24))
    elif activite == 'actif_7j':
        queryset = queryset.filter(last_login__gte=now - timedelta(days=7))
    elif activite == 'jamais_connecte':
        queryset = queryset.filter(last_login__isnull=True)

    if tri == 'cvs_desc':
        queryset = queryset.order_by('-nb_cvs', '-date_joined')
    elif tri == 'formations_desc':
        queryset = queryset.order_by('-nb_formations', '-date_joined')
    elif tri == 'derniere_connexion':
        queryset = queryset.order_by('-last_login')
    elif tri == 'anciennete':
        queryset = queryset.order_by('date_joined')

    # Export CSV demandé ?
    if request.GET.get('export') == 'csv':
        motif = request.GET.get('motif_export', 'Export officiel de l\'annuaire utilisateurs')
        enregistrer_audit(
            request,
            action='export_csv',
            module='utilisateurs',
            description=f"Export CSV de la liste des utilisateurs ({queryset.count()} comptes)",
            statut='succes',
            motif_justification=motif
        )

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        nom_f = f"utilisateurs_valorapro_{now.strftime('%Y%m%d_%H%M%S')}.csv"
        response['Content-Disposition'] = f'attachment; filename="{nom_f}"'
        response.write('\ufeff')
        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'ID', 'Nom d\'utilisateur', 'Nom complet', 'Email', 'Téléphone',
            'Rôle Admin', 'Statut', 'Inscrit le', 'Dernière connexion',
            'Dernière IP', 'Nombre CVs', 'Nombre Formations'
        ])

        for u in queryset[:5000]:
            statut_txt = "Suspendu" if u.est_suspendu else ("Actif" if u.is_active else "Inactif")
            writer.writerow([
                u.id,
                u.username,
                f"{u.first_name} {u.last_name}".strip(),
                u.email,
                u.telephone or '-',
                u.get_role_admin_display(),
                statut_txt,
                u.date_joined.strftime('%Y-%m-%d %H:%M') if u.date_joined else '-',
                u.last_login.strftime('%Y-%m-%d %H:%M') if u.last_login else 'Jamais',
                u.derniere_ip or '-',
                u.nb_cvs,
                u.nb_formations
            ])

        return response

    # Pagination
    paginator = Paginator(queryset, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistiques d'en-tête
    stats = {
        'total': Utilisateur.objects.count(),
        'actifs_7j': Utilisateur.objects.filter(last_login__gte=now - timedelta(days=7)).count(),
        'suspendus': Utilisateur.objects.filter(est_suspendu=True).count(),
        'admins': Utilisateur.objects.filter(role_admin__in=[
            Utilisateur.ROLE_SUPER_ADMIN,
            Utilisateur.ROLE_SUPPORT,
            Utilisateur.ROLE_ANALYSTE
        ]).count()
    }

    contexte = {
        'page_titre': "Annuaire des Utilisateurs",
        'params': params,
        'page_obj': page_obj,
        'stats': stats,
        'roles_choices': Utilisateur.ROLES_CHOICES,
        'filtres': {
            'q': q,
            'role': role,
            'statut': statut,
            'activite': activite,
            'tri': tri
        }
    }
    return render(request, 'gestion/utilisateurs_liste.html', contexte)


@admin_requis
def fiche_utilisateur_vue(request, user_id):
    """
    Fiche détaillée d'un utilisateur : informations de compte, volumes et détails des créations,
    actions administratives (suspension, rôle, mot de passe) et traçabilité RGPD.
    """
    cible = get_object_or_404(Utilisateur, pk=user_id)
    params = ParametresSite.get_solo()

    # Consultation de la fiche journalisée
    enregistrer_audit(
        request,
        action='consultation_fiche',
        module='utilisateurs',
        description=f"Consultation de la fiche de {cible.username} (ID: {cible.id})",
        cible_utilisateur=cible,
        statut='succes'
    )

    # Récupération des créations de cet utilisateur
    cvs = CV.objects.filter(utilisateur=cible).order_by('-date_modification')
    formations = Formation.objects.filter(formateur=cible).annotate(
        nb_diplomes=Count('diplomes')
    ).order_by('-date_creation')
    total_diplomes = Diplome.objects.filter(formation__formateur=cible).count()

    # Historique d'audit concernant cet utilisateur
    audits_concernes = JournalAudit.objects.filter(
        Q(utilisateur=cible) | Q(cible_utilisateur=cible)
    ).order_by('-date_creation')[:15]

    contexte = {
        'page_titre': f"Fiche Utilisateur — {cible.username}",
        'params': params,
        'cible': cible,
        'cvs': cvs,
        'formations': formations,
        'total_diplomes': total_diplomes,
        'audits_concernes': audits_concernes,
        'roles_choices': Utilisateur.ROLES_CHOICES,
    }
    return render(request, 'gestion/utilisateur_fiche.html', contexte)


@non_analyste_requis
def action_utilisateur_vue(request, user_id):
    """
    Exécution d'actions administratives sur un compte :
    - Suspendre / Réactiver
    - Changer de rôle
    - Générer lien de réinitialisation de mot de passe
    - Supprimer / Anonymiser le compte
    """
    if request.method != 'POST':
        return redirect('gestion:fiche_utilisateur', user_id=user_id)

    cible = get_object_or_404(Utilisateur, pk=user_id)
    action = request.POST.get('action')
    motif = request.POST.get('motif', '').strip()

    # 1. SUSPENSION / RÉACTIVATION
    if action == 'toggle_suspension':
        if cible.est_super_admin and request.user != cible:
            messages.error(request, "Impossible de suspendre un Super Administrateur.")
            return redirect('gestion:fiche_utilisateur', user_id=user_id)

        cible.est_suspendu = not cible.est_suspendu
        if cible.est_suspendu:
            cible.motif_suspension = motif or "Suspension administrative"
            cible.date_suspension = timezone.now()
            action_code = 'suspension_compte'
            msg = f"Le compte de {cible.username} a été suspendu."
        else:
            cible.motif_suspension = ""
            cible.date_suspension = None
            action_code = 'reactivation_compte'
            msg = f"Le compte de {cible.username} a été réactivé."

        cible.save(update_fields=['est_suspendu', 'motif_suspension', 'date_suspension'])

        enregistrer_audit(
            request,
            action=action_code,
            module='utilisateurs',
            description=msg,
            cible_utilisateur=cible,
            motif_justification=motif,
            statut='succes'
        )
        messages.success(request, msg)
        return redirect('gestion:fiche_utilisateur', user_id=user_id)

    # 2. CHANGEMENT DE RÔLE (SUPER ADMIN REQUIS)
    elif action == 'changer_role':
        if not request.user.est_super_admin:
            messages.error(request, "Seul un Super Administrateur peut modifier les rôles.")
            return redirect('gestion:fiche_utilisateur', user_id=user_id)

        nouveau_role = request.POST.get('role_admin')
        if nouveau_role in dict(Utilisateur.ROLES_CHOICES):
            ancien_role = cible.get_role_admin_display()
            cible.role_admin = nouveau_role
            if nouveau_role == Utilisateur.ROLE_SUPER_ADMIN:
                cible.is_staff = True
            cible.save(update_fields=['role_admin', 'is_staff'])

            enregistrer_audit(
                request,
                action='changement_role',
                module='auth',
                description=f"Changement de rôle pour {cible.username} : {ancien_role} -> {cible.get_role_admin_display()}",
                cible_utilisateur=cible,
                statut='succes'
            )
            messages.success(request, f"Le rôle de {cible.username} a été mis à jour.")
        return redirect('gestion:fiche_utilisateur', user_id=user_id)

    # 3. GÉNÉRATION DE LIEN DE RÉINITIALISATION DE MOT DE PASSE
    elif action == 'generer_reset_mdp':
        token = default_token_generator.make_token(cible)
        uid = urlsafe_base64_encode(force_bytes(cible.pk))
        lien_reset = request.build_absolute_uri(f"/comptes/mot-de-passe/reinitialiser/{uid}/{token}/")

        enregistrer_audit(
            request,
            action='envoi_lien_reset_mdp',
            module='auth',
            description=f"Lien de réinitialisation sécurisé généré pour {cible.username} ({cible.email})",
            cible_utilisateur=cible,
            motif_justification=motif or "Demande de réinitialisation par l'utilisateur",
            statut='succes'
        )

        messages.info(request, f"Lien de réinitialisation généré : {lien_reset}")
        return redirect('gestion:fiche_utilisateur', user_id=user_id)

    # 4. SUPPRESSION / ANONYMISATION
    elif action == 'supprimer':
        if not request.user.est_super_admin:
            messages.error(request, "Seul un Super Administrateur peut supprimer un compte.")
            return redirect('gestion:fiche_utilisateur', user_id=user_id)

        if cible == request.user:
            messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
            return redirect('gestion:fiche_utilisateur', user_id=user_id)

        nom_cible = cible.username
        # Anonymisation conforme RGPD
        cible.username = f"anonyme_{cible.id}_{timezone.now().strftime('%Y%m%d%H%M')}"
        cible.email = f"anonyme_{cible.id}@valorapro.local"
        cible.first_name = "Utilisateur"
        cible.last_name = "Anonymisé"
        cible.is_active = False
        cible.est_suspendu = True
        cible.set_unusable_password()
        cible.save()

        enregistrer_audit(
            request,
            action='suppression_compte',
            module='utilisateurs',
            description=f"Compte {nom_cible} (ID: {user_id}) désactivé et anonymisé conformément au RGPD",
            motif_justification=motif or "Demande formelle de suppression de compte",
            statut='succes'
        )
        messages.success(request, f"Le compte de {nom_cible} a été anonymisé et désactivé avec succès.")
        return redirect('gestion:liste_utilisateurs')

    return redirect('gestion:fiche_utilisateur', user_id=user_id)


@non_analyste_requis
def consulter_contenu_prive_vue(request, user_id):
    """
    Point de contrôle RGPD : Consultation du contenu privé d'un utilisateur (CV ou liste étudiants).
    Exige impérativement un motif explicite et journalise l'accès.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Méthode POST requise'}, status=405)

    cible = get_object_or_404(Utilisateur, pk=user_id)
    type_contenu = request.POST.get('type_contenu')  # 'cv' ou 'formation'
    item_id = request.POST.get('item_id')
    motif = request.POST.get('motif', '').strip()

    if not motif or len(motif) < 8:
        return JsonResponse({
            'status': 'error',
            'message': 'Un motif légitime explicite (au moins 8 caractères) est obligatoire conformément au RGPD.'
        }, status=400)

    # Journalisation de l'accès au contenu privé
    enregistrer_audit(
        request,
        action='consultation_contenu',
        module='utilisateurs',
        description=f"Accès inspecté au contenu privé de type '{type_contenu}' (ID: {item_id}) appartenant à {cible.username}",
        cible_utilisateur=cible,
        motif_justification=motif,
        statut='alerte'
    )

    if type_contenu == 'cv':
        cv_obj = get_object_or_404(CV, pk=item_id, utilisateur=cible)
        return JsonResponse({
            'status': 'success',
            'type': 'cv',
            'titre': cv_obj.titre,
            'prenom': cv_obj.prenom,
            'nom': cv_obj.nom,
            'poste': cv_obj.poste_recherche,
            'email': cv_obj.email,
            'telephone': cv_obj.telephone,
            'description': cv_obj.description,
            'date_modification': cv_obj.date_modification.strftime('%d/%m/%Y %H:%M')
        })
    elif type_contenu == 'formation':
        f_obj = get_object_or_404(Formation, pk=item_id, formateur=cible)
        diplomes = list(f_obj.diplomes.values(
            'etudiant_nom', 'etudiant_prenom', 'etudiant_email', 'numero_certificat', 'date_delivrance'
        )[:50])
        return JsonResponse({
            'status': 'success',
            'type': 'formation',
            'nom': f_obj.nom,
            'organisme': f_obj.organisme,
            'duree': f_obj.duree,
            'nb_diplomes': f_obj.diplomes.count(),
            'etudiants': diplomes
        })

    return JsonResponse({'status': 'error', 'message': 'Type de contenu invalide'}, status=400)
