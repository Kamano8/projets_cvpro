"""
Vues de Support & Assistance (Phase 3).
Comprend :
- Formulaire public / utilisateur universel (anti-spam, capture, métadonnées)
- Boîte de réception d'administration (/gestion/support/)
- Fiche de ticket détaillée avec réponses par email et notes internes
"""

import os
from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import escape, strip_tags
from django.views.decorators.http import require_POST

from .audit import enregistrer_audit
from .models import ParametresSite, ReponseTicket, TicketSupport
from .permissions import admin_requis, non_analyste_requis


# ==============================================================================
# CONTACT & ASSISTANCE CÔTÉ UTILISATEUR (PUBLIC / FLOTTANT)
# ==============================================================================

@require_POST
def creer_ticket_public_vue(request):
    """
    Point de terminaison public pour soumettre un ticket ou signalement d'aide.
    Accessible en AJAX (depuis le widget flottant) ou formulaire standard.
    Protégé par honeypot anti-spam et limitation de débit par IP.
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')
    
    # 1. Protection Anti-Spam Honeypot (champ caché qui doit être vide)
    champ_piege = request.POST.get('website_hp', '').strip()
    if champ_piege:
        # Robot détecté : on fait semblant que tout s'est bien passé
        if is_ajax:
            return JsonResponse({'succes': True, 'message': "Demande reçue avec succès."})
        messages.success(request, "Votre demande a été transmise à notre équipe support.")
        return redirect(request.META.get('HTTP_REFERER', '/'))

    # 2. Limitation de débit (Rate limiting : 5 tickets par 10 min par IP)
    ip_client = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', '')).split(',')[0].strip()
    cache_key_rate = f"rate_limit_support_{ip_client}"
    nb_soumissions = cache.get(cache_key_rate, 0)
    if nb_soumissions >= 5:
        msg_trop = "Trop de demandes envoyées récemment. Veuillez patienter 10 minutes avant de renvoyer un message."
        if is_ajax:
            return JsonResponse({'succes': False, 'erreur': msg_trop}, status=429)
        messages.error(request, msg_trop)
        return redirect(request.META.get('HTTP_REFERER', '/'))

    # 3. Récupération & validation des champs
    nom = request.POST.get('nom', '').strip()
    email = request.POST.get('email', '').strip()
    sujet = request.POST.get('sujet', '').strip()
    message = request.POST.get('message', '').strip()
    type_demande = request.POST.get('type_demande', 'question')
    page_url = request.POST.get('page_url', '').strip() or request.META.get('HTTP_REFERER', '')
    user_agent = request.META.get('HTTP_USER_AGENT', '')[:490]
    capture = request.FILES.get('capture_ecran')

    # Si l'utilisateur est connecté, préremplir
    if request.user.is_authenticated:
        if not nom:
            nom = request.user.get_full_name() or request.user.username
        if not email:
            email = request.user.email

    if not email or not message:
        msg_err = "L'adresse email et le message sont obligatoires."
        if is_ajax:
            return JsonResponse({'succes': False, 'erreur': msg_err}, status=400)
        messages.error(request, msg_err)
        return redirect(request.META.get('HTTP_REFERER', '/'))

    if not sujet:
        sujet = f"Demande {type_demande.capitalize()} de {nom or email}"

    # 4. Création du ticket
    ticket = TicketSupport.objects.create(
        demandeur=request.user if request.user.is_authenticated else None,
        nom_demandeur=nom or "Visiteur",
        email_demandeur=email,
        type_demande=type_demande,
        sujet=sujet,
        message=message,
        capture_ecran=capture,
        page_url=page_url[:490],
        user_agent=user_agent,
        ip_adresse=ip_client,
        statut='nouveau',
        priorite='urgente' if type_demande in ['bug', 'signalement'] else 'normale'
    )

    # Incrémenter le rate limiter
    cache.set(cache_key_rate, nb_soumissions + 1, timeout=600)

    # 5. Notification email immédiate à l'administrateur
    params = ParametresSite.get_solo()
    email_destinataire = params.email_support or settings.DEFAULT_FROM_EMAIL
    try:
        sujet_notif = f"[ValoraPro Support] Nouveau ticket #{ticket.id} : {sujet}"
        corps_texte = (
            f"Un nouveau ticket d'assistance vient d'être déposé sur ValoraPro.\n\n"
            f"• Ticket : #{ticket.id}\n"
            f"• Demandeur : {ticket.nom_demandeur} ({ticket.email_demandeur})\n"
            f"• Type : {ticket.get_type_demande_display()}\n"
            f"• Page : {ticket.page_url}\n\n"
            f"Message :\n{message}\n\n"
            f"Consulter et répondre dans l'espace gestion :\n"
            f"{request.build_absolute_uri(reverse('gestion:detail_ticket', kwargs={'ticket_id': ticket.id}))}"
        )
        email_msg = EmailMultiAlternatives(
            subject=sujet_notif,
            body=corps_texte,
            from_email=f"{params.nom_site} Support <{settings.DEFAULT_FROM_EMAIL}>",
            to=[email_destinataire],
            reply_to=[ticket.email_demandeur]
        )
        email_msg.send(fail_silently=True)
    except Exception:
        pass

    # 6. Audit
    enregistrer_audit(
        request=request,
        action='autre',
        module='support',
        description=f"Dépôt du ticket #{ticket.id} ({ticket.get_type_demande_display()}) par {ticket.email_demandeur}",
        statut='succes'
    )

    msg_ok = "Votre message a été transmis avec succès à notre équipe. Nous vous répondrons par email très rapidement."
    if is_ajax:
        return JsonResponse({
            'succes': True,
            'message': msg_ok,
            'ticket_id': ticket.id
        })

    messages.success(request, msg_ok)
    return redirect(request.META.get('HTTP_REFERER', '/'))


# ==============================================================================
# BOÎTE DE RÉCEPTION ADMIN (/gestion/support/)
# ==============================================================================

@admin_requis
def liste_tickets_vue(request):
    """
    Boîte de réception des tickets de support pour l'équipe admin.
    """
    statut_filtre = request.GET.get('statut', '')
    type_filtre = request.GET.get('type', '')
    priorite_filtre = request.GET.get('priorite', '')
    recherche = request.GET.get('q', '').strip()

    qs = TicketSupport.objects.select_related('demandeur', 'assigne_a').all()

    if statut_filtre:
        qs = qs.filter(statut=statut_filtre)
    if type_filtre:
        qs = qs.filter(type_demande=type_filtre)
    if priorite_filtre:
        qs = qs.filter(priorite=priorite_filtre)
    if recherche:
        qs = qs.filter(
            Q(sujet__icontains=recherche) |
            Q(message__icontains=recherche) |
            Q(nom_demandeur__icontains=recherche) |
            Q(email_demandeur__icontains=recherche)
        )

    # Statistiques d'en-tête
    total_tickets = TicketSupport.objects.count()
    nouveaux_count = TicketSupport.objects.filter(statut='nouveau').count()
    en_cours_count = TicketSupport.objects.filter(statut='en_cours').count()
    resolus_count = TicketSupport.objects.filter(statut='resolu').count()

    paginator = Paginator(qs, 20)
    page_number = request.GET.get('page')
    tickets_page = paginator.get_page(page_number)

    contexte = {
        'page_titre': "Support & Assistance",
        'tickets': tickets_page,
        'total_tickets': total_tickets,
        'nouveaux_count': nouveaux_count,
        'en_cours_count': en_cours_count,
        'resolus_count': resolus_count,
        'statut_filtre': statut_filtre,
        'type_filtre': type_filtre,
        'priorite_filtre': priorite_filtre,
        'recherche': recherche,
    }
    return render(request, 'gestion/tickets_liste.html', contexte)


# ==============================================================================
# DÉTAIL DU TICKET & GESTION DES RÉPONSES (/gestion/support/<id>/)
# ==============================================================================

@admin_requis
def detail_ticket_vue(request, ticket_id):
    """
    Fiche détaillée d'un ticket :
    - Contexte technique complet (page, navigateur, IP, capture)
    - Historique des échanges
    - Formulaire de réponse par email ou de note interne
    - Changement de statut et assignation
    """
    ticket = get_object_or_404(TicketSupport.objects.select_related('demandeur', 'assigne_a'), id=ticket_id)
    reponses = ticket.reponses.select_related('auteur').all()

    if request.method == 'POST':
        # 1. Action de changement d'état / assignation
        action = request.POST.get('action')
        
        if action == 'modifier_statut':
            nouveau_statut = request.POST.get('statut')
            nouvelle_priorite = request.POST.get('priorite')
            if nouveau_statut in dict(TicketSupport.STATUTS_CHOICES):
                ancien = ticket.statut
                ticket.statut = nouveau_statut
                ticket.priorite = nouvelle_priorite or ticket.priorite
                ticket.save(update_fields=['statut', 'priorite', 'date_mise_a_jour'])

                enregistrer_audit(
                    request=request,
                    action='changement_statut_ticket',
                    module='support',
                    description=f"Ticket #{ticket.id} : statut passé de '{ancien}' à '{nouveau_statut}'",
                    statut='succes'
                )
                messages.success(request, f"Statut mis à jour : {ticket.get_statut_display()}.")
                return redirect('gestion:detail_ticket', ticket_id=ticket.id)

        elif action == 'assigner':
            if request.POST.get('assigner_a_moi'):
                ticket.assigne_a = request.user
                if ticket.statut == 'nouveau':
                    ticket.statut = 'en_cours'
                ticket.save(update_fields=['assigne_a', 'statut', 'date_mise_a_jour'])
                messages.success(request, "Ticket pris en charge et assigné à vous.")
                return redirect('gestion:detail_ticket', ticket_id=ticket.id)

        elif action == 'repondre':
            contenu_reponse = request.POST.get('message_reponse', '').strip()
            est_note = request.POST.get('est_note_interne') == '1'

            if not contenu_reponse:
                messages.error(request, "Le message de réponse ne peut pas être vide.")
                return redirect('gestion:detail_ticket', ticket_id=ticket.id)

            reponse = ReponseTicket.objects.create(
                ticket=ticket,
                auteur=request.user,
                message=contenu_reponse,
                est_note_interne=est_note,
                envoye_par_email=not est_note
            )

            # Si ce n'est pas une note interne, expédier par email au demandeur
            if not est_note:
                params = ParametresSite.get_solo()
                sujet_reponse = f"Re: [Ticket #{ticket.id}] {ticket.sujet}"
                corps_texte = (
                    f"Bonjour {ticket.nom_demandeur},\n\n"
                    f"Une réponse a été apportée à votre demande par notre équipe support :\n\n"
                    f"--------------------------------------------------\n"
                    f"{contenu_reponse}\n"
                    f"--------------------------------------------------\n\n"
                    f"Vous pouvez répondre directement à cet email si vous avez des questions complémentaires.\n\n"
                    f"Cordialement,\n"
                    f"L'équipe {params.nom_site}\n"
                    f"{params.email_support}"
                )

                try:
                    email_msg = EmailMultiAlternatives(
                        subject=sujet_reponse,
                        body=corps_texte,
                        from_email=f"{params.nom_site} Support <{settings.DEFAULT_FROM_EMAIL}>",
                        to=[ticket.email_demandeur],
                        reply_to=[params.email_support or settings.DEFAULT_FROM_EMAIL]
                    )
                    email_msg.send(fail_silently=False)
                    reponse.envoye_par_email = True
                    reponse.save(update_fields=['envoye_par_email'])
                except Exception as e:
                    reponse.envoye_par_email = False
                    reponse.save(update_fields=['envoye_par_email'])
                    messages.warning(request, f"Réponse enregistrée, mais l'envoi d'email a échoué ({e}).")

                # Passer le ticket en 'en_cours' ou 'resolu' selon case
                if request.POST.get('marquer_resolu') == '1':
                    ticket.statut = 'resolu'
                elif ticket.statut == 'nouveau':
                    ticket.statut = 'en_cours'
                ticket.save(update_fields=['statut', 'date_mise_a_jour'])

                enregistrer_audit(
                    request=request,
                    action='reponse_ticket',
                    module='support',
                    description=f"Réponse envoyée par email à {ticket.email_demandeur} sur ticket #{ticket.id}",
                    statut='succes'
                )
                messages.success(request, f"Réponse expédiée avec succès à {ticket.email_demandeur}.")
            else:
                enregistrer_audit(
                    request=request,
                    action='reponse_ticket',
                    module='support',
                    description=f"Ajout d'une note interne sur le ticket #{ticket.id}",
                    statut='succes'
                )
                messages.success(request, "Note interne enregistrée.")

            return redirect('gestion:detail_ticket', ticket_id=ticket.id)

    contexte = {
        'page_titre': f"Ticket #{ticket.id}",
        'ticket': ticket,
        'reponses': reponses,
    }
    return render(request, 'gestion/ticket_detail.html', contexte)
