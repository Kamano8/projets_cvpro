"""
Vues de Communication & Campagnes de messages (Phase 3).
Comprend :
- Liste et suivi des campagnes
- Éditeur avec fusion de variables ({prenom}, {nom}, {email})
- Aperçu en direct et test à soi-même
- File d'attente (rate limiting) et historique des envois
"""

from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape, linebreaks
from django.views.decorators.http import require_GET, require_POST

from .audit import enregistrer_audit
from .models import CampagneMessage, MessageQueue, ParametresSite
from .permissions import admin_requis, non_analyste_requis

Utilisateur = get_user_model()


def resoudre_destinataires_segment(segment):
    """
    Retourne le QuerySet d'utilisateurs ciblé par un segment donné.
    """
    maintenant = timezone.now()
    qs = Utilisateur.objects.filter(is_active=True).exclude(email='')

    if segment == 'tous':
        return qs
    elif segment in ('formateurs', 'createurs_cv'):
        return qs.filter(cvs__isnull=False).distinct()
    elif segment == 'inactifs':
        limite_inactifs = maintenant - timedelta(days=30)
        return qs.filter(Q(last_login__lt=limite_inactifs) | Q(last_login__isnull=True))
    elif segment == 'recents':
        limite_recents = maintenant - timedelta(days=7)
        return qs.filter(date_joined__gte=limite_recents)
    return qs.none()


def personnaliser_message(texte, utilisateur, site_nom="CVPro"):
    """
    Remplace les variables {prenom}, {nom}, {email}, {site_nom} par les valeurs réelles.
    """
    prenom = utilisateur.first_name or utilisateur.username
    nom = utilisateur.last_name or ""
    email = utilisateur.email or ""

    texte = texte.replace("{prenom}", prenom)
    texte = texte.replace("{nom}", nom)
    texte = texte.replace("{email}", email)
    texte = texte.replace("{site_nom}", site_nom)
    return texte


# ==============================================================================
# LISTE DES CAMPAGNES (/gestion/campagnes/)
# ==============================================================================

@admin_requis
def liste_campagnes_vue(request):
    """
    Tableau de bord des campagnes de messages avec statistiques globales.
    """
    campagnes = CampagneMessage.objects.select_related('cree_par').all()

    total_campagnes = campagnes.count()
    total_envoyes = sum(c.nb_envoyes for c in campagnes)
    total_echecs = sum(c.nb_echecs for c in campagnes)

    paginator = Paginator(campagnes, 15)
    page_number = request.GET.get('page')
    campagnes_page = paginator.get_page(page_number)

    contexte = {
        'page_titre': "Campagnes & Messagerie",
        'campagnes': campagnes_page,
        'total_campagnes': total_campagnes,
        'total_envoyes': total_envoyes,
        'total_echecs': total_echecs,
    }
    return render(request, 'gestion/campagnes_liste.html', contexte)


# ==============================================================================
# ESTIMATION DU SEGMENT (AJAX)
# ==============================================================================

@admin_requis
@require_GET
def estimer_segment_vue(request):
    """
    Retourne en temps réel le nombre d'utilisateurs éligibles pour un segment.
    """
    segment = request.GET.get('segment', 'tous')
    qs = resoudre_destinataires_segment(segment)
    return JsonResponse({
        'segment': segment,
        'total': qs.count()
    })


# ==============================================================================
# CRÉATION D'UNE CAMPAGNE (/gestion/campagnes/nouvelle/)
# ==============================================================================

@admin_requis
@non_analyste_requis
def creer_campagne_vue(request):
    """
    Création d'une nouvelle campagne d'annonces :
    - Sélection du segment
    - Aperçu en direct
    - Test sur soi-même
    - Lancement de la mise en queue
    """
    params = ParametresSite.get_solo()

    if request.method == 'POST':
        action = request.POST.get('action')
        titre = request.POST.get('titre', '').strip()
        sujet = request.POST.get('sujet_email', '').strip()
        segment = request.POST.get('segment_cible', 'tous')
        contenu = request.POST.get('contenu_corps', '').strip()

        if not titre or not sujet or not contenu:
            messages.error(request, "Veuillez renseigner tous les champs obligatoires (Titre, Objet, Corps).")
            return render(request, 'gestion/campagne_nouvelle.html', {
                'page_titre': "Nouvelle Campagne",
                'titre': titre,
                'sujet_email': sujet,
                'segment_cible': segment,
                'contenu_corps': contenu,
            })

        # 1. Action : Test d'envoi à soi-même
        if action == 'tester_moi_meme':
            corps_test = personnaliser_message(contenu, request.user, site_nom=params.nom_site)
            corps_html = linebreaks(corps_test)
            try:
                email_msg = EmailMultiAlternatives(
                    subject=f"[TEST] {sujet}",
                    body=corps_test,
                    from_email=f"{params.nom_site} <{settings.DEFAULT_FROM_EMAIL}>",
                    to=[request.user.email],
                    reply_to=[params.email_support or settings.DEFAULT_FROM_EMAIL]
                )
                email_msg.attach_alternative(corps_html, "text/html")
                email_msg.send(fail_silently=False)
                messages.success(request, f"Email de test envoyé avec succès à votre adresse ({request.user.email}).")
            except Exception as e:
                messages.error(request, f"Erreur lors de l'envoi de test : {e}")

            return render(request, 'gestion/campagne_nouvelle.html', {
                'page_titre': "Nouvelle Campagne",
                'titre': titre,
                'sujet_email': sujet,
                'segment_cible': segment,
                'contenu_corps': contenu,
            })

        # 2. Action : Lancement de la campagne (mise en file d'attente)
        elif action == 'lancer':
            destinataires = resoudre_destinataires_segment(segment)
            nb_dest = destinataires.count()

            if nb_dest == 0:
                messages.warning(request, "Le segment choisi ne comporte aucun utilisateur éligible.")
                return render(request, 'gestion/campagne_nouvelle.html', {
                    'page_titre': "Nouvelle Campagne",
                    'titre': titre,
                    'sujet_email': sujet,
                    'segment_cible': segment,
                    'contenu_corps': contenu,
                })

            campagne = CampagneMessage.objects.create(
                titre=titre,
                sujet_email=sujet,
                segment_cible=segment,
                contenu_corps=contenu,
                statut='en_cours',
                nb_destinataires=nb_dest,
                cree_par=request.user,
                date_envoi=timezone.now()
            )

            # Créer la file d'attente (Queue)
            queue_items = []
            for dest in destinataires:
                corps_dest = personnaliser_message(contenu, dest, site_nom=params.nom_site)
                # Ajout lien de désinscription pour les annonces
                corps_dest += f"\n\n---\nVous recevez cet email car vous possédez un compte sur {params.nom_site}.\n"
                queue_items.append(MessageQueue(
                    campagne=campagne,
                    destinataire_user=dest,
                    destinataire_email=dest.email,
                    destinataire_nom=dest.get_full_name() or dest.username,
                    sujet=sujet,
                    corps_html=linebreaks(corps_dest),
                    statut='en_attente'
                ))
            MessageQueue.objects.bulk_create(queue_items, batch_size=500)

            # Traitement initial (avec rate-limiting de sécurité)
            traiter_envois_campagne(campagne.id, max_par_batch=50)

            enregistrer_audit(
                request=request,
                action='envoi_message_global',
                module='messages',
                description=f"Lancement de la campagne '{campagne.titre}' vers segment '{campagne.get_segment_cible_display()}' ({nb_dest} cibles)",
                statut='succes'
            )

            messages.success(request, f"Campagne lancée ! {nb_dest} messages planifiés dans la file d'attente.")
            return redirect('gestion:detail_campagne', campagne_id=campagne.id)

    return render(request, 'gestion/campagne_nouvelle.html', {
        'page_titre': "Nouvelle Campagne",
        'segments': CampagneMessage.SEGMENTS_CHOICES,
    })


# ==============================================================================
# DÉTAIL D'UNE CAMPAGNE & TRAITEMENT QUEUE (/gestion/campagnes/<id>/)
# ==============================================================================

@admin_requis
def detail_campagne_vue(request, campagne_id):
    """
    Affiche la progression, la liste des envois individuels et permet de déclencher
    l'avancement de la file d'attente.
    """
    campagne = get_object_or_404(CampagneMessage.objects.select_related('cree_par'), id=campagne_id)
    
    if request.method == 'POST' and request.POST.get('action') == 'traiter_queue':
        nb_traites = traiter_envois_campagne(campagne.id, max_par_batch=100)
        messages.info(request, f"{nb_traites} messages ont été traités dans ce lot.")
        return redirect('gestion:detail_campagne', campagne_id=campagne.id)

    messages_queue = campagne.messages_queue.all()
    paginator = Paginator(messages_queue, 25)
    page_number = request.GET.get('page')
    messages_page = paginator.get_page(page_number)

    pourcentage = 0
    if campagne.nb_destinataires > 0:
        pourcentage = int(((campagne.nb_envoyes + campagne.nb_echecs) / campagne.nb_destinataires) * 100)

    contexte = {
        'page_titre': f"Campagne : {campagne.titre}",
        'campagne': campagne,
        'messages_queue': messages_page,
        'pourcentage': min(100, pourcentage),
    }
    return render(request, 'gestion/campagne_detail.html', contexte)


def traiter_envois_campagne(campagne_id, max_par_batch=50):
    """
    Traite un lot de messages en attente avec limitation de débit (rate limiting)
    et gestion propre des échecs sans bloquer la queue.
    """
    campagne = CampagneMessage.objects.filter(id=campagne_id).first()
    if not campagne:
        return 0

    params = ParametresSite.get_solo()
    messages_a_envoyer = campagne.messages_queue.filter(statut='en_attente')[:max_par_batch]
    
    nb_reussis = 0
    nb_echecs = 0

    for item in messages_a_envoyer:
        try:
            email = EmailMultiAlternatives(
                subject=item.sujet,
                body=strip_tags(item.corps_html),
                from_email=f"{params.nom_site} <{settings.DEFAULT_FROM_EMAIL}>",
                to=[item.destinataire_email],
                reply_to=[params.email_support or settings.DEFAULT_FROM_EMAIL]
            )
            email.attach_alternative(item.corps_html, "text/html")
            email.send(fail_silently=False)

            item.statut = 'envoye'
            item.date_envoi = timezone.now()
            item.save(update_fields=['statut', 'date_envoi'])
            nb_reussis += 1
        except Exception as e:
            item.statut = 'echec'
            item.erreur_details = str(e)
            item.save(update_fields=['statut', 'erreur_details'])
            nb_echecs += 1

    campagne.nb_envoyes += nb_reussis
    campagne.nb_echecs += nb_echecs
    
    # Vérifier si tout est traité
    restants = campagne.messages_queue.filter(statut='en_attente').count()
    if restants == 0:
        campagne.statut = 'termine'
    campagne.save(update_fields=['nb_envoyes', 'nb_echecs', 'statut'])

    return nb_reussis + nb_echecs
