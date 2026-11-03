"""
Vues de l'application export_pdf.
Gère l'exportation PDF des CVs, avec système de paiement conditionnel
contrôlé via les paramètres admin (ParametresSite).
"""
import secrets
from datetime import timedelta

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from cv.models import CV
from .models import ExportPDF, PaiementTelechargement
from services.pdf_service import generer_pdf_cv
from gestion.models import ParametresSite


# ─── Durée de validité d'un paiement validé (en minutes) ─────────────────────
VALIDITE_PAIEMENT_MINUTES = 15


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

    # Vérifier l'état du paiement
    params = ParametresSite.get_solo()
    paiement_requis = False
    if params.paiement_telechargement_actif:
        seuil = timezone.now() - timedelta(minutes=VALIDITE_PAIEMENT_MINUTES)
        paiement_valide = PaiementTelechargement.objects.filter(
            cv=cv,
            utilisateur=request.user,
            statut='valide',
            date_validation__gte=seuil,
        ).exists()
        paiement_requis = not paiement_valide

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': social_links,
        'titre': f'Exporter {cv.titre}',
        'template_path': template_path,
        'paiement_requis': paiement_requis,
        'montant_telechargement': params.montant_telechargement,
        'devise_telechargement': params.devise_telechargement,
    }
    return render(request, 'export_pdf/exporter_pdf.html', context)


@login_required
def telecharger_pdf(request, cv_id):
    """
    Téléchargement direct du PDF.
    Si le paiement est activé dans les paramètres admin, redirige
    vers le formulaire de paiement sauf si un paiement valide récent existe.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    params = ParametresSite.get_solo()

    # ── Vérifier si le paiement est requis ──────────────────────────────────
    if params.paiement_telechargement_actif:
        seuil = timezone.now() - timedelta(minutes=VALIDITE_PAIEMENT_MINUTES)
        paiement_valide = PaiementTelechargement.objects.filter(
            cv=cv,
            utilisateur=request.user,
            statut='valide',
            date_validation__gte=seuil,
        ).first()

        if not paiement_valide:
            # Aucun paiement valide récent → rediriger vers le formulaire
            request.session[f'cv_telechargement_cible_{cv_id}'] = cv_id
            return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    # ── Générer et envoyer le PDF ────────────────────────────────────────────
    succes, export_ou_buffer, msg = generer_pdf_cv(
        cv=cv,
        utilisateur=request.user,
        request=request,
        enregistrer_export=True
    )

    if succes and export_ou_buffer:
        nom_base = f"cv_{cv.prenom}_{cv.nom}".strip('_') or f"cv_{cv.id}"
        nom_fichier = f"{nom_base}.pdf".replace(" ", "_").lower()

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
def paiement_telechargement(request, cv_id):
    """
    Affiche le formulaire de paiement Mobile Money avant le téléchargement.
    Prend en charge la conversion automatique multi-devises à partir du GNF.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    params = ParametresSite.get_solo()

    # Si le paiement n'est plus requis, télécharger directement
    if not params.paiement_telechargement_actif:
        return redirect('export_pdf:telecharger_pdf', cv_id=cv_id)

    # Récupérer la grille des conversions multi-devises
    from services.currency_service import obtenir_tableau_conversions, CATALOGUE_DEVISES
    tableau_conversions = obtenir_tableau_conversions(params.montant_telechargement)

    # Générer une référence unique pour cette session de paiement
    ref = secrets.token_hex(16)

    context = {
        'cv': cv,
        'montant_gnf': params.montant_telechargement,
        'devise_base': 'GNF',
        'tableau_conversions': tableau_conversions,
        'reference': ref,
        'page_titre': f'Paiement — Téléchargement de {cv.titre or "votre CV"}',
    }
    return render(request, 'export_pdf/paiement_telechargement.html', context)


@login_required
@require_POST
def initier_paiement(request, cv_id):
    """
    Reçoit la soumission du formulaire de paiement.
    Crée un enregistrement PaiementTelechargement en attente avec la devise choisie,
    puis renvoie la page de confirmation du code OTP.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    params = ParametresSite.get_solo()

    operateur = request.POST.get('operateur', '')
    numero = request.POST.get('numero_paiement', '').strip()
    devise_choisie = request.POST.get('devise_choisie', 'GNF').strip().upper()
    reference = request.POST.get('reference', secrets.token_hex(16))

    # Calculer le montant exact dans la devise choisie
    from services.currency_service import convertir_gnf_en
    montant_paye = convertir_gnf_en(params.montant_telechargement, devise_choisie)

    # Validation basique
    if operateur not in ['orange_money', 'arreeba', 'paycard']:
        messages.error(request, "Veuillez sélectionner un opérateur valide.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    if len(numero) < 8:
        messages.error(request, "Numéro de téléphone/compte invalide.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    # Initialiser le service Djomy
    from services.djomy_service import DjomyService
    djomy = DjomyService(
        client_id=params.djomy_client_id,
        client_secret=params.djomy_client_secret,
        is_sandbox=params.djomy_mode_sandbox
    )

    callback_url = request.build_absolute_uri(f'/export/{cv.id}/telecharger/')
    webhook_url = request.build_absolute_uri('/export/djomy/webhook/')

    # Initier la transaction via Djomy
    djomy_resp = djomy.initier_paiement(
        montant_gnf=params.montant_telechargement,
        telephone=numero,
        reference=reference,
        operateur=operateur,
        return_url=callback_url,
        webhook_url=webhook_url
    )

    # Créer ou réutiliser un paiement en attente
    paiement, _ = PaiementTelechargement.objects.get_or_create(
        cv=cv,
        utilisateur=request.user,
        statut='en_attente',
        defaults={
            'operateur': operateur,
            'numero_paiement': numero,
            'montant': montant_paye,
            'devise': devise_choisie,
            'reference_transaction': reference,
            'djomy_transaction_id': djomy_resp.get('transaction_id', ''),
        }
    )
    paiement.operateur = operateur
    paiement.numero_paiement = numero
    paiement.montant = montant_paye
    paiement.devise = devise_choisie
    paiement.djomy_transaction_id = djomy_resp.get('transaction_id', '')
    paiement.save()

    # Si Djomy propose une redirection directe vers sa passerelle hébergée
    if djomy_resp.get('redirect_url'):
        return redirect(djomy_resp['redirect_url'])

    context = {
        'cv': cv,
        'paiement': paiement,
        'montant': paiement.montant,
        'devise': paiement.devise,
        'montant_gnf': params.montant_telechargement,
        'page_titre': 'Confirmation du code de paiement',
    }
    return render(request, 'export_pdf/confirmer_paiement.html', context)


@login_required
@require_POST
def confirmer_paiement(request, cv_id):
    """
    Valide le code OTP saisi par l'utilisateur auprès de Djomy.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    params = ParametresSite.get_solo()
    paiement_id = request.POST.get('paiement_id')
    code = request.POST.get('code_confirmation', '').strip()

    try:
        paiement = PaiementTelechargement.objects.get(
            id=paiement_id,
            cv=cv,
            utilisateur=request.user,
            statut='en_attente'
        )
    except PaiementTelechargement.DoesNotExist:
        messages.error(request, "Session de paiement expirée. Veuillez recommencer.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    from services.djomy_service import DjomyService
    djomy = DjomyService(
        client_id=params.djomy_client_id,
        client_secret=params.djomy_client_secret,
        is_sandbox=params.djomy_mode_sandbox
    )

    # Validation du code OTP via Djomy
    verif = djomy.confirmer_otp(
        transaction_id=paiement.djomy_transaction_id or paiement.reference_transaction,
        otp_code=code
    )

    if verif.get("succes"):
        paiement.code_confirmation = code
        paiement.statut = 'valide'
        paiement.date_validation = timezone.now()
        paiement.save()
        messages.success(request, "✅ Paiement Djomy validé avec succès ! Votre téléchargement démarre.")
        return redirect('export_pdf:telecharger_pdf', cv_id=cv_id)

    # Échec de validation
    msg_erreur = verif.get("message") or "Code incorrect. Veuillez vérifier votre SMS et réessayer."
    messages.error(request, msg_erreur)
    context = {
        'cv': cv,
        'paiement': paiement,
        'montant': paiement.montant,
        'devise': paiement.devise,
        'montant_gnf': params.montant_telechargement,
        'page_titre': 'Confirmation du code de paiement',
        'erreur_code': True,
    }
    return render(request, 'export_pdf/confirmer_paiement.html', context)


from django.views.decorators.csrf import csrf_exempt
import json

@csrf_exempt
@require_POST
def djomy_webhook(request):
    """
    Webhook sécurisé recevant les notifications asynchrones de Djomy
    lorsqu'une transaction est complétée avec succès.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
        reference = data.get('reference') or data.get('metadata', {}).get('reference')
        statut = (data.get('status') or '').upper()

        if reference and statut in ('SUCCESS', 'PAID', 'COMPLETED'):
            paiement = PaiementTelechargement.objects.filter(reference_transaction=reference).first()
            if paiement and paiement.statut != 'valide':
                paiement.statut = 'valide'
                paiement.date_validation = timezone.now()
                paiement.save()
                return JsonResponse({'status': 'success', 'message': 'Paiement validé'})

        return JsonResponse({'status': 'ignored'}, status=200)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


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
