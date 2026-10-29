"""
Gestion des Paramètres de la Plateforme ValoraPro (/gestion/parametres/).
Réservé aux Super Administrateurs avec traçabilité intégrale dans le journal d'audit.
"""

from django.contrib import messages
from django.forms.models import model_to_dict
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods

from .models import ParametresSite
from .permissions import super_admin_requis
from .audit import enregistrer_audit


@super_admin_requis
@require_http_methods(["GET", "POST"])
def parametres_site_vue(request):
    """Édition des paramètres du site, des canaux de support et des règles de sécurité."""
    params = ParametresSite.get_solo()

    if request.method == 'POST':
        # Capturer l'état antérieur pour l'audit
        donnees_avant = model_to_dict(params)

        # Récupération et nettoyage des valeurs
        nom_site = request.POST.get('nom_site', '').strip()
        slogan = request.POST.get('slogan', '').strip()
        email_support = request.POST.get('email_support', '').strip()
        numero_whatsapp = request.POST.get('numero_whatsapp', '').strip().replace(' ', '').replace('-', '')
        telephone = request.POST.get('telephone', '').strip()
        horaires_support = request.POST.get('horaires_support', '').strip()
        message_whatsapp_predefini = request.POST.get('message_whatsapp_predefini', '').strip()
        adresse_physique = request.POST.get('adresse_physique', '').strip()

        # Liens sociaux
        lien_linkedin = request.POST.get('lien_linkedin', '').strip()
        lien_facebook = request.POST.get('lien_facebook', '').strip()
        lien_twitter = request.POST.get('lien_twitter', '').strip()
        lien_instagram = request.POST.get('lien_instagram', '').strip()
        lien_github = request.POST.get('lien_github', '').strip()

        # Toggles canaux
        canal_whatsapp_actif = request.POST.get('canal_whatsapp_actif') == 'on'
        canal_email_actif = request.POST.get('canal_email_actif') == 'on'
        canal_ticket_actif = request.POST.get('canal_ticket_actif') == 'on'
        canal_telephone_actif = request.POST.get('canal_telephone_actif') == 'on'

        # Politiques de sécurité
        double_auth_obligatoire_admin = request.POST.get('double_auth_obligatoire_admin') == 'on'
        try:
            session_admin_expiration_minutes = max(5, int(request.POST.get('session_admin_expiration_minutes', 30)))
        except ValueError:
            session_admin_expiration_minutes = 30

        try:
            tentatives_connexion_max = max(3, int(request.POST.get('tentatives_connexion_max', 5)))
        except ValueError:
            tentatives_connexion_max = 5

        try:
            duree_blocage_minutes = max(5, int(request.POST.get('duree_blocage_minutes', 15)))
        except ValueError:
            duree_blocage_minutes = 15

        # État plateforme
        mode_maintenance = request.POST.get('mode_maintenance') == 'on'
        message_maintenance = request.POST.get('message_maintenance', '').strip()
        inscriptions_ouvertes = request.POST.get('inscriptions_ouvertes') == 'on'

        # Validation du numéro WhatsApp
        if numero_whatsapp and not (numero_whatsapp.startswith('+') and len(numero_whatsapp) >= 8 and numero_whatsapp[1:].isdigit()):
            messages.error(
                request,
                "Format WhatsApp invalide. Le numéro doit débuter par '+' suivi de l'indicatif international et de chiffres (ex: +33612345678 ou +224620000000)."
            )
            return render(request, 'gestion/parametres.html', {'params': params})

        # Mise à jour
        params.nom_site = nom_site or "ValoraPro"
        params.slogan = slogan
        params.email_support = email_support or "support@valorapro.com"
        params.numero_whatsapp = numero_whatsapp
        params.telephone = telephone
        params.horaires_support = horaires_support
        params.message_whatsapp_predefini = message_whatsapp_predefini
        params.adresse_physique = adresse_physique

        params.canal_whatsapp_actif = canal_whatsapp_actif
        params.canal_email_actif = canal_email_actif
        params.canal_ticket_actif = canal_ticket_actif
        params.canal_telephone_actif = canal_telephone_actif

        params.lien_linkedin = lien_linkedin
        params.lien_facebook = lien_facebook
        params.lien_twitter = lien_twitter
        params.lien_instagram = lien_instagram
        params.lien_github = lien_github

        params.double_auth_obligatoire_admin = double_auth_obligatoire_admin
        params.session_admin_expiration_minutes = session_admin_expiration_minutes
        params.tentatives_connexion_max = tentatives_connexion_max
        params.duree_blocage_minutes = duree_blocage_minutes

        params.mode_maintenance = mode_maintenance
        params.message_maintenance = message_maintenance
        params.inscriptions_ouvertes = inscriptions_ouvertes

        params.save()  # Purge automatiquement le cache global

        donnees_apres = model_to_dict(params)

        enregistrer_audit(
            request,
            action='maj_parametres',
            module='parametres',
            description="Mise à jour des paramètres du site et des canaux de contact",
            statut='succes',
            donnees_avant=donnees_avant,
            donnees_apres=donnees_apres
        )

        messages.success(request, "Les paramètres ont été mis à jour et le cache a été instantanément synchronisé.")
        return redirect('gestion:parametres')

    return render(request, 'gestion/parametres.html', {
        'page_titre': 'Paramètres de la Plateforme',
        'params': params,
    })
