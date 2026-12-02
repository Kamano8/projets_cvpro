"""
Vues de l'application export_pdf.
Gère l'exportation PDF des CVs, avec système de paiement conditionnel
contrôlé via les paramètres admin (ParametresSite).
"""
import json
import re
import secrets
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode, urlsplit

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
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

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': social_links,
        'titre': f'Exporter {cv.titre}',
        'template_path': template_path,
        'paiement_requis': False,
    }
    return render(request, 'export_pdf/exporter_pdf.html', context)


@login_required
def telecharger_pdf(request, cv_id):
    """
    Téléchargement direct du PDF sans étape de paiement.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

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
            return redirect('cv:editeur', cv_id=cv.id)

        response = HttpResponse(contenu, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
        return response

    messages.error(request, f"Échec de la génération PDF côté serveur : {msg}")
    return redirect('cv:editeur', cv_id=cv.id)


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
    if params.passerelle_paiement == 'djomy':
        tableau_conversions = [devise for devise in tableau_conversions if devise['code'] == 'GNF']

    # Générer une référence unique pour cette session de paiement
    ref = secrets.token_hex(16)

    context = {
        'cv': cv,
        'montant_gnf': params.montant_telechargement,
        'devise_base': 'GNF',
        'tableau_conversions': tableau_conversions,
        'passerelle_paiement': params.passerelle_paiement,
        'reference': ref,
        'page_titre': f'Paiement — Téléchargement de {cv.titre or "votre CV"}',
    }
    return render(request, 'export_pdf/paiement_telechargement.html', context)


@login_required
@require_POST
def initier_paiement(request, cv_id):
    """
    Crée une transaction en GNF puis redirige vers le portail sécurisé Djomy.
    """
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    params = ParametresSite.get_solo()

    operateur = request.POST.get('operateur', '')
    numero = request.POST.get('numero_paiement', '').strip()
    reference = secrets.token_hex(16)

    if params.passerelle_paiement != 'djomy':
        messages.error(request, "La passerelle Djomy n'est pas activée dans les paramètres du site.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    if operateur not in ['orange_money', 'arreeba', 'paycard']:
        messages.error(request, "Veuillez sélectionner un opérateur valide.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    numero_chiffres = re.sub(r'[^0-9]', '', numero)
    if numero.startswith('+'):
        numero = f'00{numero_chiffres}'
    elif numero_chiffres.startswith('00'):
        numero = numero_chiffres
    elif numero_chiffres.startswith('224'):
        numero = f'00{numero_chiffres}'
    elif len(numero_chiffres) == 9:
        numero = f'00224{numero_chiffres}'
    else:
        numero = numero_chiffres

    if not numero.startswith('00') or not 10 <= len(numero) <= 17:
        messages.error(request, "Numéro de téléphone/compte invalide.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    # Initialiser le service Djomy
    from services.djomy_service import DjomyService
    djomy = DjomyService(
        client_id=params.djomy_client_id,
        client_secret=params.djomy_client_secret,
        is_sandbox=params.djomy_mode_sandbox
    )
    if not djomy.est_configure:
        messages.error(request, "Renseignez le Client ID et le Client Secret Djomy dans les paramètres du site.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    callback_path = reverse('export_pdf:retour_paiement', args=[cv.id])
    callback_url = request.build_absolute_uri(f'{callback_path}?{urlencode({"reference": reference})}')
    if urlsplit(callback_url).scheme != 'https':
        messages.error(request, "Djomy exige une URL de retour HTTPS publique. Lancez le site derrière HTTPS ou un tunnel HTTPS.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    paiement = PaiementTelechargement.objects.create(
        cv=cv,
        utilisateur=request.user,
        operateur=operateur,
        numero_paiement=numero,
        montant=params.montant_telechargement,
        devise='GNF',
        reference_transaction=reference,
    )

    djomy_resp = djomy.initier_paiement(
        montant_gnf=params.montant_telechargement,
        telephone=numero,
        reference=reference,
        operateur=operateur,
        return_url=callback_url,
    )
    paiement.djomy_transaction_id = djomy_resp.get('transaction_id', '')
    if not djomy_resp.get('succes') or not djomy_resp.get('redirect_url'):
        paiement.statut = 'echec'
        paiement.save(update_fields=['djomy_transaction_id', 'statut'])
        messages.error(request, djomy_resp.get('message') or "Djomy n'a pas pu initier le paiement.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    redirect_url = djomy_resp['redirect_url']
    if urlsplit(redirect_url).scheme != 'https':
        paiement.statut = 'echec'
        paiement.save(update_fields=['djomy_transaction_id', 'statut'])
        messages.error(request, "Djomy a retourné une URL de paiement invalide.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    paiement.save(update_fields=['djomy_transaction_id'])
    return redirect(redirect_url)


@login_required
def retour_paiement(request, cv_id):
    """Vérifie auprès de Djomy le statut reçu dans le retour du portail."""
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)
    reference = request.GET.get('reference', '')
    paiement = get_object_or_404(
        PaiementTelechargement,
        cv=cv,
        utilisateur=request.user,
        reference_transaction=reference,
    )
    transaction_id = request.GET.get('transactionId', '')
    if not transaction_id or transaction_id != paiement.djomy_transaction_id:
        messages.error(request, "Retour Djomy invalide. Le statut du paiement n'a pas été modifié.")
        return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)

    params = ParametresSite.get_solo()
    from services.djomy_service import DjomyService
    djomy = DjomyService(
        client_id=params.djomy_client_id,
        client_secret=params.djomy_client_secret,
        is_sandbox=params.djomy_mode_sandbox,
    )
    verification = djomy.verifier_paiement(paiement.djomy_transaction_id)
    donnees = verification.get('data') or {}

    if verification.get('succes') and _transaction_correspond_au_paiement(donnees, paiement):
        _marquer_paiement_valide(paiement)
        messages.success(request, "Paiement confirmé par Djomy. Votre téléchargement démarre.")
        return redirect('export_pdf:telecharger_pdf', cv_id=cv_id)

    messages.warning(request, "Le paiement n'est pas encore confirmé par Djomy. Réessayez dans quelques instants.")
    return redirect('export_pdf:paiement_telechargement', cv_id=cv_id)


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

    statut = djomy.verifier_paiement(paiement.djomy_transaction_id)
    donnees = statut.get('data') or {}
    if verif.get("succes") and statut.get('succes') and _transaction_correspond_au_paiement(donnees, paiement):
        _marquer_paiement_valide(paiement)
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


@csrf_exempt
@require_POST
def djomy_webhook(request):
    """
    Webhook sécurisé recevant les notifications asynchrones de Djomy
    lorsqu'une transaction est complétée avec succès.
    """
    params = ParametresSite.get_solo()
    from services.djomy_service import DjomyService
    djomy = DjomyService(
        client_id=params.djomy_client_id,
        client_secret=params.djomy_client_secret,
        is_sandbox=params.djomy_mode_sandbox,
    )
    signature = request.headers.get('X-Webhook-Signature', '')
    if not djomy.verifier_signature_webhook(request.body, signature):
        return JsonResponse({'status': 'unauthorized'}, status=401)

    try:
        evenement = json.loads(request.body.decode('utf-8'))
        evenement_data = evenement.get('data') or {}
        paiement_data = evenement_data.get('payment') or evenement_data
        if evenement.get('eventType') != 'payment.success' or paiement_data.get('status') != 'SUCCESS':
            return JsonResponse({'status': 'ignored'}, status=200)

        reference = paiement_data.get('merchantPaymentReference')
        transaction_id = paiement_data.get('transactionId')
        if not reference or not transaction_id:
            return JsonResponse({'status': 'invalid_payload'}, status=400)

        paiement = PaiementTelechargement.objects.filter(reference_transaction=reference).first()
        if not paiement or paiement.djomy_transaction_id != transaction_id:
            return JsonResponse({'status': 'unknown_transaction'}, status=404)
        if not _transaction_correspond_au_paiement(paiement_data, paiement):
            return JsonResponse({'status': 'payment_mismatch'}, status=400)

        _marquer_paiement_valide(paiement)
        return JsonResponse({'status': 'success'})
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError, TypeError):
        return JsonResponse({'status': 'invalid_payload'}, status=400)


def _transaction_correspond_au_paiement(donnees, paiement):
    reference = donnees.get('merchantPaymentReference')
    if reference != paiement.reference_transaction:
        return False

    transaction_id = donnees.get('transactionId') or donnees.get('id')
    if transaction_id != paiement.djomy_transaction_id:
        return False

    currency = donnees.get('currency')
    if not currency or currency.upper() != paiement.devise.upper():
        return False

    amount = donnees.get('paidAmount') or donnees.get('amount')
    if amount is None:
        return False
    try:
        if Decimal(str(amount)) != paiement.montant:
            return False
    except (InvalidOperation, TypeError, ValueError):
        return False
    return True


def _marquer_paiement_valide(paiement):
    if paiement.statut != 'valide':
        paiement.statut = 'valide'
        paiement.date_validation = timezone.now()
        paiement.save(update_fields=['statut', 'date_validation'])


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
