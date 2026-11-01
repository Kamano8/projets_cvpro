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


def initialiser_donnees_cv_defaut(cv, utilisateur=None):
    """
    Pré-remplit un CV avec un profil complet, convaincant et prêt à l'emploi.
    Utilise les données réelles et professionnelles de Tamba Amadou Kamano.
    """
    from datetime import date
    from cv.models import ElementSection

    u = utilisateur or cv.utilisateur
    cv.prenom = cv.prenom or getattr(u, 'first_name', '') or 'Tamba Amadou'
    cv.nom = cv.nom or getattr(u, 'last_name', '') or 'Kamano'
    if not cv.titre or cv.titre == 'CV sans titre':
        cv.titre = f"CV Développeur Backend - {cv.prenom} {cv.nom}"
    cv.poste_recherche = cv.poste_recherche or 'Développeur Backend'
    cv.date_naissance = cv.date_naissance or date(2003, 11, 27)
    cv.ville = cv.ville or 'Conakry'
    cv.pays = cv.pays or 'Guinée'
    cv.adresse = cv.adresse or 'Conakry, Guinée'
    cv.linkedin = cv.linkedin or 'https://linkedin.com/in/tamba-amadou-kamano'
    cv.site_web = cv.site_web or 'https://github.com/kamano8'
    cv.email = cv.email or getattr(u, 'email', '') or 'amadoukamano224@gmail.com'
    cv.telephone = cv.telephone or getattr(u, 'telephone', '') or '+224 623 06 55 02'
    cv.description = cv.description or (
        "Développeur backend de 22 ans, spécialisé en Python et Django. "
        "Je conçois des applications web complètes, de la base de données à l’interface, "
        "avec un goût pour l’automatisation et les projets qui relient le software au matériel (IoT). "
        "Rigoureux et autonome, je cherche un stage ou un premier poste pour mettre mes compétences "
        "au service d’une équipe technique."
    )
    if not cv.photo:
        cv.photo = 'cv_photos/defaults/images-3.jpg'
    cv.save()

    # Expériences professionnelles et projets
    s_exp, _ = Section.objects.get_or_create(cv=cv, type_section='experience', defaults={'titre': 'Expériences et projets', 'ordre': 1})
    if not s_exp.elements.exists():
        ElementSection.objects.create(
            section=s_exp,
            titre='ValoraPro, plateforme web de génération de CV et de certificats',
            sous_titre='Concepteur et développeur (Django)',
            annee_debut=2026, annee_fin=2026, est_en_cours=True,
            lieu='Conakry, Guinée',
            description="• Éditeur de CV en temps réel avec modèles, personnalisation des couleurs, polices et marges, et export PDF.\n• Module de certificats : génération en masse à partir d’un fichier Excel, avec QR code de vérification et envoi par email.\n• Mise en place d’un système de thèmes clair et sombre et d’un design cohérent sur toute la plateforme.",
            ordre=1
        )
        ElementSection.objects.create(
            section=s_exp,
            titre='N’MA SIM, borne self-service de distribution de cartes SIM (Orange Summer Challenge 2026)',
            sous_titre='Développeur et concepteur du prototype',
            annee_debut=2026, annee_fin=2026,
            lieu='Conakry, Guinée',
            description="• Développement du site (front-end et back-end), hébergé sur Vercel et affiché en mode kiosque sur l’écran de la borne.\n• Architecture IoT : ESP32 pour les composants (servomoteur, capteurs) et Raspberry Pi pour l’interface.\n• Réalisation d’un prototype du mécanisme de distribution des cartes avec servomoteur, dans un boîtier en bois.",
            ordre=2
        )

    # Formation académique
    s_form, _ = Section.objects.get_or_create(cv=cv, type_section='formation', defaults={'titre': 'Formation', 'ordre': 2})
    if not s_form.elements.exists():
        ElementSection.objects.create(
            section=s_form,
            titre='Formation en développement logiciel : Python, Django et Java',
            sous_titre='Institut Supérieur de Technologie',
            annee_debut=2024, annee_fin=2026,
            lieu='Guinée',
            description="Approfondissement en algorithmique, POO, architecture logicielle, bases de données SQL et développement d'applications web et IoT.",
            ordre=1
        )
        ElementSection.objects.create(
            section=s_form,
            titre='Baccalauréat Sciences Mathématiques',
            sous_titre='Lycée d’Excellence',
            annee_debut=2023, annee_fin=2023,
            lieu='Guinée',
            description="Diplôme de fin d’études secondaires avec mention, parcours scientifique axé sur les mathématiques et la physique.",
            ordre=2
        )

    # Projets
    s_proj, _ = Section.objects.get_or_create(cv=cv, type_section='projet', defaults={'titre': 'Projets phares', 'ordre': 3})
    if not s_proj.elements.exists():
        ElementSection.objects.create(
            section=s_proj,
            titre='Générateur de CV Pro & Certificats Numériques',
            sous_titre='Django / Python / SQLite / PDF Vectoriel',
            annee_debut=2026, annee_fin=2026,
            description="Solution complète intégrant un éditeur en direct, un carrousel de modèles A4, un assistant IA et un moteur de conversion PDF haute fidélité.",
            ordre=1
        )
        ElementSection.objects.create(
            section=s_proj,
            titre='Borne Distributrice Connectée N’MA SIM',
            sous_titre='Microcontrôleur ESP32 / Raspberry Pi / API REST',
            annee_debut=2026, annee_fin=2026,
            description="Automatisation complète de distribution physique de SIM avec interface tactile et contrôle matériel sécurisé.",
            ordre=2
        )

    # Compétences
    if not cv.competences.exists():
        comps = [
            ('Python', '4'),
            ('Django', '4'),
            ('Java', '3'),
            ('SQL, SQLite et MySQL', '3'),
            ('REST API', '3'),
            ('Git et GitHub', '3'),
            ('HTML, CSS et JavaScript', '3'),
            ('IoT : ESP32 et Raspberry Pi', '3'),
        ]
        for i, (nom, niveau) in enumerate(comps):
            Competence.objects.create(cv=cv, nom=nom, niveau=niveau, categorie='technique', ordre=i+1)

    # Langues
    if not cv.langues.exists():
        Langue.objects.create(cv=cv, nom='Français', niveau='natif', certificat='Langue maternelle / Courant', ordre=1)
        Langue.objects.create(cv=cv, nom='Anglais', niveau='B2', certificat='Intermédiaire / Technique', ordre=2)

    # Hobbies
    if not cv.hobbies.exists():
        hobbies_data = [
            ('Programmation et développement web', '💻'),
            ('Électronique embarquée (ESP32, Raspberry Pi)', '⚡'),
            ('Intelligence artificielle', '🤖'),
            ('Concours d’innovation technologique', '🏆'),
        ]
        for i, (nom, icone) in enumerate(hobbies_data):
            Hobbie.objects.create(cv=cv, nom=nom, icone=icone, ordre=i+1)


def creer_cv_pour_utilisateur(utilisateur, titre: str = 'CV sans titre') -> CV:
    """
    Crée un nouveau CV vierge pour un utilisateur avec les sections par défaut vides.
    """
    template = TemplateCV.objects.filter(slug='moderne_aurora', est_actif=True).first() or TemplateCV.objects.filter(est_actif=True).first()

    cv = CV.objects.create(
        utilisateur=utilisateur,
        titre=titre,
        template=template,
        prenom=getattr(utilisateur, 'first_name', '') or '',
        nom=getattr(utilisateur, 'last_name', '') or '',
        email=getattr(utilisateur, 'email', '') or '',
        telephone=getattr(utilisateur, 'telephone', '') or '',
        poste_recherche='',
        description='',
        ville=getattr(utilisateur, 'ville', '') or '',
        pays=getattr(utilisateur, 'pays', '') or '',
        adresse=getattr(utilisateur, 'adresse', '') or '',
    )

    for ordre, (type_sec, titre_sec) in enumerate(SECTIONS_DEFAUT, 1):
        Section.objects.create(cv=cv, type_section=type_sec, titre=titre_sec, ordre=ordre)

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
