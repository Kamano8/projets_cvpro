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

# Imports des services
from services.pdf_service import generer_pdf_certificat, fusionner_pdfs
from services.excel_service import traiter_excel_et_creer_diplomes, exporter_diplomes_excel
from services.email_service import envoyer_tous_les_emails, _FormatSafe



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
        date_session = request.POST.get('date_session') or None

        if nom:
            formation = Formation.objects.create(
                formateur=request.user,
                nom=nom,
                date_session=date_session
            )
            DiplomeTemplate.objects.create(formation=formation)
            messages.success(request, "Formation créée avec succès.")
            return redirect('certificats:details_formation', formation_id=formation.id)
        else:
            messages.error(request, "Le nom de la formation est obligatoire.")

    return render(request, 'certificats/creer_formation.html', {'titre': 'Nouvelle Formation'})


@login_required
def editeur_certificat(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.GET.get('update_preview'):
        template_path = f"certificats/modeles/{template.nom_modele_html}.html"
        html = render_to_string(template_path, {
            'formation': formation,
            'template': template,
            'diplome': {
                'etudiant_prenom': 'Prénom',
                'etudiant_nom': 'Nom',
            }
        }, request=request)
        return HttpResponse(html)

    context = {
        'formation': formation,
        'template': template,
        'titre': f"Éditeur - {formation.nom}"
    }
    return render(request, 'certificats/editeur.html', context)


@login_required
def galerie_templates(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    modeles = [
        {'id': 'classique', 'nom': 'Classique', 'description': 'Un design traditionnel, épuré et professionnel.'},
        {'id': 'elegant', 'nom': 'Élégant', 'description': 'Idéal pour des remises de prix ou diplômes de distinction.'},
        {'id': 'moderne', 'nom': 'Moderne', 'description': 'Look contemporain avec une barre latérale colorée.'}
    ]

    context = {
        'formation': formation,
        'modeles': modeles,
        'titre': f"Choix du modèle - {formation.nom}"
    }
    return render(request, 'certificats/galerie_templates.html', context)


@login_required
def choisir_modele(request, formation_id, modele_nom):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    modeles_valides = ['classique', 'elegant', 'moderne']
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

    modeles_valides = ['classique', 'elegant', 'moderne']
    if modele_nom not in modeles_valides:
        from django.http import HttpResponseNotFound
        return HttpResponseNotFound(f'Modèle "{modele_nom}" inconnu.')

    template_path = f"certificats/modeles/{modele_nom}.html"
    return render(request, template_path, {
        'formation': formation,
        'template': template,
        'diplome': {'etudiant_prenom': 'Prénom', 'etudiant_nom': 'Nom'},
        'is_preview': True
    })


# ============================================================
#  API — Mise à jour du template certificat
# ============================================================

@login_required
@require_POST
def api_mettre_a_jour_certificat(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template = formation.template_diplome

    champs_autorises = [
        'nom_modele_html', 'titre_principal', 'texte_intro',
        'texte_felicitations', 'mention_formateur', 'mention_bas_de_page',
        'couleur_principale', 'couleur_secondaire', 'couleur_entete', 'couleur_fond',
        'police', 'taille_police', 'espacement_ligne', 'marges',
        'sujet_email', 'corps_email', 'filigrane_texte',
        'afficher_duree', 'afficher_note', 'afficher_qrcode',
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
                    valeur = float(valeur)
                except (ValueError, TypeError):
                    continue
            elif champ in ['afficher_duree', 'afficher_note', 'afficher_qrcode']:
                valeur = valeur in ('true', '1', 'on')

            setattr(template, champ, valeur)

    # Gestion des images
    if 'logo_organisation' in request.FILES:
        template.logo_organisation = request.FILES['logo_organisation']
    if 'signature_formateur' in request.FILES:
        template.signature_formateur = request.FILES['signature_formateur']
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
#  TÉLÉCHARGEMENT — ZIP des PDFs
# ============================================================

@login_required
def telecharger_zip(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.exclude(fichier_pdf='')

    if not diplomes.exists():
        messages.warning(request, "Aucun certificat n'est disponible pour le téléchargement.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    response = HttpResponse(content_type='application/zip')
    zip_filename = f"certificats_{formation.nom.replace(' ', '_').lower()}.zip"
    response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'

    with zipfile.ZipFile(response, 'w') as zipf:
        for diplome in diplomes:
            if diplome.fichier_pdf and os.path.exists(diplome.fichier_pdf.path):
                filename = os.path.basename(diplome.fichier_pdf.name)
                zipf.write(diplome.fichier_pdf.path, filename)

    return response


# ============================================================
#  TÉLÉCHARGEMENT — PDF fusionné
#  BUG 3 FIX : écriture dans BytesIO avant de retourner la réponse HTTP
# ============================================================

@login_required
def telecharger_pdf_fusionne(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplomes = formation.diplomes.exclude(fichier_pdf='')

    if not diplomes.exists():
        messages.warning(request, "Aucun certificat n'est disponible pour le téléchargement.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    output_buffer = fusionner_pdfs(diplomes)
    if not output_buffer:
        messages.warning(request, "Les fichiers PDF sont introuvables sur le disque.")
        return redirect('certificats:details_formation', formation_id=formation.id)

    response = HttpResponse(output_buffer.read(), content_type='application/pdf')
    pdf_filename = f"tous_certificats_{formation.nom.replace(' ', '_').lower()}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{pdf_filename}"'
    return response


# ============================================================
#  RÉGÉNÉRATION — Tous les PDFs d'une formation
#  BUG 20 FIX : suppression du import os dupliqué dans la boucle
# ============================================================

@login_required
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


# ============================================================
#  SUPPRESSION
#  BUG 10 FIX : utiliser .delete() du FieldFile pour nettoyer proprement
# ============================================================

def _supprimer_fichier_champ(champ_fichier):
    """Supprime proprement un fichier d'un FieldFile Django."""
    if champ_fichier and champ_fichier.name:
        try:
            champ_fichier.delete(save=False)
        except Exception:
            # Si le fichier n'est plus sur le disque, on continue proprement
            pass


@login_required
def supprimer_formation(request, formation_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    nom = formation.nom

    # BUG 10 FIX : utiliser .delete() du FieldFile au lieu de os.remove direct
    for diplome in formation.diplomes.all():
        _supprimer_fichier_champ(diplome.fichier_pdf)
        _supprimer_fichier_champ(diplome.qr_code)

    template = formation.template_diplome
    _supprimer_fichier_champ(template.logo_organisation)
    _supprimer_fichier_champ(template.signature_formateur)
    _supprimer_fichier_champ(template.filigrane_image)

    formation.delete()
    messages.success(request, f"Formation \"{nom}\" supprimée avec succès.")
    return redirect('certificats:liste_formations')


@login_required
def supprimer_diplome(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    nom_complet = f"{diplome.etudiant_prenom} {diplome.etudiant_nom}"

    # BUG 10 FIX : utiliser .delete() du FieldFile
    _supprimer_fichier_champ(diplome.fichier_pdf)
    _supprimer_fichier_champ(diplome.qr_code)

    diplome.delete()
    messages.success(request, f"Certificat de {nom_complet} supprimé.")
    return redirect('certificats:details_formation', formation_id=formation.id)


@login_required
def regenerer_un_pdf(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    # Supprimer l'ancien fichier proprement
    _supprimer_fichier_champ(diplome.fichier_pdf)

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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Diplômés"

    headers = ["Prénom", "Nom", "Email", "Date de génération", "Numéro de série", "Email envoyé", "Statut Erreur"]

    # Collecter les clés dynamiques de toutes les lignes
    donnees_keys = []
    seen = set()
    for d in diplomes:
        if isinstance(d.donnees, dict):
            for k in d.donnees.keys():
                if k not in seen:
                    donnees_keys.append(k)
                    seen.add(k)

    headers.extend(donnees_keys)
    ws.append(headers)

    for d in diplomes:
        row = [
            d.etudiant_prenom,
            d.etudiant_nom,
            d.etudiant_email,
            d.date_generation.strftime("%d/%m/%Y %H:%M") if d.date_generation else "",
            d.numero_serie,
            "Oui" if d.email_envoye else "Non",
            d.email_erreur
        ]
        for k in donnees_keys:
            row.append(d.donnees.get(k, '') if isinstance(d.donnees, dict) else '')
        ws.append(row)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = (
        f'attachment; filename="diplomes_{formation.nom.replace(" ", "_")}.xlsx"'
    )
    wb.save(response)
    return response


# ============================================================
#  MODIFICATION d'un diplôme existant
# ============================================================

@login_required
def modifier_diplome(request, formation_id, diplome_id):
    formation = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    diplome = get_object_or_404(Diplome, id=diplome_id, formation=formation)

    if request.method == 'POST':
        diplome.etudiant_prenom = request.POST.get('prenom', diplome.etudiant_prenom).strip()
        diplome.etudiant_nom = request.POST.get('nom', diplome.etudiant_nom).strip()
        diplome.etudiant_email = request.POST.get('email', diplome.etudiant_email).strip()
        diplome.save()

        messages.success(
            request,
            f"Informations de {diplome.etudiant_prenom} {diplome.etudiant_nom} mises à jour."
        )
        if request.POST.get('regenerer') == 'on':
            return redirect('certificats:regenerer_un_pdf', formation_id=formation.id, diplome_id=diplome.id)

    return redirect('certificats:details_formation', formation_id=formation.id)


# ============================================================
#  DUPLICATION d'une formation
#  BUG 14 FIX : lecture des images depuis le filesystem (open+rb) pour éviter curseur vide
# ============================================================

@login_required
def dupliquer_formation(request, formation_id):
    formation_originale = get_object_or_404(Formation, id=formation_id, formateur=request.user)
    template_original = formation_originale.template_diplome

    nouvelle_formation = Formation.objects.create(
        formateur=request.user,
        nom=f"{formation_originale.nom} (copie)",
        date_session=formation_originale.date_session,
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
        afficher_note=template_original.afficher_note,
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
