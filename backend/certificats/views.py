import os
import io
import zipfile
from datetime import datetime

from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.template.loader import render_to_string
from django.core.files.base import ContentFile
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Count, Q

from .models import Formation, DiplomeTemplate, Diplome
from .champs import MENTIONS_SUGGEREES, colonnes_excel_actives, contexte_rendu, diplome_apercu

# Imports des services
from services.pdf_service import generer_pdf_certificat, fusionner_pdfs
from services.excel_service import (
    traiter_excel_et_creer_diplomes,
    exporter_diplomes_excel,
    generer_modele_excel_vierge,
)
from services.email_service import envoyer_tous_les_emails, envoyer_email_diplome
from services.certificat_service import (
    supprimer_diplome_avec_fichiers,
    supprimer_formation_avec_fichiers,
    supprimer_fichier_champ,
)



# ============================================================
#  VUES — Formations
# ============================================================

@login_required
def liste_formations(request):
    formations = Formation.objects.filter(formateur=request.user).order_by('-date_creation')
    context = {
        'formations': formations,
        'titre': 'Mes Formations / Certificats'
    }
    return render(request, 'certificats/liste_formations.html', context)


@login_required
def creer_formation(request):
    if request.method == 'POST':
        nom = request.POST.get('nom', '').strip()

        if nom:
            organisme = request.POST.get('organisme', '').strip() or request.user.get_full_name() or request.user.username or 'ValoraPro'
            duree = request.POST.get('duree', '').strip()
            date_debut = request.POST.get('date_debut') or None
            date_fin = request.POST.get('date_fin') or None
            date_session = request.POST.get('date_session') or date_fin or None
            date_delivrance = request.POST.get('date_delivrance') or date_fin or date_session or None
            programme = request.POST.get('programme', '').strip()
            mention_defaut = request.POST.get('mention_defaut', '').strip()
            prefixe_numero = request.POST.get('prefixe_numero', 'VP').strip().upper() or 'VP'

            formation = Formation.objects.create(
                formateur=request.user,
                nom=nom,
                organisme=organisme,
                duree=duree,
                date_debut=date_debut,
                date_fin=date_fin,
                date_session=date_session,
                date_delivrance=date_delivrance,
                programme=programme,
                mention_defaut=mention_defaut,
                prefixe_numero=prefixe_numero,
            )

            # Configuration du DiplomeTemplate associé
            modele_html = request.POST.get('nom_modele_html', 'moderne')
            if modele_html not in ['moderne', 'classique', 'prestige', 'elegant']:
                modele_html = 'moderne'

            template = DiplomeTemplate.objects.create(
                formation=formation,
                nom_modele_html=modele_html,
                afficher_note=('afficher_note' in request.POST or request.POST.get('afficher_note') in ('1', 'on', 'true')),
                afficher_mention=('afficher_mention' in request.POST or request.POST.get('afficher_mention') in ('1', 'on', 'true')),
                afficher_date_naissance=('afficher_date_naissance' in request.POST or request.POST.get('afficher_date_naissance') in ('1', 'on', 'true')),
                afficher_programme=('afficher_programme' in request.POST or request.POST.get('afficher_programme') in ('1', 'on', 'true')),
            )

            # Fichiers uploadés (signature, logo, cachet)
            if request.FILES.get('signature_formateur'):
                template.signature_formateur = request.FILES.get('signature_formateur')
            if request.FILES.get('logo_organisation'):
                template.logo_organisation = request.FILES.get('logo_organisation')
            if request.FILES.get('cachet_organisme'):
                template.cachet_organisme = request.FILES.get('cachet_organisme')
            template.save()

            messages.success(request, f"Formation « {nom} » créée avec succès !")
            return redirect('certificats:details_formation', formation_id=formation.id)
        else:
            messages.error(request, "Le nom de la formation est obligatoire.")

    context = {
        'titre': 'Nouvelle Formation',
        'organisme_defaut': request.user.get_full_name() or request.user.username or 'ValoraPro'
    }
    return render(request, 'certificats/creer_formation.html', context)


@login_required
def editeur_certificat(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.GET.get('update_preview'):
        template_path = f"certificats/modeles/{template.nom_modele_html}.html"
        html = render_to_string(
            template_path,
            contexte_rendu(diplome_apercu(), formation, template, request=request, is_preview=True),
            request=request,
        )
        return HttpResponse(html)

    if not formation.organisme:
        formateur = request.user
        formation.organisme = (formateur.get_full_name() or formateur.username or '').strip()
        if formation.organisme:
            formation.save(update_fields=['organisme'])

    context = {
        'formation': formation,
        'template': template,
        'titre': f"Éditeur - {formation.nom}",
        'colonnes_excel': colonnes_excel_actives(template),
        'mentions_suggerees': MENTIONS_SUGGEREES,
    }
    return render(request, 'certificats/editeur.html', context)


@login_required
def galerie_templates(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    modeles = [
        {'id': 'classique', 'nom': 'Classique', 'description': 'Un design traditionnel, épuré et professionnel.'},
        {'id': 'elegant', 'nom': 'Élégant', 'description': 'Idéal pour des remises de prix ou diplômes de distinction.'},
        {'id': 'moderne', 'nom': 'Moderne', 'description': 'Look contemporain avec une barre latérale colorée.'},
        {'id': 'prestige', 'nom': 'Prestige', 'description': 'Double encadrement d\'or, sceau et typographie royale haute distinction.'},
    ]

    context = {
        'formation': formation,
        'modeles': modeles,
        'titre': f"Choix du modèle - {formation.nom}"
    }
    return render(request, 'certificats/galerie_templates.html', context)


@login_required
@require_POST
def choisir_modele(request, formation_id, modele_nom):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    modeles_valides = ['classique', 'elegant', 'moderne', 'prestige']
    if modele_nom == 'personnalise':
        template.mode = 'personnalise'
    elif modele_nom in modeles_valides:
        template.mode = 'predefini'
        template.nom_modele_html = modele_nom
    else:
        messages.error(request, "Modèle de certificat invalide.")
        return redirect('certificats:galerie_templates', formation_id=formation.id)

    template.save()
    return redirect('certificats:editeur_certificat', formation_id=formation.id)


# BUG 11 FIX : ajout @login_required et filtrage par formateur=request.user
@login_required
def preview_certificat_template(request, formation_id, modele_nom):
    """Prévisualisation d'un modèle de certificat. Requiert d'être connecté et propriétaire."""
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    modeles_valides = ['classique', 'elegant', 'moderne', 'prestige']
    if modele_nom not in modeles_valides:
        from django.http import HttpResponseNotFound
        return HttpResponseNotFound(f'Modèle "{modele_nom}" inconnu.')

    template_path = f"certificats/modeles/{modele_nom}.html"
    return render(
        request,
        template_path,
        contexte_rendu(diplome_apercu(), formation, template, request=request, is_preview=True),
    )


# ============================================================
#  API — Mise à jour du template certificat
# ============================================================

@login_required
@require_POST
def api_mettre_a_jour_certificat(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    champs_booleens = [
        'afficher_duree', 'afficher_dates_session', 'afficher_cachet',
        'afficher_logo', 'afficher_numero_certificat',
        'afficher_note', 'afficher_mention', 'afficher_date_naissance',
        'afficher_programme', 'afficher_qrcode',
    ]
    champs_autorises = [
        'nom_modele_html', 'titre_principal', 'texte_intro',
        'texte_felicitations', 'mention_formateur', 'mention_bas_de_page',
        'couleur_principale', 'couleur_secondaire', 'couleur_entete', 'couleur_fond',
        'police', 'taille_police', 'espacement_ligne', 'marges',
        'sujet_email', 'corps_email', 'filigrane_texte',
        *champs_booleens,
    ]

    for champ in champs_autorises:
        if champ in request.POST:
            valeur = request.POST[champ]
            if champ in ['taille_police', 'marges']:
                try:
                    valeur = int(valeur)
                except (ValueError, TypeError):
                    continue
            elif champ == 'espacement_ligne':
                try:
                    from decimal import Decimal, InvalidOperation
                    valeur = Decimal(str(valeur)).quantize(Decimal('0.01'))
                except (ValueError, TypeError, InvalidOperation):
                    continue
            elif champ in champs_booleens:
                valeur = valeur in ('true', '1', 'on')

            setattr(template, champ, valeur)

    champs_formation_texte = ['nom', 'organisme', 'duree', 'programme', 'mention_defaut', 'prefixe_numero']
    champs_formation_date = ['date_delivrance', 'date_debut', 'date_fin', 'date_session']
    for champ in champs_formation_texte:
        post_name = f'formation_{champ}' if champ == 'nom' else champ
        if post_name in request.POST:
            valeur = request.POST[post_name].strip()
            if champ == 'nom' and not valeur:
                continue
            setattr(formation, champ, valeur)
    for champ in champs_formation_date:
        if champ in request.POST:
            valeur = request.POST[champ].strip() or None
            setattr(formation, champ, valeur)
    formation.save()

    # Gestion des images
    if 'logo_organisation' in request.FILES:
        template.logo_organisation = request.FILES['logo_organisation']
    if 'signature_formateur' in request.FILES:
        template.signature_formateur = request.FILES['signature_formateur']
    if 'cachet_organisme' in request.FILES:
        template.cachet_organisme = request.FILES['cachet_organisme']
    if 'filigrane_image' in request.FILES:
        template.filigrane_image = request.FILES['filigrane_image']
    if 'fichier_fond' in request.FILES:
        template.fichier_fond = request.FILES['fichier_fond']

    # Gestion de la signature dessinée en base64
    if 'signature_base64' in request.POST and request.POST['signature_base64']:
        import base64
        import uuid
        try:
            format_part, imgstr = request.POST['signature_base64'].split(';base64,')
            ext = format_part.split('/')[-1]
            data = base64.b64decode(imgstr)
            filename = f"signature_dessinee_{uuid.uuid4().hex[:8]}.{ext}"
            template.signature_formateur.save(filename, ContentFile(data), save=False)
        except (ValueError, Exception) as e:
            return JsonResponse({'success': False, 'error': f'Signature base64 invalide : {e}'}, status=400)

    template.save()
    return JsonResponse({'success': True})


# ============================================================
#  API — Génération en masse via Excel
#  BUG 1 FIX : délégation à traiter_excel_et_creer_diplomes()
# ============================================================

@login_required
@require_POST
def api_generer_masse(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)

    if 'fichier_excel' not in request.FILES:
        return JsonResponse({'success': False, 'error': 'Aucun fichier Excel fourni.'})

    excel_file = request.FILES['fichier_excel']
    if not excel_file.name.endswith('.xlsx'):
        return JsonResponse({'success': False, 'error': 'Veuillez uploader un fichier .xlsx valide.'})

    try:
        count, erreurs = traiter_excel_et_creer_diplomes(excel_file, formation, request)
        if count == 0 and erreurs:
            return JsonResponse({
                'success': False,
                'error': "Import bloqué :\n" + "\n".join(erreurs),
                'warnings': erreurs,
            })
        reponse = {'success': True, 'count': count}
        if erreurs:
            reponse['warnings'] = erreurs
        return JsonResponse(reponse)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# ============================================================
#  VUE — Détails de formation + upload Excel depuis formulaire HTML
#  BUG 1 FIX : délégation à traiter_excel_et_creer_diplomes()
# ============================================================

@login_required
def details_formation(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    if request.method == 'POST' and request.FILES.get('fichier_excel'):
        excel_file = request.FILES['fichier_excel']
        if excel_file.name.endswith('.xlsx'):
            try:
                count, erreurs = traiter_excel_et_creer_diplomes(excel_file, formation, request)
                if count == 0 and erreurs:
                    messages.error(request, "Import bloqué. Aucun certificat n'a été créé.")
                    for err in erreurs:
                        messages.error(request, err)
                else:
                    if count > 0:
                        messages.success(request, f"{count} certificat(s) générés avec succès !")
                    if erreurs:
                        for err in erreurs:
                            messages.warning(request, err)
            except Exception as e:
                messages.error(request, f"Erreur lors de la lecture du fichier Excel : {str(e)}")
        else:
            messages.error(request, "Veuillez uploader un fichier .xlsx valide.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    diplomes = formation.diplomes.all()
    context = {
        'formation': formation,
        'template': template,
        'diplomes': diplomes,
        'titre': f'Gestion - {formation.nom}'
    }
    return render(request, 'certificats/details_formation.html', context)


# ============================================================
# ============================================================
#  TÉLÉCHARGEMENT — ZIP des PDFs
# ============================================================

@login_required
def telecharger_zip(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.all()

    if not diplomes.exists():
        messages.warning(request, "Aucun certificat n'est disponible pour le téléchargement.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    # Auto-génération des PDFs manquants
    for diplome in diplomes:
        if not diplome.fichier_pdf or not os.path.exists(diplome.fichier_pdf.path):
            generer_pdf_certificat(diplome, formation, request)

    diplomes_valides = formation.diplomes.exclude(fichier_pdf='')
    if not diplomes_valides.exists():
        messages.warning(request, "Impossible de générer les certificats pour le téléchargement.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    response = HttpResponse(content_type='application/zip')
    zip_filename = f"certificats_{formation.nom.replace(' ', '_').lower()}.zip"
    response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'

    with zipfile.ZipFile(response, 'w') as zipf:
        for diplome in diplomes_valides:
            if diplome.fichier_pdf and os.path.exists(diplome.fichier_pdf.path):
                filename = os.path.basename(diplome.fichier_pdf.name)
                zipf.write(diplome.fichier_pdf.path, filename)

    return response


# ============================================================
#  TÉLÉCHARGEMENT — PDF fusionné
# ============================================================

@login_required
def telecharger_pdf_fusionne(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.all()

    if not diplomes.exists():
        messages.warning(request, "Aucun certificat n'est disponible pour le téléchargement.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    output_buffer = fusionner_pdfs(diplomes, formation=formation, request=request)
    if not output_buffer:
        messages.warning(request, "Les fichiers PDF sont introuvables sur le disque.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    response = HttpResponse(output_buffer.getvalue(), content_type='application/pdf')
    pdf_filename = f"tous_certificats_{formation.nom.replace(' ', '_').lower()}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{pdf_filename}"'
    return response


# ============================================================
#  TÉLÉCHARGEMENT — Modèle Excel Vierge
# ============================================================

@login_required
def telecharger_modele_excel(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    wb = generer_modele_excel_vierge(formation.template_diplome)
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="modele_participants.xlsx"'
    wb.save(response)
    return response


# ============================================================
#  RÉGÉNÉRATION — Tous les PDFs d'une formation
#  BUG 20 FIX : suppression du import os dupliqué dans la boucle
# ============================================================

@login_required
@require_POST
def regenerer_pdfs(request, formation_id):
    """Régénère tous les PDFs d'une formation avec le template actuel."""
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.all()
    count = 0
    for diplome in diplomes:
        # Supprimer l'ancien fichier si existant
        if diplome.fichier_pdf:
            try:
                if os.path.exists(diplome.fichier_pdf.path):
                    os.remove(diplome.fichier_pdf.path)
            except Exception:
                pass
            diplome.fichier_pdf.delete(save=False)

        if generer_pdf_certificat(diplome, formation, request):
            count += 1

    messages.success(request, f"{count} certificats régénérés avec le nouveau design !")
    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  ENVOI EMAIL — Certificats par email
#  BUG 9 FIX : utilisation de format_map() sécurisé pour éviter KeyError
# ============================================================

@login_required
@require_POST
def envoyer_certificats_email(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    count, erreurs = envoyer_tous_les_emails(formation)

    if count > 0:
        messages.success(request, f"{count} certificat(s) envoyé(s) par email avec succès !")
    if erreurs > 0:
        messages.error(request, f"Échec de l'envoi pour {erreurs} étudiant(s). Consultez la colonne Statut.")
    if count == 0 and erreurs == 0:
        messages.warning(request, "Aucun nouvel email à envoyer (déjà envoyés ou PDFs manquants).")

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  VÉRIFICATION — Certificat par numéro de série (public)
# ============================================================

def verifier_certificat(request, numero_serie):
    diplome = get_object_or_404(Diplome, numero_serie=numero_serie)
    return render(request, 'certificats/verification.html', {'diplome': diplome})


def verifier_certificat_uuid(request, uuid_certificat):
    diplome = get_object_or_404(Diplome, uuid_certificat=uuid_certificat)
    return render(request, 'certificats/verification.html', {'diplome': diplome})


# ============================================================
#  SUPPRESSION
# ============================================================

@login_required
@require_POST
def supprimer_formation(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    nom = formation.nom

    supprimer_formation_avec_fichiers(formation)
    messages.success(request, f"Formation \"{nom}\" supprimée avec succès.")
    return redirect('certificats:liste_formations')


@login_required
@require_POST
def supprimer_diplome(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    nom_complet = f"{diplome.etudiant_prenom} {diplome.etudiant_nom}"

    supprimer_diplome_avec_fichiers(diplome)
    messages.success(request, f"Certificat de {nom_complet} supprimé.")
    return redirect('certificats:details_formation', formation_id=formation.id)


@login_required
def regenerer_un_pdf(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    supprimer_fichier_champ(diplome.fichier_pdf)

    if generer_pdf_certificat(diplome, formation, request):
        messages.success(
            request,
            f"Certificat de {diplome.etudiant_prenom} {diplome.etudiant_nom} régénéré avec succès !"
        )
    else:
        messages.error(request, "Erreur lors de la génération du PDF. Vérifiez le template.")

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  EXPORT EXCEL des diplômés
# ============================================================

@login_required
def exporter_excel_diplomes(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.all()

    wb = exporter_diplomes_excel(diplomes)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    nom_fichier = f"diplomes_{formation.nom.replace(' ', '_')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{nom_fichier}"'
    wb.save(response)
    return response


# ============================================================
#  AJOUT MANUEL d'un participant
# ============================================================

@login_required
@require_POST
def ajouter_diplome(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    prenom = request.POST.get('prenom', '').strip()
    nom = request.POST.get('nom', '').strip()
    email = request.POST.get('email', '').strip().lower()

    if not (prenom and nom and email):
        messages.error(request, "Veuillez renseigner le prénom, le nom et l'adresse email.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    try:
        from django.core.validators import validate_email
        validate_email(email)
    except Exception:
        messages.error(request, f"L'adresse email '{email}' est invalide.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    # Vérification anti-doublon d'email au sein de la même formation
    if Diplome.objects.filter(formation=formation, etudiant_email=email).exists():
        messages.warning(
            request,
            f"Un participant avec l'adresse email '{email}' est déjà inscrit dans cette formation. Les doublons ne sont pas autorisés."
        )
        return redirect('certificats:details_formation', formation_id=formation.id)

    donnees = {}
    if request.POST.get('note'):
        donnees['Note'] = request.POST.get('note').strip()
    if request.POST.get('mention'):
        donnees['Mention'] = request.POST.get('mention').strip()
    if request.POST.get('date_naissance'):
        donnees['Date de naissance'] = request.POST.get('date_naissance').strip()

    diplome = Diplome.objects.create(
        formation=formation,
        etudiant_email=email,
        etudiant_prenom=prenom,
        etudiant_nom=nom,
        donnees=donnees
    )

    if generer_pdf_certificat(diplome, formation, request):
        messages.success(request, f"Participant {prenom} {nom} ajouté et certificat généré avec succès !")
    else:
        messages.warning(request, f"Participant {prenom} {nom} enregistré, mais le PDF n'a pas pu être généré.")

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  MODIFICATION de la formation (Tous les champs)
# ============================================================

@login_required
@require_POST
def modifier_formation(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    nom = request.POST.get('nom', '').strip()

    if nom:
        formation.nom = nom
        if 'organisme' in request.POST:
            formation.organisme = request.POST.get('organisme', '').strip()
        if 'duree' in request.POST:
            formation.duree = request.POST.get('duree', '').strip()
        formation.date_debut = request.POST.get('date_debut') or None
        formation.date_fin = request.POST.get('date_fin') or None
        formation.date_session = request.POST.get('date_session') or None
        formation.date_delivrance = request.POST.get('date_delivrance') or None
        if 'programme' in request.POST:
            formation.programme = request.POST.get('programme', '').strip()
        if 'mention_defaut' in request.POST:
            formation.mention_defaut = request.POST.get('mention_defaut', '').strip()
        if 'prefixe_numero' in request.POST:
            formation.prefixe_numero = request.POST.get('prefixe_numero', 'VP').strip().upper() or 'VP'

        formation.save()
        messages.success(request, f"Formation « {nom} » mise à jour avec succès.")
    else:
        messages.error(request, "Le nom de la formation ne peut pas être vide.")

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  ENVOI D'UN EMAIL INDIVIDUEL
# ============================================================

@login_required
@require_POST
def envoyer_un_email(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    # Auto-génération PDF si absent ou fichier manquant sur disque
    if not diplome.fichier_pdf or not diplome.fichier_pdf.name:
        generer_pdf_certificat(diplome, formation, request)
    elif not os.path.exists(diplome.fichier_pdf.path):
        generer_pdf_certificat(diplome, formation, request)

    is_ajax = (
        request.headers.get('x-requested-with') == 'XMLHttpRequest' or
        'application/json' in request.headers.get('accept', '') or
        request.POST.get('format') == 'json'
    )

    try:
        envoyer_email_diplome(diplome, formation)
        diplome.email_envoye = True
        diplome.email_erreur = ''
        diplome.save(update_fields=['email_envoye', 'email_erreur'])

        if is_ajax:
            return JsonResponse({
                'success': True,
                'message': f"Certificat envoyé avec succès à {diplome.etudiant_prenom} {diplome.etudiant_nom}.",
                'diplome_id': diplome.id,
                'etudiant_nom': f"{diplome.etudiant_prenom} {diplome.etudiant_nom}",
                'etudiant_email': diplome.etudiant_email,
            })

        messages.success(
            request,
            f"✅ Certificat envoyé avec succès à {diplome.etudiant_prenom} {diplome.etudiant_nom} ({diplome.etudiant_email})."
        )
    except ValueError as e:
        # Erreur de configuration (PDF manquant, email non configuré, etc.)
        diplome.email_erreur = str(e)[:499]
        diplome.save(update_fields=['email_erreur'])
        if is_ajax:
            return JsonResponse({
                'success': False,
                'error': str(e),
                'diplome_id': diplome.id,
                'etudiant_nom': f"{diplome.etudiant_prenom} {diplome.etudiant_nom}",
                'etudiant_email': diplome.etudiant_email,
            }, status=400)
        messages.error(request, f"⚠️ Impossible d'envoyer l'email : {str(e)}")
    except Exception as e:
        diplome.email_erreur = str(e)[:499]
        diplome.save(update_fields=['email_erreur'])
        if is_ajax:
            return JsonResponse({
                'success': False,
                'error': str(e),
                'diplome_id': diplome.id,
                'etudiant_nom': f"{diplome.etudiant_prenom} {diplome.etudiant_nom}",
                'etudiant_email': diplome.etudiant_email,
            }, status=400)
        messages.error(request, f"❌ Échec de l'envoi à {diplome.etudiant_email} : {str(e)}")

    return redirect('certificats:details_formation', formation_id=formation.id)



# ============================================================
#  SUPPRESSION DE TOUS LES DIPLÔMES D'UNE FORMATION
# ============================================================

@login_required
@require_POST
def supprimer_tous_diplomes(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.all()
    count = diplomes.count()
    if count == 0:
        messages.info(request, "Aucun participant à supprimer.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    for diplome in diplomes:
        supprimer_diplome_avec_fichiers(diplome)

    messages.success(request, f"Tous les participants ({count}) et leurs certificats ont été supprimés.")
    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  MODIFICATION d'un diplôme existant
# ============================================================

@login_required
@require_POST
def modifier_diplome(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    prenom_av = diplome.etudiant_prenom
    nom_av = diplome.etudiant_nom

    nouvel_email = request.POST.get('email', diplome.etudiant_email).strip().lower()

    # Vérification anti-doublon si l'email change
    if nouvel_email != diplome.etudiant_email:
        if Diplome.objects.filter(formation=formation, etudiant_email=nouvel_email).exclude(pk=diplome.pk).exists():
            messages.error(
                request,
                f"L'adresse email '{nouvel_email}' est déjà attribuée à un autre participant dans cette formation."
            )
            return redirect('certificats:details_formation', formation_id=formation.id)

    diplome.etudiant_prenom = request.POST.get('prenom', diplome.etudiant_prenom).strip()
    diplome.etudiant_nom = request.POST.get('nom', diplome.etudiant_nom).strip()
    diplome.etudiant_email = nouvel_email

    donnees = dict(diplome.donnees or {})
    if 'note' in request.POST:
        donnees['Note'] = request.POST.get('note', '').strip()
    if 'mention' in request.POST:
        donnees['Mention'] = request.POST.get('mention', '').strip()
    if 'date_naissance' in request.POST:
        donnees['Date de naissance'] = request.POST.get('date_naissance', '').strip()
    diplome.donnees = donnees

    diplome.save()

    do_regen = request.POST.get('regenerer') in ('on', '1', 'true') or (diplome.etudiant_prenom != prenom_av or diplome.etudiant_nom != nom_av)
    if do_regen:
        supprimer_fichier_champ(diplome.fichier_pdf)
        generer_pdf_certificat(diplome, formation, request)
        messages.success(
            request,
            f"Informations de {diplome.etudiant_prenom} {diplome.etudiant_nom} mises à jour et certificat régénéré !"
        )
    else:
        messages.success(
            request,
            f"Informations de {diplome.etudiant_prenom} {diplome.etudiant_nom} mises à jour."
        )

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  ACTIONS GROUPÉES (Sélection partielle ou totale de participants)
# ============================================================

@login_required
@require_POST
def action_groupee_diplomes(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    action = request.POST.get('action')
    diplome_ids = request.POST.getlist('diplome_ids')

    if not diplome_ids:
        messages.warning(request, "Veuillez cocher au moins un participant pour exécuter cette action.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    qs = formation.diplomes.filter(id__in=diplome_ids)
    nb_selectionnes = qs.count()

    if nb_selectionnes == 0:
        messages.warning(request, "Aucun participant correspondant trouvé.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    if action == 'envoyer_emails':
        count_ok = 0
        erreurs = 0
        for d in qs:
            try:
                envoyer_email_diplome(d, formation)
                d.email_envoye = True
                d.email_erreur = ''
                d.save(update_fields=['email_envoye', 'email_erreur'])
                count_ok += 1
            except Exception as e:
                d.email_erreur = str(e)[:499]
                d.save(update_fields=['email_erreur'])
                erreurs += 1

        if count_ok > 0:
            messages.success(request, f"✅ {count_ok} certificat(s) envoyé(s) par email avec succès aux participants sélectionnés.")
        if erreurs > 0:
            messages.error(request, f"❌ {erreurs} échec(s) d'envoi d'email parmi les participants sélectionnés.")

    elif action == 'regenerer':
        succes = 0
        for d in qs:
            supprimer_fichier_champ(d.fichier_pdf)
            if generer_pdf_certificat(d, formation, request):
                succes += 1
        messages.success(request, f"🔄 {succes} certificat(s) PDF régénéré(s) avec succès pour les participants sélectionnés.")

    elif action == 'telecharger_zip':
        for d in qs:
            if not d.fichier_pdf or not os.path.exists(d.fichier_pdf.path):
                generer_pdf_certificat(d, formation, request)

        diplomes_valides = qs.exclude(fichier_pdf='')
        if not diplomes_valides.exists():
            messages.warning(request, "Aucun PDF disponible pour les participants sélectionnés.")
            return redirect('certificats:details_formation', formation_id=formation.id)

        response = HttpResponse(content_type='application/zip')
        zip_filename = f"certificats_selection_{formation.nom.replace(' ', '_').lower()}.zip"
        response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'

        with zipfile.ZipFile(response, 'w') as zipf:
            for d in diplomes_valides:
                if d.fichier_pdf and os.path.exists(d.fichier_pdf.path):
                    filename = os.path.basename(d.fichier_pdf.name)
                    zipf.write(d.fichier_pdf.path, filename)
        return response

    elif action == 'supprimer':
        for d in qs:
            supprimer_diplome_avec_fichiers(d)
        messages.success(request, f"🗑️ {nb_selectionnes} participant(s) sélectionné(s) et leur(s) certificat(s) ont été supprimés.")

    else:
        messages.error(request, f"Action non reconnue : {action}")

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  DUPLICATION d'une formation
#  BUG 14 FIX : lecture des images depuis le filesystem (open+rb) pour éviter curseur vide
# ============================================================

@login_required
@require_POST
def dupliquer_formation(request, formation_id):
    formation_originale = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template_original = formation_originale.template_diplome

    nouvelle_formation = Formation.objects.create(
        formateur=request.user,
        nom=f"{formation_originale.nom} (copie)",
        organisme=formation_originale.organisme,
        date_session=formation_originale.date_session,
        date_delivrance=formation_originale.date_delivrance,
        duree=formation_originale.duree,
        date_debut=formation_originale.date_debut,
        date_fin=formation_originale.date_fin,
        programme=formation_originale.programme,
        mention_defaut=formation_originale.mention_defaut,
        prefixe_numero=formation_originale.prefixe_numero,
    )

    nouveau_template = DiplomeTemplate.objects.create(
        formation=nouvelle_formation,
        nom_modele_html=template_original.nom_modele_html,
        titre_principal=template_original.titre_principal,
        texte_intro=template_original.texte_intro,
        texte_felicitations=template_original.texte_felicitations,
        mention_formateur=template_original.mention_formateur,
        mention_bas_de_page=template_original.mention_bas_de_page,
        couleur_principale=template_original.couleur_principale,
        couleur_secondaire=template_original.couleur_secondaire,
        couleur_entete=template_original.couleur_entete,
        couleur_fond=template_original.couleur_fond,
        police=template_original.police,
        taille_police=template_original.taille_police,
        espacement_ligne=template_original.espacement_ligne,
        marges=template_original.marges,
        sujet_email=template_original.sujet_email,
        corps_email=template_original.corps_email,
        afficher_duree=template_original.afficher_duree,
        afficher_dates_session=template_original.afficher_dates_session,
        afficher_cachet=template_original.afficher_cachet,
        afficher_logo=template_original.afficher_logo,
        afficher_numero_certificat=template_original.afficher_numero_certificat,
        afficher_note=template_original.afficher_note,
        afficher_mention=template_original.afficher_mention,
        afficher_date_naissance=template_original.afficher_date_naissance,
        afficher_programme=template_original.afficher_programme,
        afficher_qrcode=template_original.afficher_qrcode,
    )

    # BUG 14 FIX : ouvrir le fichier explicitement depuis le disque (évite curseur vide)
    def _copier_image(champ_source, champ_dest, nom_fichier):
        if champ_source and champ_source.name:
            try:
                with open(champ_source.path, 'rb') as f:
                    champ_dest.save(nom_fichier, ContentFile(f.read()), save=False)
            except (FileNotFoundError, ValueError):
                pass  # Fichier source manquant, on continue sans copier

    _copier_image(
        template_original.logo_organisation,
        nouveau_template.logo_organisation,
        os.path.basename(template_original.logo_organisation.name) if template_original.logo_organisation else 'logo.png'
    )
    _copier_image(
        template_original.signature_formateur,
        nouveau_template.signature_formateur,
        os.path.basename(template_original.signature_formateur.name) if template_original.signature_formateur else 'signature.png'
    )
    _copier_image(
        template_original.cachet_organisme,
        nouveau_template.cachet_organisme,
        os.path.basename(template_original.cachet_organisme.name) if template_original.cachet_organisme else 'cachet.png'
    )
    nouveau_template.save()

    messages.success(request, f"Formation \"{formation_originale.nom}\" dupliquée avec succès !")
    return redirect('certificats:editeur_certificat', formation_id=nouvelle_formation.id)


# ============================================================
#  DASHBOARD STATS
#  BUG 8 FIX : utilisation de annotate() → 1 seule requête SQL au lieu de N×3
# ============================================================

@login_required
def dashboard_stats(request):
    # BUG 8 FIX : tout calculer en une seule requête SQL avec annotate()
    formations = Formation.objects.filter(formateur=request.user).annotate(
        nb_certificats=Count('diplomes'),
        nb_emails=Count('diplomes', filter=Q(diplomes__email_envoye=True)),
        nb_pdfs=Count('diplomes', filter=~Q(diplomes__fichier_pdf='')),
    )

    total_formations = formations.count()
    # Agrégats globaux en 2 requêtes (acceptable)
    from django.db.models import Sum
    agregats = formations.aggregate(
        total_certificats=Sum('nb_certificats'),
        total_emails=Sum('nb_emails'),
        total_pdfs=Sum('nb_pdfs'),
    )

    stats_formations = [
        {
            'formation': f,
            'nb_certificats': f.nb_certificats,
            'nb_emails': f.nb_emails,
            'nb_pdfs': f.nb_pdfs,
        }
        for f in formations
    ]

    context = {
        'total_formations': total_formations,
        'total_certificats': agregats['total_certificats'] or 0,
        'total_emails': agregats['total_emails'] or 0,
        'total_pdfs': agregats['total_pdfs'] or 0,
        'stats_formations': stats_formations,
        'titre': 'Dashboard - ValoraPro',
    }
    return render(request, 'certificats/dashboard.html', context)
