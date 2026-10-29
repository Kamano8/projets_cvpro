from django.db import models
from django.conf import settings


class CV(models.Model):
    """
    Modèle principal représentant un CV complet comme cv.fr
    """
    TITRE_CHOICES = [
        ('developpeur', 'Développeur'),
        ('designer', 'Designer'),
        ('Actionnaire', 'Actionnaire'),
        ('marketing', 'Marketing'),
        ('commercial', 'Commercial'),
        ('autre', 'Autre'),
    ]

    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('publie', 'Publié'),
        ('archive', 'Archivé'),
    ]

    # === UTILISATEUR ===
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cvs',
        verbose_name="Utilisateur"
    )

    # === INFORMATIONS GÉNÉRALES ===
    titre = models.CharField(max_length=200, verbose_name="Titre du CV")
    poste_recherche = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Poste recherché"
    )
    description = models.TextField(blank=True, verbose_name="Description personnelle / Résumé")

    # === INFORMATIONS PERSONNELLES (comme cv.fr) ===
    prenom = models.CharField(max_length=100, blank=True, verbose_name="Prénom")
    nom = models.CharField(max_length=100, blank=True, verbose_name="Nom")
    email = models.EmailField(blank=True, verbose_name="Email")
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    adresse = models.CharField(max_length=300, blank=True, verbose_name="Adresse")
    ville = models.CharField(max_length=100, blank=True, verbose_name="Ville")
    code_postal = models.CharField(max_length=20, blank=True, verbose_name="Code postal")
    pays = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    date_naissance = models.DateField(null=True, blank=True, verbose_name="Date de naissance")
    lieu_naissance = models.CharField(max_length=200, blank=True, verbose_name="Lieu de naissance")
    nationalite = models.CharField(max_length=100, blank=True, verbose_name="Nationalité")
    permis = models.CharField(max_length=200, blank=True, verbose_name="Permis de conduire")
    etat_civil = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ('celibataire', 'Célibataire'),
            ('marie', 'Marié(e)'),
            ('pacse', 'Pacsé(e)'),
            ('divorce', 'Divorcé(e)'),
            ('veuf', 'Veuf/Veuve'),
        ],
        verbose_name="État civil"
    )
    linkedin = models.URLField(blank=True, verbose_name="Profil LinkedIn")
    site_web = models.URLField(blank=True, verbose_name="Site web / Portfolio")

    # === PHOTO ===
    photo = models.ImageField(
        upload_to='cv_photos/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Photo de profil"
    )

    # === APPARENCE ===
    template = models.ForeignKey(
        'templates_cv.TemplateCV',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cvs',
        verbose_name="Template utilisé"
    )
    couleur_principale = models.CharField(
        max_length=7,
        default='#2563eb',
        verbose_name="Couleur principale"
    )
    couleur_secondaire = models.CharField(
        max_length=7,
        default='#1e40af',
        verbose_name="Couleur secondaire"
    )
    couleur_entete = models.CharField(
        max_length=7,
        default='#1a1a2e',
        verbose_name="Couleur d'en-tête/bandeau"
    )
    police = models.CharField(
        max_length=50,
        default='Arial',
        verbose_name="Police d'écriture"
    )
    taille_police = models.PositiveIntegerField(default=11, verbose_name="Taille de police (pt)")
    espacement_ligne = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=1.25,
        verbose_name="Hauteur de ligne"
    )
    espacement_paragraphes = models.PositiveIntegerField(default=10, verbose_name="Espacement paragraphes (px)")
    espacement_sections = models.PositiveIntegerField(default=15, verbose_name="Espacement sections (px)")
    marges = models.PositiveIntegerField(default=20, verbose_name="Marges (mm)")
    forme_photo = models.CharField(
        max_length=20,
        default='circle',
        choices=[
            ('circle', 'Cercle'),
            ('rounded', 'Arrondi'),
            ('square', 'Carré'),
        ],
        blank=True,
        verbose_name="Forme de la photo"
    )

    # === STATUT ET OPTIONS ===
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='brouillon',
        verbose_name="Statut"
    )
    est_premium = models.BooleanField(default=False, verbose_name="CV premium")
    est_public = models.BooleanField(default=False, verbose_name="CV public")
    langue = models.CharField(
        max_length=10,
        default='fr',
        choices=[
            ('fr', 'Français'),
            ('en', 'Anglais'),
        ],
        verbose_name="Langue du CV"
    )

    # === MÉTADONNÉES ===
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_modification = models.DateTimeField(auto_now=True, verbose_name="Date de modification")
    date_derniere_ouverture = models.DateTimeField(null=True, blank=True, verbose_name="Dernière ouverture")
    nombre_vues = models.PositiveIntegerField(default=0, verbose_name="Nombre de vues")
    nombre_telechargements = models.PositiveIntegerField(default=0, verbose_name="Nombre de téléchargements")

    class Meta:
        verbose_name = "CV"
        verbose_name_plural = "CVs"
        ordering = ['-date_modification']

    def __str__(self):
        return f"{self.titre} - {self.utilisateur.username}"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}".strip() or self.utilisateur.get_full_name() or self.utilisateur.username

    @property
    def age(self):
        from datetime import date
        if self.date_naissance:
            today = date.today()
            return today.year - self.date_naissance.year - (
                (today.month, today.day) < (self.date_naissance.month, self.date_naissance.day)
            )
        return None

    def incrementer_vues(self):
        self.nombre_vues += 1
        self.save(update_fields=['nombre_vues'])

    def incrementer_telechargements(self):
        self.nombre_telechargements += 1
        self.save(update_fields=['nombre_telechargements'])


class Section(models.Model):
    """
    Section d'un CV (Expérience, Formation, Compétences, Langues, etc.)
    """
    TYPE_CHOICES = [
        ('experience', 'Expérience professionnelle'),
        ('formation', 'Formation'),
        ('competence', 'Compétences'),
        ('langue', 'Langues'),
        ('interet', 'Centres d\'intérêt'),
        ('projet', 'Projets'),
        ('certification', 'Certifications'),
        ('publication', 'Publications'),
        ('benevolat', 'Bénévolat'),
        ('recommandation', 'Recommandations'),
        ('realisation', 'Réalisations'),
        ('personnalise', 'Section personnalisée'),
    ]

    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='sections',
        verbose_name="CV"
    )
    type_section = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        verbose_name="Type de section"
    )
    titre = models.CharField(max_length=100, verbose_name="Titre de la section")
    titre_personnalise = models.CharField(max_length=100, blank=True, verbose_name="Titre personnalisé")
    description = models.TextField(blank=True, verbose_name="Description de la section")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    est_visible = models.BooleanField(default=True, verbose_name="Visible")

    class Meta:
        verbose_name = "Section"
        verbose_name_plural = "Sections"
        ordering = ['ordre', 'id']

    def __str__(self):
        return f"{self.titre} ({self.cv.titre})"

    @property
    def titre_affiche(self):
        return self.titre_personnalise or self.titre


class ElementSection(models.Model):
    """
    Élément d'une section (une expérience, une formation, une compétence, etc.)
    """
    NIVEAU_CHOICES = [
        ('debutant', 'Débutant'),
        ('intermediaire', 'Intermédiaire'),
        ('avance', 'Avancé'),
        ('expert', 'Expert'),
        ('maitrise', 'Maîtrise complète'),
    ]

    section = models.ForeignKey(
        Section,
        on_delete=models.CASCADE,
        related_name='elements',
        verbose_name="Section"
    )

    # === INFORMATIONS DE BASE ===
    titre = models.CharField(max_length=200, verbose_name="Titre")
    sous_titre = models.CharField(max_length=200, blank=True, verbose_name="Sous-titre / Entreprise / École")
    description = models.TextField(blank=True, verbose_name="Description / Missions / Réalisations")

    # === DATES ===
    date_debut = models.DateField(null=True, blank=True, verbose_name="Date de début")
    date_fin = models.DateField(null=True, blank=True, verbose_name="Date de fin")
    est_en_cours = models.BooleanField(default=False, verbose_name="En cours")
    mois_debut = models.PositiveIntegerField(null=True, blank=True, verbose_name="Mois de début")
    annee_debut = models.PositiveIntegerField(null=True, blank=True, verbose_name="Année de début")
    mois_fin = models.PositiveIntegerField(null=True, blank=True, verbose_name="Mois de fin")
    annee_fin = models.PositiveIntegerField(null=True, blank=True, verbose_name="Année de fin")

    # === LIEU ET CONTACT ===
    lieu = models.CharField(max_length=200, blank=True, verbose_name="Lieu / Ville")
    pays = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    site_web = models.URLField(blank=True, verbose_name="Site web")

    # === NIVEAU (pour compétences et langues) ===
    niveau = models.CharField(
        max_length=20,
        choices=NIVEAU_CHOICES,
        blank=True,
        verbose_name="Niveau"
    )
    pourcentage = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Pourcentage de maîtrise (0-100)"
    )

    # === OPTIONS ===
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    est_visible = models.BooleanField(default=True, verbose_name="Visible")

    class Meta:
        verbose_name = "Élément de section"
        verbose_name_plural = "Éléments de section"
        ordering = ['ordre', '-date_debut', '-annee_debut']

    def __str__(self):
        return f"{self.titre} - {self.section.titre}"

    @property
    def periode_affiche(self):
        """Retourne la période formatée"""
        if self.est_en_cours:
            if self.date_debut:
                return f"{self.date_debut.strftime('%m/%Y')} - Présent"
            elif self.mois_debut and self.annee_debut:
                return f"{self.mois_debut:02d}/{self.annee_debut} - Présent"
            return "En cours"

        if self.date_debut and self.date_fin:
            return f"{self.date_debut.strftime('%m/%Y')} - {self.date_fin.strftime('%m/%Y')}"
        elif self.mois_debut and self.annee_debut and self.mois_fin and self.annee_fin:
            return f"{self.mois_debut:02d}/{self.annee_debut} - {self.mois_fin:02d}/{self.annee_fin}"
        elif self.annee_debut and self.annee_fin:
            return f"{self.annee_debut} - {self.annee_fin}"
        elif self.annee_debut:
            return str(self.annee_debut)
        return ""


class Competence(models.Model):
    """
    Compétences spécifiques avec niveau (alternative à ElementSection pour compétences)
    """
    CATEGORIE_CHOICES = [
        ('technique', 'Technique'),
        ('logiciel', 'Logiciel / Outil'),
        ('langue', 'Langue'),
        ('soft_skill', 'Soft Skill'),
        ('certification', 'Certification'),
        ('autre', 'Autre'),
    ]

    NIVEAU_CHOICES = [
        ('1', 'Débutant'),
        ('2', 'Intermédiaire'),
        ('3', 'Avancé'),
        ('4', 'Expert'),
        ('5', 'Maîtrise'),
    ]

    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='competences',
        verbose_name="CV"
    )
    nom = models.CharField(max_length=100, verbose_name="Compétence")
    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIE_CHOICES,
        default='technique',
        verbose_name="Catégorie"
    )
    niveau = models.CharField(
        max_length=10,
        choices=NIVEAU_CHOICES,
        blank=True,
        verbose_name="Niveau"
    )
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")

    class Meta:
        verbose_name = "Compétence"
        verbose_name_plural = "Compétences"
        ordering = ['categorie', 'ordre', 'nom']

    def __str__(self):
        return f"{self.nom} ({self.categorie})"


class Langue(models.Model):
    """
    Langues maîtrisées
    """
    NIVEAU_CHOICES = [
        ('A1', 'A1 - Débutant'),
        ('A2', 'A2 - Élémentaire'),
        ('B1', 'B1 - Intermédiaire'),
        ('B2', 'B2 - Avancé'),
        ('C1', 'C1 - Autonome'),
        ('C2', 'C2 - Maîtrise'),
        ('natif', 'Langue maternelle'),
    ]

    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='langues',
        verbose_name="CV"
    )
    nom = models.CharField(max_length=100, verbose_name="Langue")
    niveau = models.CharField(
        max_length=10,
        choices=NIVEAU_CHOICES,
        verbose_name="Niveau"
    )
    certificat = models.CharField(max_length=200, blank=True, verbose_name="Certificat / Diplôme")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")

    class Meta:
        verbose_name = "Langue"
        verbose_name_plural = "Langues"
        ordering = ['ordre', 'nom']

    def __str__(self):
        return f"{self.nom} - {self.niveau}"


class Hobbie(models.Model):
    """
    Centres d'intérêt et hobbies
    """
    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='hobbies',
        verbose_name="CV"
    )
    nom = models.CharField(max_length=100, verbose_name="Hobby / Centre d'intérêt")
    icone = models.CharField(max_length=50, blank=True, verbose_name="Icône (emoji)")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")

    class Meta:
        verbose_name = "Hobby"
        verbose_name_plural = "Hobbies"
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom


class SocialLink(models.Model):
    """
    Liens sociaux et professionnels
    """
    PLATEFORME_CHOICES = [
        ('linkedin', 'LinkedIn'),
        ('github', 'GitHub'),
        ('twitter', 'Twitter / X'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('youtube', 'YouTube'),
        ('portfolio', 'Portfolio'),
        ('behance', 'Behance'),
        ('dribbble', 'Dribbble'),
        ('autre', 'Autre'),
    ]

    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='social_links',
        verbose_name="CV"
    )
    plateforme = models.CharField(
        max_length=20,
        choices=PLATEFORME_CHOICES,
        verbose_name="Plateforme"
    )
    url = models.URLField(verbose_name="URL")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")

    class Meta:
        verbose_name = "Lien social"
        verbose_name_plural = "Liens sociaux"
        ordering = ['ordre', 'plateforme']

    def __str__(self):
        return f"{self.plateforme} - {self.cv.titre}"


class CVTelechargement(models.Model):
    """
    Historique des téléchargements PDF
    """
    FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('docx', 'Word (DOCX)'),
        ('txt', 'Texte (TXT)'),
    ]

    cv = models.ForeignKey(
        CV,
        on_delete=models.CASCADE,
        related_name='telechargements',
        verbose_name="CV"
    )
    format = models.CharField(
        max_length=10,
        choices=FORMAT_CHOICES,
        default='pdf',
        verbose_name="Format"
    )
    ip_adresse = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")
    date_telechargement = models.DateTimeField(auto_now_add=True, verbose_name="Date de téléchargement")

    class Meta:
        verbose_name = "Téléchargement"
        verbose_name_plural = "Téléchargements"
        ordering = ['-date_telechargement']

    def __str__(self):
        return f"{self.cv.titre} - {self.format} - {self.date_telechargement}"