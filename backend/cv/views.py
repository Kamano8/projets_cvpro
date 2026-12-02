from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST

from .models import CV, Section, ElementSection, Competence, Langue, Hobbie, SocialLink
from templates_cv.models import TemplateCV


def accueil(request):
    templates = TemplateCV.objects.filter(est_actif=True)
    context = {
        'titre': 'CVPro - Createur de CV Gratuit en Ligne',
        'sous_titre': 'En quelques minutes seulement, creez un CV moderne et telechargez-le en PDF.',
        'templates': templates,
    }
    return render(request, 'cv/accueil.html', context)


@login_required
def tableau_de_bord(request):
    """
    Vue globale du tableau de bord affichant les statistiques de l'utilisateur
    (CVs créés, CVs publiés, Vues, Téléchargements).
    """
    from django.db.models import Sum

    user_cvs = CV.objects.filter(utilisateur=request.user)
    nb_cvs = user_cvs.count()
    nb_cvs_publies = user_cvs.filter(statut='publie').count()
    
    cv_agregats = user_cvs.aggregate(
        total_telechargements=Sum('nombre_telechargements'),
        total_vues=Sum('nombre_vues')
    )
    nb_telechargements = cv_agregats['total_telechargements'] or 0
    nb_vues = cv_agregats['total_vues'] or 0

    cvs_recents = user_cvs.select_related('template').order_by('-date_modification')[:6]

    context = {
        'titre': 'Tableau de bord',
        'nb_cvs': nb_cvs,
        'nb_cvs_publies': nb_cvs_publies,
        'nb_telechargements': nb_telechargements,
        'nb_vues': nb_vues,
        'cvs_recents': cvs_recents,
    }
    return render(request, 'cv/tableau_de_bord.html', context)


@login_required
def liste_cv(request):
    # BUG 15 FIX : select_related pour éviter N+1 queries sur template et utilisateur
    cvs = CV.objects.filter(utilisateur=request.user).select_related('template', 'utilisateur')
    context = {
        'cvs': cvs,
        'titre': 'Curriculum vitae',
    }
    return render(request, 'cv/liste_cv.html', context)


@login_required
def detail_cv(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)
    sections = cv.sections.all().prefetch_related('elements')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()
    social_links = cv.social_links.all()

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': social_links,
        'titre': cv.titre,
    }
    return render(request, 'cv/detail_cv.html', context)


@login_required
def creer_cv(request):
    """
    Crée un nouveau CV vierge prêt à être rempli par l'utilisateur (feuille blanche).
    """
    from services.cv_service import SECTIONS_DEFAUT

    template_slug = request.GET.get('template') or request.POST.get('template')
    template = None
    if template_slug:
        template = TemplateCV.objects.filter(slug=template_slug, est_actif=True).first()
    if template is None:
        template = TemplateCV.objects.filter(slug='moderne_aurora', est_actif=True).first()
    if template is None:
        template = TemplateCV.objects.filter(est_actif=True).first()

    titre_cv = request.POST.get('titre') if request.method == 'POST' else None
    if not titre_cv:
        titre_cv = "CV sans titre"

    with transaction.atomic():
        cv = CV.objects.create(
            utilisateur=request.user,
            titre=titre_cv,
            template=template,
            prenom=request.user.first_name or '',
            nom=request.user.last_name or '',
            email=request.user.email or '',
            telephone=getattr(request.user, 'telephone', '') or '',
            poste_recherche='',
            description='',
            ville=getattr(request.user, 'ville', '') or '',
            pays=getattr(request.user, 'pays', '') or '',
            adresse=getattr(request.user, 'adresse', '') or '',
            linkedin='',
            site_web='',
        )

        # Création des sections vides par défaut (sans éléments factices)
        for ordre, (type_sec, titre_sec) in enumerate(SECTIONS_DEFAUT, 1):
            Section.objects.create(cv=cv, type_section=type_sec, titre=titre_sec, ordre=ordre)

    messages.success(request, 'Nouveau CV créé avec succès !')
    return redirect('cv:editeur', pk=cv.pk)


@login_required
def editeur_cv(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    # Si requete AJAX pour changer template -> retourne HTML du nouveau template
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.GET.get('template'):
        template_slug = request.GET.get('template')
        try:
            nouveau_template = TemplateCV.objects.get(slug=template_slug, est_actif=True)
            cv.template = nouveau_template
            cv.save()
        except TemplateCV.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Template non trouve'})

        sections = cv.sections.all().prefetch_related('elements')
        competences = cv.competences.all()
        langues = cv.langues.all()
        hobbies = cv.hobbies.all()

        context = {
            'cv': cv,
            'sections': sections,
            'competences': competences,
            'langues': langues,
            'hobbies': hobbies,
            'social_links': cv.social_links.all(),
        }

        template_path = cv.template.fichier_template if (cv.template and cv.template.fichier_template) else 'cv/modeles/moderne_aurora.html'
        html = render_to_string(template_path, context, request=request)
        if cv.langue == 'en':
            traductions = [
                ('Expériences Professionnelles', 'Work Experience'),
                ('EXPÉRIENCES PROFESSIONNELLES', 'WORK EXPERIENCE'),
                ('Expériences', 'Experience'),
                ('EXPÉRIENCES', 'EXPERIENCE'),
                ('Formation & Diplômes', 'Education'),
                ('Formation', 'Education'),
                ('FORMATION', 'EDUCATION'),
                ('Compétences', 'Skills'),
                ('COMPÉTENCES', 'SKILLS'),
                ('Langues', 'Languages'),
                ('LANGUES', 'LANGUAGES'),
                ("Centres d'intérêt", 'Interests'),
                ("CENTRES D'INTÉRÊT", 'INTERESTS'),
                ('Intérêts', 'Interests'),
                ('INTÉRÊTS', 'INTERESTS'),
                ('Profil', 'Profile'),
                ('PROFIL', 'PROFILE'),
                ('Projets', 'Projects'),
                ('PROJETS', 'PROJECTS'),
                ('Réseaux', 'Social'),
                ('RÉSEAUX', 'SOCIAL'),
                ('En cours', 'Present'),
                ('Présent', 'Present'),
            ]
            for fr, en in traductions:
                html = html.replace(fr, en)
        return HttpResponse(html)

    # Si requete GET normal avec ?template= -> redirection
    template_slug = request.GET.get('template')
    if template_slug and request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        try:
            nouveau_template = TemplateCV.objects.get(slug=template_slug, est_actif=True)
            cv.template = nouveau_template
            cv.save()
            messages.success(request, 'Template applique !')
        except TemplateCV.DoesNotExist:
            messages.error(request, 'Template non trouve.')
        return redirect('cv:editeur', pk=cv.pk)

    sections = cv.sections.all().prefetch_related('elements')
    templates = TemplateCV.objects.filter(est_actif=True).order_by('ordre')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()

    color_swatches = [
        ('#4F46E5', 'Indigo'), ('#2563eb', 'Bleu'), ('#0891b2', 'Cyan'),
        ('#0d9488', 'Teal'), ('#16a34a', 'Vert'), ('#ca8a04', 'Or'),
        ('#ea580c', 'Orange'), ('#dc2626', 'Rouge'), ('#db2777', 'Rose'),
        ('#7c3aed', 'Violet'), ('#6c3fe0', 'Néon'), ('#1f2937', 'Noir'),
    ]

    context = {
        'cv': cv,
        'sections': sections,
        'templates': templates,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'color_swatches': color_swatches,
        'titre': 'Editeur - ' + cv.titre,
    }
    return render(request, 'cv/editeur.html', context)


@login_required
def modifier_cv(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)
    return redirect('cv:editeur', pk=cv.pk)


@login_required
def supprimer_cv(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    if request.method == 'POST':
        titre = cv.titre
        cv.delete()
        messages.success(request, 'Le CV "' + titre + '" a ete supprime.')
        return redirect('cv:liste_cv')

    context = {
        'cv': cv,
        'titre': 'Supprimer : ' + cv.titre,
    }
    return render(request, 'cv/supprimer_cv.html', context)


# ========== API CV ==========

@login_required
@require_POST
def api_mettre_a_jour_cv(request, pk):
    """
    Mise à jour partielle du CV via AJAX depuis l'éditeur.
    Seuls les champs présents dans la requête POST sont mis à jour (update_fields).
    """
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    champs_autorises = [
        'titre', 'poste_recherche', 'description',
        'prenom', 'nom', 'email', 'telephone', 'adresse',
        'ville', 'code_postal', 'pays', 'date_naissance',
        'lieu_naissance', 'nationalite', 'permis', 'etat_civil',
        'linkedin', 'site_web',
        'couleur_principale', 'couleur_secondaire', 'couleur_entete', 'police',
        'taille_police', 'espacement_ligne', 'espacement_paragraphes',
        'espacement_sections', 'marges', 'forme_photo',
        'statut', 'est_public', 'langue',
    ]

    champs_modifies = []
    for champ in champs_autorises:
        if champ in request.POST:
            valeur = request.POST[champ]
            if champ in ['taille_police', 'espacement_paragraphes', 'espacement_sections', 'marges']:
                try:
                    valeur = int(valeur)
                except ValueError:
                    continue
            elif champ == 'espacement_ligne':
                try:
                    valeur = float(valeur)
                except ValueError:
                    continue
            elif champ == 'est_public':
                valeur = valeur == 'true'
            elif champ == 'date_naissance':
                if not valeur:
                    valeur = None
                else:
                    from datetime import datetime
                    try:
                        valeur = datetime.strptime(valeur, '%Y-%m-%d').date()
                    except ValueError:
                        continue

            setattr(cv, champ, valeur)
            champs_modifies.append(champ)

    if champs_modifies:
        # N'écrire en BDD que les champs réellement modifiés
        cv.save(update_fields=champs_modifies)

    return JsonResponse({'success': True})


@login_required
@require_POST
def api_upload_photo(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    if 'photo' not in request.FILES:
        return JsonResponse({'success': False, 'error': 'Aucune photo envoyée'})

    fichier = request.FILES['photo']

    # BUG 12 FIX : validation du type MIME et de la taille du fichier
    TYPES_AUTORISES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
    EXTENSIONS_AUTORISEES = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
    TAILLE_MAX_OCTETS = 5 * 1024 * 1024  # 5 Mo

    import os as _os
    _, ext = _os.path.splitext(fichier.name.lower())
    if ext not in EXTENSIONS_AUTORISEES:
        return JsonResponse({
            'success': False,
            'error': f'Extension non autorisée ({ext}). Formats acceptés : JPG, PNG, WEBP, GIF.'
        })

    if fichier.content_type not in TYPES_AUTORISES:
        return JsonResponse({
            'success': False,
            'error': 'Type de fichier non autorisé. Veuillez uploader une image.'
        })

    if fichier.size > TAILLE_MAX_OCTETS:
        return JsonResponse({
            'success': False,
            'error': f'Fichier trop volumineux ({fichier.size // 1024 // 1024} Mo). Maximum : 5 Mo.'
        })

    # Supprimer l'ancienne photo si elle existe
    if cv.photo:
        try:
            cv.photo.delete(save=False)
        except Exception:
            pass

    cv.photo = fichier
    cv.save(update_fields=['photo'])
    return JsonResponse({
        'success': True,
        'photo_url': cv.photo.url,
    })


@login_required
@require_POST
def api_supprimer_photo(request, pk):
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)

    if cv.photo:
        cv.photo.delete()
        cv.photo = None
        cv.save()
        return JsonResponse({'success': True})

    return JsonResponse({'success': False, 'error': 'Aucune photo a supprimer'})


# ========== API ELEMENTS DE SECTION ==========

def _parser_date_element(date_str):
    """Parse une date de manière tolérante (supporte YYYY-MM-DD, YYYY-MM, DD/MM/YYYY)."""
    if not date_str:
        return None
    from datetime import datetime
    for fmt in ('%Y-%m-%d', '%Y-%m', '%d/%m/%Y', '%m/%Y', '%Y'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


@login_required
@require_POST
def api_ajouter_element(request, section_id):
    section = get_object_or_404(Section, pk=section_id, cv__utilisateur=request.user)

    titre = request.POST.get('titre', '').strip() or 'Nouvel élément'
    date_deb = _parser_date_element(request.POST.get('date_debut'))
    est_en_cours = request.POST.get('est_en_cours') == 'true'
    date_fin = None if est_en_cours else _parser_date_element(request.POST.get('date_fin'))

    try:
        element = ElementSection.objects.create(
            section=section,
            titre=titre,
            sous_titre=request.POST.get('sous_titre', '').strip(),
            description=request.POST.get('description', '').strip(),
            date_debut=date_deb,
            date_fin=date_fin,
            mois_debut=date_deb.month if date_deb else None,
            annee_debut=date_deb.year if date_deb else None,
            mois_fin=date_fin.month if date_fin else None,
            annee_fin=date_fin.year if date_fin else None,
            est_en_cours=est_en_cours,
            lieu=request.POST.get('lieu', '').strip(),
            niveau=request.POST.get('niveau', '').strip(),
            pourcentage=request.POST.get('pourcentage') or None,
            ordre=section.elements.count(),
        )

        return JsonResponse({
            'success': True,
            'element_id': element.pk,
            'titre': element.titre,
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': f"Erreur d'enregistrement : {str(e)}"}, status=400)


@login_required
def api_get_element(request, element_id):
    """GET — retourne les données d'un élément pour pré-remplir la modale."""
    element = get_object_or_404(ElementSection, pk=element_id, section__cv__utilisateur=request.user)
    
    # Formater en YYYY-MM-DD pour les <input type="date">
    date_deb_str = ''
    if element.date_debut:
        date_deb_str = element.date_debut.strftime('%Y-%m-%d')
    elif element.annee_debut:
        date_deb_str = f"{element.annee_debut:04d}-{element.mois_debut or 1:02d}-01"

    date_fin_str = ''
    if element.date_fin:
        date_fin_str = element.date_fin.strftime('%Y-%m-%d')
    elif element.annee_fin:
        date_fin_str = f"{element.annee_fin:04d}-{element.mois_fin or 1:02d}-01"

    return JsonResponse({
        'success': True,
        'element': {
            'id': element.pk,
            'titre': element.titre,
            'sous_titre': element.sous_titre,
            'description': element.description,
            'date_debut': date_deb_str,
            'date_fin': date_fin_str,
            'est_en_cours': element.est_en_cours,
            'lieu': element.lieu,
            'niveau': element.niveau,
            'pourcentage': element.pourcentage,
            'section_id': element.section_id,
        },
    })


@login_required
@require_POST
def api_modifier_element(request, element_id):
    element = get_object_or_404(ElementSection, pk=element_id, section__cv__utilisateur=request.user)

    # Mode « formulaire complet » : tous les champs sont envoyés d'un coup
    if 'titre' in request.POST:
        element.titre = request.POST.get('titre', element.titre).strip()
        element.sous_titre = request.POST.get('sous_titre', element.sous_titre).strip()
        element.description = request.POST.get('description', element.description).strip()
        element.lieu = request.POST.get('lieu', element.lieu).strip()
        element.est_en_cours = request.POST.get('est_en_cours') == 'true'
        date_deb = _parser_date_element(request.POST.get('date_debut'))
        date_fin = None if element.est_en_cours else _parser_date_element(request.POST.get('date_fin'))
        
        element.date_debut = date_deb
        element.date_fin = date_fin
        element.mois_debut = date_deb.month if date_deb else None
        element.annee_debut = date_deb.year if date_deb else None
        element.mois_fin = date_fin.month if date_fin else None
        element.annee_fin = date_fin.year if date_fin else None
        
        element.save()
        return JsonResponse({'success': True})

    # Mode « champ unique » (legacy)
    champ = request.POST.get('champ')
    valeur = request.POST.get('valeur')

    if champ and hasattr(element, champ):
        if champ == 'est_en_cours':
            valeur = valeur == 'true'
        elif champ in ['date_debut', 'date_fin']:
            valeur = valeur or None
        elif champ == 'pourcentage':
            valeur = int(valeur) if valeur else None
        elif champ in ['annee_debut', 'annee_fin', 'mois_debut', 'mois_fin']:
            valeur = int(valeur) if valeur else None

        setattr(element, champ, valeur)
        element.save()
        return JsonResponse({'success': True})

    return JsonResponse({'success': False, 'error': 'Champ invalide'})


@login_required
@require_POST
def api_supprimer_element(request, element_id):
    element = get_object_or_404(ElementSection, pk=element_id, section__cv__utilisateur=request.user)
    element.delete()
    return JsonResponse({'success': True})


# ========== API COMPETENCES ==========

@login_required
@require_POST
def api_ajouter_competence(request, cv_id):
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    competence = Competence.objects.create(
        cv=cv,
        nom=request.POST.get('nom', 'Nouvelle competence'),
        categorie=request.POST.get('categorie', 'technique'),
        niveau=request.POST.get('niveau', ''),
        ordre=cv.competences.count(),
    )

    return JsonResponse({
        'success': True,
        'competence_id': competence.pk,
        'nom': competence.nom,
    })


@login_required
@require_POST
def api_modifier_competence(request, competence_id):
    competence = get_object_or_404(Competence, pk=competence_id, cv__utilisateur=request.user)

    champ = request.POST.get('champ')
    valeur = request.POST.get('valeur')

    # BUG 5 FIX : whitelist des champs modifiables pour éviter la corruption de données
    CHAMPS_AUTORISES = {'nom', 'categorie', 'niveau', 'ordre'}
    if champ not in CHAMPS_AUTORISES:
        return JsonResponse({'success': False, 'error': f'Champ "{champ}" non autorisé.'})

    if champ == 'ordre':
        try:
            valeur = int(valeur)
        except (ValueError, TypeError):
            return JsonResponse({'success': False, 'error': 'Valeur invalide pour "ordre".'})

    setattr(competence, champ, valeur)
    competence.save()
    return JsonResponse({'success': True})


@login_required
@require_POST
def api_supprimer_competence(request, competence_id):
    competence = get_object_or_404(Competence, pk=competence_id, cv__utilisateur=request.user)
    competence.delete()
    return JsonResponse({'success': True})


# ========== API LANGUES ==========

@login_required
@require_POST
def api_ajouter_langue(request, cv_id):
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    langue = Langue.objects.create(
        cv=cv,
        nom=request.POST.get('nom', 'Nouvelle langue'),
        niveau=request.POST.get('niveau', 'A1'),
        certificat=request.POST.get('certificat', ''),
        ordre=cv.langues.count(),
    )

    return JsonResponse({
        'success': True,
        'langue_id': langue.pk,
        'nom': langue.nom,
    })


@login_required
@require_POST
def api_modifier_langue(request, langue_id):
    langue = get_object_or_404(Langue, pk=langue_id, cv__utilisateur=request.user)

    champ = request.POST.get('champ')
    valeur = request.POST.get('valeur')

    # BUG 5 FIX : whitelist des champs modifiables
    CHAMPS_AUTORISES = {'nom', 'niveau', 'certificat', 'ordre'}
    if champ not in CHAMPS_AUTORISES:
        return JsonResponse({'success': False, 'error': f'Champ "{champ}" non autorisé.'})

    if champ == 'ordre':
        try:
            valeur = int(valeur)
        except (ValueError, TypeError):
            return JsonResponse({'success': False, 'error': 'Valeur invalide pour "ordre".'})

    setattr(langue, champ, valeur)
    langue.save()
    return JsonResponse({'success': True})


@login_required
@require_POST
def api_supprimer_langue(request, langue_id):
    langue = get_object_or_404(Langue, pk=langue_id, cv__utilisateur=request.user)
    langue.delete()
    return JsonResponse({'success': True})


# ========== API HOBBIES ==========

@login_required
@require_POST
def api_ajouter_hobbie(request, cv_id):
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    hobbie = Hobbie.objects.create(
        cv=cv,
        nom=request.POST.get('nom', 'Nouveau hobby'),
        icone=request.POST.get('icone', ''),
        ordre=cv.hobbies.count(),
    )

    return JsonResponse({
        'success': True,
        'hobbie_id': hobbie.pk,
        'nom': hobbie.nom,
    })


@login_required
@require_POST
def api_modifier_hobbie(request, hobbie_id):
    hobbie = get_object_or_404(Hobbie, pk=hobbie_id, cv__utilisateur=request.user)

    champ = request.POST.get('champ')
    valeur = request.POST.get('valeur')

    # BUG 5 FIX : whitelist des champs modifiables
    CHAMPS_AUTORISES = {'nom', 'icone', 'ordre'}
    if champ not in CHAMPS_AUTORISES:
        return JsonResponse({'success': False, 'error': f'Champ "{champ}" non autorisé.'})

    if champ == 'ordre':
        try:
            valeur = int(valeur)
        except (ValueError, TypeError):
            return JsonResponse({'success': False, 'error': 'Valeur invalide pour "ordre".'})

    setattr(hobbie, champ, valeur)
    hobbie.save()
    return JsonResponse({'success': True})


@login_required
@require_POST
def api_supprimer_hobbie(request, hobbie_id):
    hobbie = get_object_or_404(Hobbie, pk=hobbie_id, cv__utilisateur=request.user)
    hobbie.delete()
    return JsonResponse({'success': True})


# ========== API SOCIAL LINKS ==========

@login_required
@require_POST
def api_ajouter_social(request, cv_id):
    cv = get_object_or_404(CV, pk=cv_id, utilisateur=request.user)

    social = SocialLink.objects.create(
        cv=cv,
        plateforme=request.POST.get('plateforme', 'autre'),
        url=request.POST.get('url', ''),
        ordre=cv.social_links.count(),
    )

    return JsonResponse({
        'success': True,
        'social_id': social.pk,
        'plateforme': social.plateforme,
    })


@login_required
@require_POST
def api_supprimer_social(request, social_id):
    social = get_object_or_404(SocialLink, pk=social_id, cv__utilisateur=request.user)
    social.delete()
    return JsonResponse({'success': True})


@login_required
def preview_cv(request, pk):
    """
    Rendu complet d'un CV réel pour affichage miniature dans un iframe (liste des CVs).
    """
    cv = get_object_or_404(CV, pk=pk, utilisateur=request.user)
    
    template_path = cv.template.fichier_template if (cv.template and cv.template.fichier_template) else 'cv/modeles/moderne_aurora.html'
    sections = cv.sections.all().prefetch_related('elements')
    competences = cv.competences.all()
    langues = cv.langues.all()
    hobbies = cv.hobbies.all()

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': cv.social_links.all(),
        'is_preview': True,
    }
    html = render_to_string(template_path, context, request=request)
    if cv.langue == 'en':
        traductions = [
            ('Expériences Professionnelles', 'Work Experience'),
            ('EXPÉRIENCES PROFESSIONNELLES', 'WORK EXPERIENCE'),
            ('Expériences', 'Experience'),
            ('EXPÉRIENCES', 'EXPERIENCE'),
            ('Formation & Diplômes', 'Education'),
            ('Formation', 'Education'),
            ('FORMATION', 'EDUCATION'),
            ('Compétences', 'Skills'),
            ('COMPÉTENCES', 'SKILLS'),
            ('Langues', 'Languages'),
            ('LANGUES', 'LANGUAGES'),
            ("Centres d'intérêt", 'Interests'),
            ("CENTRES D'INTÉRÊT", 'INTERESTS'),
            ('Intérêts', 'Interests'),
            ('INTÉRÊTS', 'INTERESTS'),
            ('Profil', 'Profile'),
            ('PROFIL', 'PROFILE'),
            ('Projets', 'Projects'),
            ('PROJETS', 'PROJECTS'),
            ('Réseaux', 'Social'),
            ('RÉSEAUX', 'SOCIAL'),
            ('En cours', 'Present'),
            ('Présent', 'Present'),
        ]
        for fr, en in traductions:
            html = html.replace(fr, en)
    return HttpResponse(html)


# ========== PREVIEW TEMPLATE - DONNEES UNIFORMES POUR TOUS LES MODELES ==========

def preview_template(request, slug):
    """
    Rendu miniature d'un template CV pour l'iframe du carrousel.
    Utilise les MEMES donnees demo pour TOUS les templates.
    Accessible SANS login.
    """
    from django.template.loader import get_template
    from django.template.exceptions import TemplateDoesNotExist

    template_path = 'cv/modeles/' + slug + '.html'

    try:
        get_template(template_path)
    except TemplateDoesNotExist:
        from django.http import HttpResponseNotFound
        return HttpResponseNotFound('Template "' + slug + '" non trouve')

    # Encoder la photo en base64 pour que Playwright puisse l'afficher sans requete HTTP
    import base64
    import os as _os
    from django.conf import settings as _settings
    _portrait_files = ['images-3.jpg', 'images-4.jpg', 'images-1.jpg', 'images-2.jpg']
    _p_name = _portrait_files[sum(ord(c) for c in slug) % len(_portrait_files)]
    _portrait_path = _os.path.join(_settings.MEDIA_ROOT, 'cv_photos', 'defaults', _p_name)
    _photo_url = f'/media/cv_photos/defaults/{_p_name}'  # fallback
    if _os.path.exists(_portrait_path):
        with open(_portrait_path, 'rb') as _f:
            _photo_b64 = base64.b64encode(_f.read()).decode('ascii')
        _photo_url = f'data:image/jpeg;base64,{_photo_b64}'

    class _DemoPhoto:
        url = _photo_url

    class DemoCV:
        prenom = 'Jean'
        nom = 'Dupont'
        poste_recherche = 'Développeur Full Stack'
        email = 'contact@exemple.com'
        telephone = '+33 6 12 34 56 78'
        adresse = 'Paris, France'
        ville = 'Paris'
        code_postal = '75000'
        pays = 'France'
        linkedin = ''
        site_web = ''
        description = ('Professionnel rigoureux et passionné par les technologies du web. '
                       'Conception et développement d\'applications performantes, intuitives et évolutives. '
                       'Autonome, force de proposition et engagé dans la réussite de projets ambitieux.')
        couleur_principale = '#2563eb'
        couleur_secondaire = '#1e40af'
        couleur_entete = '#ffffff'
        police = 'Inter'
        taille_police = 11
        espacement_ligne = 1.25
        espacement_paragraphes = 10
        espacement_sections = 15
        marges = 20
        photo = _DemoPhoto()

    class DemoSection:
        def __init__(self, pk, titre, type_section, elements=None):
            self.pk = pk
            self.titre = titre
            self.type_section = type_section
            self._elements = elements or []
            self.titre_personnalise = ''
            self.description = ''
            self.ordre = pk
            self.est_visible = True
            self.titre_affiche = titre

        class _ElementsManager:
            def __init__(self, items):
                self._items = items
            def all(self):
                return self._items

        @property
        def elements(self):
            return self._ElementsManager(self._elements)

    class DemoElement:
        def __init__(self, pk, titre, sous_titre='', description='', periode='', lieu=''):
            self.pk = pk
            self.titre = titre
            self.sous_titre = sous_titre
            self.description = description
            self.periode_affiche = periode
            self.lieu = lieu
            self.ordre = pk
            self.est_visible = True
            self.niveau = ''
            self.pourcentage = None
            self.date_debut = None
            self.date_fin = None
            self.est_en_cours = False

    cv = DemoCV()

    sections = [
        DemoSection(1, 'Expériences professionnelles', 'experience', [
            DemoElement(1,
                'CVPro — Plateforme de Génération de CV Professionnels',
                'Concepteur et développeur (Django)',
                ('• Éditeur de CV en temps réel avec modèles riches, personnalisation des couleurs, polices et marges, et export PDF HD.\n'
                 '• Système d\'authentification sécurisé avec 2FA et protection avancée des données personnelles.\n'
                 '• Mise en place d’un système de thèmes clair et sombre et d’un design responsive haute fidélité.'),
                '2026', 'Conakry, Guinée'),
            DemoElement(2,
                'N’MA SIM — Borne self-service (Orange Summer Challenge)',
                'Développeur et concepteur du prototype',
                ('• Développement du site (front-end et back-end), hébergé sur Vercel et affiché en mode kiosque sur l’écran de la borne.\n'
                 '• Architecture IoT : ESP32 pour les composants (servomoteur, capteurs) et Raspberry Pi pour l’interface.\n'
                 '• Réalisation d’un prototype du mécanisme de distribution des cartes avec servomoteur, dans un boîtier en bois.'),
                '2026', 'Conakry, Guinée'),
        ]),
        DemoSection(2, 'Formation', 'formation', [
            DemoElement(3,
                'Formation en développement logiciel : Python, Django et Java',
                'Institut Supérieur de Technologie',
                'Approfondissement en algorithmique, programmation orientée objet, architecture logicielle et développement web/IoT.',
                '2024 — 2026', 'Guinée'),
            DemoElement(4,
                'Baccalauréat Sciences Mathématiques',
                'Lycée d’Excellence',
                'Diplôme de fin d’études secondaires avec mention, parcours scientifique axé sur les mathématiques et la physique.',
                '2023', 'Guinée'),
        ]),
        DemoSection(3, 'Projets d’ingénierie', 'projet', [
            DemoElement(5,
                'CVPro — SaaS Numérique',
                'Architecture web Django & PDF Vectoriel',
                'Conception complète d’une plateforme SaaS d’édition de CV et d’émission de titres académiques certifiés.',
                '2026', 'Projet'),
            DemoElement(6,
                'Borne Interactive N’MA SIM',
                'Système embarqué IoT (ESP32 / Raspberry Pi)',
                'Automate physique de distribution de SIM avec contrôle d’accès et télémétrie distante.',
                '2026', 'Projet'),
        ]),
    ]

    class DemoCompetence:
        def __init__(self, nom, niveau):
            self.nom = nom
            self.niveau = str(niveau)
            self.categorie = 'technique'

    competences = [
        DemoCompetence('Python', 4),
        DemoCompetence('Django', 4),
        DemoCompetence('Java', 3),
        DemoCompetence('SQL, SQLite et MySQL', 3),
        DemoCompetence('REST API', 3),
        DemoCompetence('Git et GitHub', 3),
        DemoCompetence('HTML, CSS et JavaScript', 3),
        DemoCompetence('IoT : ESP32 et Raspberry Pi', 3),
    ]

    class DemoLangue:
        def __init__(self, nom, niveau, display):
            self.nom = nom
            self.niveau = niveau
            self._display = display
        def get_niveau_display(self):
            return self._display

    langues = [
        DemoLangue('Français', 'natif', 'Courant (Langue maternelle)'),
        DemoLangue('Anglais', 'B2', 'Intermédiaire (Technique)'),
    ]

    class DemoHobbie:
        def __init__(self, nom, icone):
            self.nom = nom
            self.icone = icone

    hobbies = [
        DemoHobbie('Programmation et développement web', '💻'),
        DemoHobbie('Électronique embarquée (ESP32, Raspberry Pi)', '⚡'),
        DemoHobbie('Intelligence artificielle', '🤖'),
        DemoHobbie('Concours d’innovation technologique', '🏆'),
    ]

    class _QuerySetManager:
        def __init__(self, items):
            self._items = items
        def all(self):
            return self._items

    cv.competences = _QuerySetManager(competences)
    cv.langues = _QuerySetManager(langues)
    cv.hobbies = _QuerySetManager(hobbies)

    context = {
        'cv': cv,
        'sections': sections,
        'competences': competences,
        'langues': langues,
        'hobbies': hobbies,
        'social_links': [],
        'logiciels': [],
        'couleur': cv.couleur_principale,
        'police': cv.police,
    }

    html = render_to_string(template_path, context, request=request)
    if cv.langue == 'en':
        traductions = [
            ('Expériences Professionnelles', 'Work Experience'),
            ('EXPÉRIENCES PROFESSIONNELLES', 'WORK EXPERIENCE'),
            ('Expériences', 'Experience'),
            ('EXPÉRIENCES', 'EXPERIENCE'),
            ('Formation & Diplômes', 'Education'),
            ('Formation', 'Education'),
            ('FORMATION', 'EDUCATION'),
            ('Compétences', 'Skills'),
            ('COMPÉTENCES', 'SKILLS'),
            ('Langues', 'Languages'),
            ('LANGUES', 'LANGUAGES'),
            ("Centres d'intérêt", 'Interests'),
            ("CENTRES D'INTÉRÊT", 'INTERESTS'),
            ('Intérêts', 'Interests'),
            ('INTÉRÊTS', 'INTERESTS'),
            ('Profil', 'Profile'),
            ('PROFIL', 'PROFILE'),
            ('Projets', 'Projects'),
            ('PROJETS', 'PROJECTS'),
            ('Réseaux', 'Social'),
            ('RÉSEAUX', 'SOCIAL'),
            ('En cours', 'Present'),
            ('Présent', 'Present'),
        ]
        for fr, en in traductions:
            html = html.replace(fr, en)
    return HttpResponse(html)


# ============================================================
#                     ASSISTANT D'ÉCRITURE IA
# ============================================================
import os
import json
import urllib.request
import urllib.error

def generer_reponse_mock(action, texte, champ, mots_cles=None):
    """
    Générateur dynamique et contextuel de suggestions professionnelles pour CV.
    Garantit des variations uniques à chaque clic et une adaptation stricte à la rubrique (profil, expérience, formation, etc.).
    """
    import random
    texte = (texte or '').strip()
    champ = (champ or '').lower()
    mots = (mots_cles or '').strip()

    if action == 'score':
        score = 35
        if texte:
            words = len(texte.split())
            score += min(35, words * 1.2)
            verbes = ["conception", "développement", "réalisation", "gérer", "créer", "optimiser", "piloter", "concevoir", "implémenter", "superviser", "déployer"]
            score += sum(10 for v in verbes if v in texte.lower())
            informels = ["je suis", "j'ai fait", "truc", "chose"]
            score -= sum(15 for inf in informels if inf in texte.lower())
        score = max(10, min(100, int(score)))
        
        status = "Faible"
        if score > 85: status = "Excellent"
        elif score > 60: status = "Bon"
        elif score > 35: status = "À améliorer"
        
        return {"score": score, "status": status}

    elif action == 'verifier':
        checks = []
        recommendations = []
        words = len(texte.split()) if texte else 0
        
        typos = {
            "developpeur": "développeur", 
            "competance": "compétence", 
            "experiance": "expérience", 
            "responsabilite": "responsabilité",
            "creer": "créer",
        }
        found_typos = [k for k in typos.keys() if k in texte.lower()]
        checks.append({"title": "Orthographe & Grammaire", "passed": len(found_typos) == 0})
        if found_typos:
            recommendations.append(f"Corriger les termes mal orthographiés détectés : {', '.join(found_typos)}.")

        checks.append({"title": "Longueur optimale", "passed": 10 <= words <= 80})
        if words < 10:
            recommendations.append("Développer cette rubrique pour la rendre plus représentative (min. 10 mots).")
        elif words > 80:
            recommendations.append("Synthétiser le texte pour une meilleure lisibilité (max. 80 mots).")

        verbes = ["concevoir", "développer", "réaliser", "gérer", "optimiser", "implémenter", "piloter", "collaborer", "superviser", "automatiser"]
        has_verbs = any(v in texte.lower() for v in verbes)
        checks.append({"title": "Verbes d'action", "passed": has_verbs})
        if not has_verbs:
            recommendations.append("Utiliser des verbes d'action percutants (ex: 'Concevoir', 'Gérer', 'Optimiser').")

        informel = any(inf in texte.lower() for inf in ["je suis", "j'ai", "je ", "mon ", "ma "])
        checks.append({"title": "Ton professionnel", "passed": not informel})
        if informel:
            recommendations.append("Préférer un ton impersonnel et actif (éviter 'Je', 'Mon', 'J'ai').")

        return {"checks": checks, "recommendations": recommendations}

    elif action == 'corriger':
        corrections_map = {
            "developpeur": "développeur",
            "developpeurs": "développeurs",
            "djangot": "Django",
            "competance": "compétence",
            "competances": "compétences",
            "experiance": "expérience",
            "experiances": "expériences",
            "responsabilite": "responsabilité",
            "responsabilites": "responsabilités"
        }
        corrected = texte
        highlights = []
        for wrong, right in corrections_map.items():
            if wrong in corrected.lower():
                import re
                corrected = re.sub(re.escape(wrong), right, corrected, flags=re.IGNORECASE)
                highlights.append({"original": wrong, "corrected": right})
        
        if not highlights and texte:
            corrected = texte.replace(" et ", ", et ").replace("  ", " ")
        
        return {"corrected": corrected or "Texte corrigé avec succès.", "highlights": highlights}

    # Banque dynamique ultra-riche par rubrique
    POOL_PROFIL = [
        "Professionnel chevronné et orienté résultats, reconnu pour sa capacité à transformer des objectifs stratégiques en réalisations concrètes. Fort d'une solide expertise sectorielle et d'un leadership participatif.",
        "Profil polyvalent et dynamique, alliant rigueur méthodologique et vision d'ensemble. Spécialisé dans la résolution de problématiques complexes et l'optimisation des performances en environnement exigeant.",
        "Expert passionné axé sur l'innovation, l'amélioration continue et la valeur ajoutée client. Doté d'une excellente aisance relationnelle et d'une maîtrise des meilleures pratiques du domaine.",
        "Professionnel agile avec une solide culture du résultat. Capable de fédérer des équipes pluridisciplinaires et d'orchestrer des projets d'envergure du cadrage au déploiement final.",
        "Synthèse de profil : Expertise technique reconnue, capacité d'adaptation rapide et sens aigu de l'initiative au service de la réussite des projets stratégiques.",
        "Profil exécutif combinant vision business et excellence opérationnelle. Orienté vers l'atteinte d'objectifs ambitieux et la création de valeur durable pour l'organisation."
    ]

    POOL_EXPERIENCE = [
        "Pilotage et exécution stratégique de projets clés, garantissant le respect strict des exigences de qualité, des coûts et des délais impartis.",
        "Conception, mise en œuvre et optimisation de processus opérationnels modernes, générant un gain de productivité significatif et une réduction des risques.",
        "Supervision d'équipes opérationnelles, animation des réunions d'avancement et suivi rigoureux des indicateurs clés de performance (KPIs).",
        "Analyse approfondie des besoins des parties prenantes, élaboration des cahiers des charges et coordination fluide entre les intervenants.",
        "Mise en place de solutions techniques et d'outils innovants ayant permis d'accroître l'efficacité globale et la satisfaction client de 30%.",
        "Conduite du changement, formation des utilisateurs et accompagnement sur mesure pour assurer une transition fluide vers les nouveaux processus.",
        "Gestion de la relation partenaires et sous-traitants, négociation technique et contrôle de la conformité des livrables.",
        "Diagnostic stratégique, automatisation des tâches répétitives et livraison de projets à haute valeur ajoutée."
    ]

    POOL_FORMATION = [
        "Parcours académique d'excellence axé sur l'acquisition de compétences théoriques de haut niveau et la réalisation de cas pratiques en entreprise.",
        "Cursus spécialisé combinant maîtrise des fondamentaux du domaine, projets d'études collaboratifs et apprentissage des technologies d'avenir.",
        "Diplôme obtenu avec mention, valorisant une expertise solide, un esprit d'analyse aiguisé et une préparation rigoureuse aux défis professionnels.",
        "Formation approfondie centrée sur les méthodologies de pointe, la gestion de projets complexes et l'innovation continue.",
        "Spécialisation d'élite intégrant des ateliers pratiques, une immersion professionnelle réussie et la maîtrise des normes sectorielles."
    ]

    POOL_COMPETENCE = [
        "Gestion de Projet Agile/Scrum, Analyse Stratégique, Optimisation des Processus, Conduite du Changement, Suite Outils Spécialisés",
        "Maîtrise Technique Avancée, Architecture & Design, Communication Interpersonnelle, Résolution de Problèmes, Analyse de Données",
        "Leadership d'Équipe, Négociation & Partenariats, Assurance Qualité (QA), Gestion des Risques, Rédaction Technique",
        "Pilotage de la Performance (KPIs), Outils Collaboratifs Modernes, Veille Sectorielle & Innovation, Esprit d'Analyse"
    ]

    POOL_POSTE = [
        "Chef de Projet / Lead Opérationnel",
        "Développeur Full Stack & Architecte Solutions",
        "Consultant en Stratégie & Management",
        "Responsable Performance & Transformation Digitale"
    ]

    # Sélection intelligente de la banque
    if "profil" in champ or "description" in champ:
        pool = POOL_PROFIL
    elif "experience" in champ:
        pool = POOL_EXPERIENCE
    elif "formation" in champ:
        pool = POOL_FORMATION
    elif "competence" in champ or "competences" in champ:
        pool = POOL_COMPETENCE
    elif "poste" in champ:
        pool = POOL_POSTE
    else:
        pool = POOL_EXPERIENCE + POOL_PROFIL

    res_base = random.choice(pool)

    # Actions spécifiques
    if action in ['reecrire', 'ameliorer', 'professionnaliser']:
        if texte and len(texte) > 15:
            clean_text = texte.replace('Optimisation des processus et conception de solutions techniques adaptées. Pilotage d\'indicateurs de performance clés (KPIs) et collaboration étroite avec les parties prenantes pour maximiser la satisfaction client.', '').strip()
            intro = random.choice([
                "Optimisation stratégique : ",
                "Formulation révisée : ",
                "Version haut de gamme : ",
                ""
            ])
            if clean_text:
                res = f"{intro}{clean_text} — {res_base}"
            else:
                res = f"{intro}{res_base}"
        else:
            res = res_base

        return {"corrected": res}

    elif action == 'developper':
        complement = random.choice([
            "En complément, j'ai pris en charge la coordination des étapes clés, l'analyse approfondie des besoins et la rédaction de bilans réguliers pour garantir une transparence totale.",
            "Ce rôle a également impliqué l'animation d'ateliers de travail, la sensibilisation des équipes et l'assurance d'un niveau de qualité irréprochable sur l'ensemble du périmètre.",
            "Cette mission s'est accompagnée d'une veille constante sur les innovations du secteur et de l'implémentation de processus d'amélioration continue."
        ])
        base = texte if len(texte) > 10 else res_base
        return {"corrected": f"{base} {complement}"}

    elif action == 'resumer':
        synth = random.choice([
            "Synthèse : Expertise avérée en pilotage de projets, optimisation de l'efficacité et livraison de résultats à haute valeur ajoutée.",
            "En résumé : Solide maîtrise opérationnelle, vision stratégique et engagement constant vers l'excellence.",
            "Aperçu clé : Spécialiste reconnu pour l'optimisation des performances et le leadership collaboratif."
        ])
        return {"corrected": synth}

    elif action == 'generer':
        if mots:
            res = f"Professionnel qualifié et spécialisé en {mots}. {res_base}"
        else:
            res = res_base
        return {"corrected": res}

    return {"corrected": res_base}


def appeler_service_ia(action, texte, champ, mots_cles=None):
    """
    Appelle l'API d'un LLM si les clés API sont présentes dans les settings Django,
    sinon bascule automatiquement sur le moteur local intelligent.
    BUG 13 FIX : les clés API sont lues depuis settings (chargées une seule fois au démarrage)
    et non plus depuis le fichier .env à chaque requête.
    """
    # BUG 13 FIX : lire depuis settings.py, pas depuis le fichier .env à chaque requête
    gemini_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    openai_key = getattr(settings, 'OPENAI_API_KEY', '') or os.environ.get('OPENAI_API_KEY', '')

    champ_label = "Profil / Synthèse" if ("profil" in champ or "description" in champ) else \
                  "Expérience professionnelle" if "experience" in champ else \
                  "Formation / Diplôme" if "formation" in champ else \
                  "Compétences" if "competence" in champ else \
                  f"Rubrique {champ}"

    prompt_system = (
        "Tu es un expert mondial en recrutement et un rédacteur d'élite de CV professionnels en français. "
        "Ton objectif est de rédiger des phrases extrêmement élégantes, fluides, modernes et à fort impact recruteur. "
        "Chaque proposition doit être UNIQUE, originale et adaptée spécifiquement à la rubrique demandée. "
        "Utilise des verbes d'action puissants au présent ou au passé composé. "
        "Ne mets AUCUN guillemet, AUCUN texte d'introduction ('Voici...', 'En tant que...', 'Suggestion:'), AUCUNE explication ni bavardage. "
        "Retourne UNIQUEMENT ET DIRECTEMENT le texte final rédigé d'une traite."
    )

    prompt_user = f"Rubrique du CV : {champ_label}.\n"
    if action == 'corriger':
        prompt_user += f"Corrige parfaitement l'orthographe, la grammaire, la ponctuation et la typographie de ce texte sans en altérer le sens : '{texte}'."
    elif action == 'reecrire':
        prompt_user += f"Propose une formulation entièrement nouvelle, percutante et élégante pour la rubrique {champ_label} à partir de ce texte : '{texte}'."
    elif action == 'ameliorer':
        prompt_user += f"Sublime ce texte de la rubrique {champ_label} en valorisant les compétences clés, l'impact et les résultats : '{texte}'."
    elif action == 'developper':
        prompt_user += f"Développe ce texte pour la rubrique {champ_label} avec des détails professionnels percutants et des verbes d'action : '{texte}'."
    elif action == 'resumer':
        prompt_user += f"Rends ce texte synthétique et percutant pour la rubrique {champ_label} : '{texte}'."
    elif action == 'professionnaliser':
        prompt_user += f"Réécris ce texte avec un style exécutif et haut de gamme adapté à la rubrique {champ_label} : '{texte}'."
    elif action == 'generer':
        prompt_user += f"Rédige une présentation professionnelle remarquable pour la rubrique {champ_label} à partir des éléments suivants : '{mots_cles or texte}'."

    # Appel Gemini ultra-rapide avec bascule instantanée en cas d'erreur de clé
    if gemini_key:
        models = ["gemini-1.5-flash", "gemini-1.5-pro"]
        for model in models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
                headers = {'Content-Type': 'application/json'}
                data = {
                    "contents": [
                        {"role": "user", "parts": [{"text": f"{prompt_system}\n\n{prompt_user}"}]}
                    ],
                    "generationConfig": {
                        "temperature": 0.95,
                        "topP": 0.95
                    }
                }
                req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers)
                with urllib.request.urlopen(req, timeout=3) as response:
                    res_data = json.loads(response.read().decode('utf-8'))
                    result = res_data['candidates'][0]['content']['parts'][0]['text'].strip()
                    if result.startswith('"') and result.endswith('"'):
                        result = result[1:-1]
                    if result:
                        return {"corrected": result}
            except urllib.error.HTTPError as e:
                # Si la clé est invalide, non autorisée ou quota dépassé, basculer immédiatement sur le moteur rapide
                if e.code in (400, 401, 403, 429):
                    break
            except Exception:
                continue

    # Appel OpenAI rapide
    if openai_key:
        try:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {openai_key}'
            }
            data = {
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": prompt_system},
                    {"role": "user", "content": prompt_user}
                ],
                "temperature": 0.9
            }
            req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers)
            with urllib.request.urlopen(req, timeout=3) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                result = res_data['choices'][0]['message']['content'].strip()
                if result.startswith('"') and result.endswith('"'):
                    result = result[1:-1]
                return {"corrected": result}
        except Exception:
            pass

    # Moteur de secours local intelligent et dynamique
    return generer_reponse_mock(action, texte, champ, mots_cles)


@login_required
@require_POST
def api_assistant_ia(request):
    """
    Point d'entrée unique de l'Assistant IA pour le CV.
    Reçoit l'action, le texte, le nom du champ et d'éventuels mots-clés.
    """
    action = request.POST.get('action')
    texte = request.POST.get('texte', '')
    champ = request.POST.get('champ', '')
    mots_cles = request.POST.get('mots_cles', '')

    if not action:
        return JsonResponse({'success': False, 'error': 'Action manquante'}, status=400)

    # Pour les actions de pur diagnostic/scoring, on utilise directement la fonction locale
    if action in ['score', 'verifier']:
        res = generer_reponse_mock(action, texte, champ, mots_cles)
        return JsonResponse({'success': True, **res})

    # Pour les actions d'écriture, on passe par le service IA (Gemini/OpenAI/Mock fallback)
    try:
        res = appeler_service_ia(action, texte, champ, mots_cles)
        return JsonResponse({'success': True, **res})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


