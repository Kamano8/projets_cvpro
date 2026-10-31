"""
Service CV — CVPro
==================
Centralise la logique métier liée aux CVs :
- Création d'un CV avec sections par défaut
- Duplication d'un CV
- Calcul du score de complétion

Extrait depuis cv/views.py pour respecter la séparation des responsabilités.
"""

from cv.models import CV, Section, Competence, Langue, Hobbie, SocialLink
from templates_cv.models import TemplateCV


# Sections créées automatiquement lors de la création d'un nouveau CV
SECTIONS_DEFAUT = [
    ('experience', 'Expériences professionnelles'),
    ('formation', 'Formation'),
    ('competence', 'Compétences'),
    ('langue', 'Langues'),
    ('interet', "Centres d'intérêt"),
]


def creer_cv_pour_utilisateur(utilisateur, titre: str = 'CV sans titre') -> CV:
    """
    Crée un nouveau CV pour un utilisateur avec les sections par défaut.

    Pré-remplit prénom, nom et email depuis le profil utilisateur.
    Retourne l'instance CV créée.
    """
    template = TemplateCV.objects.filter(slug='moderne_aurora', est_actif=True).first() or TemplateCV.objects.filter(est_actif=True).first()

    cv = CV.objects.create(
        utilisateur=utilisateur,
        titre=titre,
        template=template,
        prenom=utilisateur.first_name or '',
        nom=utilisateur.last_name or '',
        email=utilisateur.email or '',
    )

    for ordre, (type_sec, titre_sec) in enumerate(SECTIONS_DEFAUT):
        Section.objects.create(
            cv=cv,
            type_section=type_sec,
            titre=titre_sec,
            ordre=ordre,
        )

    return cv


def dupliquer_cv(cv_original: CV, utilisateur) -> CV:
    """
    Duplique un CV existant (sections, compétences, langues, hobbies, liens sociaux).
    Retourne la copie du CV.
    """
    nouveau_cv = CV.objects.create(
        utilisateur=utilisateur,
        titre=f"Copie de {cv_original.titre}",
        poste_recherche=cv_original.poste_recherche,
        description=cv_original.description,
        prenom=cv_original.prenom,
        nom=cv_original.nom,
        email=cv_original.email,
        telephone=cv_original.telephone,
        adresse=cv_original.adresse,
        ville=cv_original.ville,
        code_postal=cv_original.code_postal,
        pays=cv_original.pays,
        linkedin=cv_original.linkedin,
        site_web=cv_original.site_web,
        couleur_principale=cv_original.couleur_principale,
        couleur_secondaire=cv_original.couleur_secondaire,
        police=cv_original.police,
        taille_police=cv_original.taille_police,
        template=cv_original.template,
        statut='brouillon',
    )

    # Dupliquer les sections et leurs éléments
    for section in cv_original.sections.all().prefetch_related('elements'):
        nouvelle_section = Section.objects.create(
            cv=nouveau_cv,
            type_section=section.type_section,
            titre=section.titre,
            ordre=section.ordre,
            est_visible=section.est_visible,
        )
        for element in section.elements.all():
            from cv.models import ElementSection
            ElementSection.objects.create(
                section=nouvelle_section,
                titre=element.titre,
                sous_titre=element.sous_titre,
                description=element.description,
                date_debut=element.date_debut,
                date_fin=element.date_fin,
                est_en_cours=element.est_en_cours,
                lieu=element.lieu,
                niveau=element.niveau,
                pourcentage=element.pourcentage,
                ordre=element.ordre,
            )

    # Dupliquer compétences
    for competence in cv_original.competences.all():
        Competence.objects.create(
            cv=nouveau_cv,
            nom=competence.nom,
            categorie=competence.categorie,
            niveau=competence.niveau,
            ordre=competence.ordre,
        )

    # Dupliquer langues
    for langue in cv_original.langues.all():
        Langue.objects.create(
            cv=nouveau_cv,
            nom=langue.nom,
            niveau=langue.niveau,
            certificat=langue.certificat,
            ordre=langue.ordre,
        )

    # Dupliquer hobbies
    for hobbie in cv_original.hobbies.all():
        Hobbie.objects.create(
            cv=nouveau_cv,
            nom=hobbie.nom,
            icone=hobbie.icone,
            ordre=hobbie.ordre,
        )

    # Dupliquer liens sociaux
    for social in cv_original.social_links.all():
        SocialLink.objects.create(
            cv=nouveau_cv,
            plateforme=social.plateforme,
            url=social.url,
            ordre=social.ordre,
        )

    return nouveau_cv


def calculer_score_completion(cv: CV) -> dict:
    """
    Calcule le score de complétion d'un CV (0 à 100) et retourne les détails
    par section pour aider l'utilisateur à compléter son profil.
    """
    score = 0
    details = {}

    # Informations personnelles (30 points)
    champs_perso = {
        'prenom': 5, 'nom': 5, 'email': 5, 'telephone': 5,
        'description': 5, 'poste_recherche': 5,
    }
    score_perso = 0
    for champ, points in champs_perso.items():
        if getattr(cv, champ, ''):
            score_perso += points
    details['informations_personnelles'] = {'score': score_perso, 'max': 30}
    score += score_perso

    # Sections (40 points)
    nb_sections_remplies = cv.sections.prefetch_related('elements').filter(
        elements__isnull=False
    ).distinct().count()
    score_sections = min(40, nb_sections_remplies * 8)
    details['sections'] = {'score': score_sections, 'max': 40, 'nb': nb_sections_remplies}
    score += score_sections

    # Compétences (15 points)
    nb_competences = cv.competences.count()
    score_comp = min(15, nb_competences * 3)
    details['competences'] = {'score': score_comp, 'max': 15, 'nb': nb_competences}
    score += score_comp

    # Langues (10 points)
    nb_langues = cv.langues.count()
    score_langues = min(10, nb_langues * 5)
    details['langues'] = {'score': score_langues, 'max': 10, 'nb': nb_langues}
    score += score_langues

    # Photo (5 points)
    score_photo = 5 if cv.photo else 0
    details['photo'] = {'score': score_photo, 'max': 5}
    score += score_photo

    return {
        'score': min(100, score),
        'details': details,
    }
