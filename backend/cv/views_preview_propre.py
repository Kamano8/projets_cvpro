@login_required
def preview_template(request, slug):
    """
    Génère une miniature du template avec des données de démo.
    """
    from .models import CV, Section, ElementSection

    template_obj = get_object_or_404(TemplateCV, slug=slug, est_actif=True)

    # Créer un CV temporaire en mémoire (sans le sauvegarder en base)
    cv = CV(
        titre='CV Démo',
        prenom='Jean',
        nom='Dupont',
        poste_recherche='Développeur Web',
        email='jean.dupont@email.com',
        telephone='06 12 34 56 78',
        adresse='12 Rue de Paris',
        ville='Paris',
        code_postal='75001',
        pays='France',
        description='Passionné par le développement web avec 5 ans d\'expérience...',
        couleur_principale=template_obj.couleur_defaut or '#2563eb',
        couleur_secondaire='#1e40af',
        police='Arial',
        taille_police=11,
        espacement_ligne=1.25,
        espacement_paragraphes=10,
        espacement_sections=15,
        marges=20,
    )
    cv.id = 0  # Évite les conflits avec des vrais IDs

    # Créer des sections temporaires
    sections_data = [
        ('Expériences professionnelles', 'experience', [
            ('Développeur Full Stack', 'TechCorp', 'Développement d\'applications web avec Django et React.', '2020-01-01', None, True, 'Paris'),
            ('Développeur Web Junior', 'StartUpXYZ', 'Création de sites vitrines et e-commerce.', '2018-06-01', '2019-12-31', False, 'Lyon'),
        ]),
        ('Formation', 'formation', [
            ('Master Informatique', 'Université de Paris', 'Spécialisation en développement web et IA.', '2016-09-01', '2018-06-30', False, 'Paris'),
        ]),
        ('Compétences', 'competence', []),
        ('Langues', 'langue', []),
    ]

    sections = []
    for i, (titre, type_sec, elements_data) in enumerate(sections_data):
        section = Section(
            id=i,
            cv=cv,
            type_section=type_sec,
            titre=titre,
            ordre=i,
        )
        section.elements = []
        for j, (titre_el, sous_titre, desc, date_deb, date_fin, en_cours, lieu) in enumerate(elements_data):
            element = ElementSection(
                id=j,
                section=section,
                titre=titre_el,
                sous_titre=sous_titre,
                description=desc,
                date_debut=date_deb,
                date_fin=date_fin,
                est_en_cours=en_cours,
                lieu=lieu,
                ordre=j,
            )
            section.elements.append(element)
        sections.append(section)

    context = {
        'cv': cv,
        'sections': sections,
        'competences': [],
        'langues': [],
        'hobbies': [],
        'social_links': [],
        'couleur': cv.couleur_principale,
        'police': cv.police,
    }

    return render(request, template_obj.fichier_template, context)
