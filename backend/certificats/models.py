import uuid
from django.db import models, transaction
from django.db.models import F
from django.conf import settings
from django.utils import timezone


class Formation(models.Model):
    formateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='formations',
        verbose_name="Formateur"
    )
    nom = models.CharField(max_length=255, verbose_name="Nom de la formation")
    organisme = models.CharField(max_length=255, blank=True, default='', verbose_name="Organisme / formateur")
    date_session = models.DateField(null=True, blank=True, verbose_name="Date de session")
    date_delivrance = models.DateField(null=True, blank=True, verbose_name="Date de délivrance")
    duree = models.CharField(max_length=100, blank=True, default='', verbose_name="Durée de la formation")
    date_debut = models.DateField(null=True, blank=True, verbose_name="Date de début de session")
    date_fin = models.DateField(null=True, blank=True, verbose_name="Date de fin de session")
    programme = models.TextField(blank=True, default='', verbose_name="Programme / modules suivis")
    mention_defaut = models.CharField(max_length=100, blank=True, default='', verbose_name="Mention par défaut")
    prefixe_numero = models.CharField(max_length=10, default='VP', verbose_name="Préfixe du numéro de certificat")
    compteur_certificats = models.PositiveIntegerField(default=0, verbose_name="Compteur séquentiel de certificats")
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Formation"
        verbose_name_plural = "Formations"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.nom}"


class DiplomeTemplate(models.Model):
    """
    Template de design d'un diplôme — même structure de données que CV
    pour réutiliser le même code d'édition.
    """
    MODE_CHOICES = [
        ('predefini', 'Modèle prédéfini (HTML)'),
        ('personnalise', 'Design personnalisé (Image de fond)'),
    ]

    MODELE_CHOICES = [
        ('classique', 'Classique'),
        ('elegant', 'Élégant'),
        ('moderne', 'Moderne'),
        ('prestige', 'Prestige'),
    ]

    formation = models.OneToOneField(
        Formation,
        on_delete=models.CASCADE,
        related_name='template_diplome'
    )
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='predefini')
    nom_modele_html = models.CharField(
        max_length=100,
        choices=MODELE_CHOICES,
        default='classique',
        verbose_name="Modèle de design"
    )

    # Image de fond (mode personnalisé)
    fichier_fond = models.FileField(
        upload_to='certificats/fonds/',
        null=True, blank=True,
        verbose_name="Image de fond (JPG/PNG)"
    )
    champs_position = models.JSONField(
        default=dict, blank=True,
        verbose_name="Position des champs (JSON)"
    )

    # === IMAGES AJOUTÉES ===
    logo_organisation = models.ImageField(
        upload_to='certificats/logos/',
        null=True, blank=True,
        verbose_name="Logo de l'organisation (PNG/JPG)"
    )
    signature_formateur = models.ImageField(
        upload_to='certificats/signatures/',
        null=True, blank=True,
        verbose_name="Signature (PNG transparent recommandé)"
    )
    cachet_organisme = models.ImageField(
        upload_to='certificats/cachets/',
        null=True, blank=True,
        verbose_name="Cachet / tampon de l'organisme"
    )

    # === CONTENU TEXTUEL DU CERTIFICAT ===
    titre_principal = models.CharField(
        max_length=200,
        default="CERTIFICAT DE RÉUSSITE",
        verbose_name="Titre principal"
    )
    texte_intro = models.CharField(
        max_length=300,
        default="Ce certificat est fièrement décerné à",
        verbose_name="Texte d'introduction"
    )
    texte_felicitations = models.TextField(
        blank=True,
        default="Pour avoir complété avec succès et distinction la formation",
        verbose_name="Texte de félicitations"
    )
    mention_formateur = models.CharField(
        max_length=200,
        blank=True,
        default="Formateur",
        verbose_name="Titre du formateur"
    )
    mention_bas_de_page = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Mention bas de page / légale"
    )
    afficher_duree = models.BooleanField(default=True, verbose_name="Inclure la durée")
    afficher_dates_session = models.BooleanField(default=True, verbose_name="Inclure les dates de session")
    afficher_cachet = models.BooleanField(default=True, verbose_name="Inclure le cachet")
    afficher_logo = models.BooleanField(default=True, verbose_name="Inclure le logo")
    afficher_numero_certificat = models.BooleanField(default=True, verbose_name="Inclure le numéro de certificat")
    afficher_note = models.BooleanField(default=False, verbose_name="Ajouter la note / score")
    afficher_mention = models.BooleanField(default=False, verbose_name="Ajouter la mention")
    afficher_date_naissance = models.BooleanField(default=False, verbose_name="Ajouter la date de naissance")
    afficher_programme = models.BooleanField(default=False, verbose_name="Ajouter le programme")
    afficher_qrcode = models.BooleanField(default=True, verbose_name="Afficher QR Code")

    # === EMAIL PERSONNALISÉ ===
    sujet_email = models.CharField(
        max_length=200,
        default="Votre certificat de formation",
        verbose_name="Sujet de l'email"
    )
    corps_email = models.TextField(
        default="Bonjour {prenom},\n\nVeuillez trouver ci-joint votre certificat de formation {formation}.\n\nCordialement.",
        verbose_name="Corps de l'email (utilisez {prenom}, {nom}, {formation})"
    )

    # === FILIGRANE ===
    filigrane_texte = models.CharField(
        max_length=100, blank=True, default='',
        verbose_name="Filigrane (texte)"
    )
    filigrane_image = models.ImageField(
        upload_to='certificats/filigranes/',
        null=True, blank=True,
        verbose_name="Filigrane (image)"
    )

    # === STYLE (miroir des champs CV) ===
    couleur_principale = models.CharField(
        max_length=7, default='#2563eb',
        verbose_name="Couleur principale (bordures, accents)"
    )
    couleur_secondaire = models.CharField(
        max_length=7, default='#1e40af',
        verbose_name="Couleur secondaire"
    )
    couleur_entete = models.CharField(
        max_length=7, default='#1a1a2e',
        verbose_name="Couleur de l'en-tête/bandeau"
    )
    couleur_fond = models.CharField(
        max_length=7, default='#ffffff',
        verbose_name="Couleur de fond du certificat"
    )
    police = models.CharField(
        max_length=50, default='Inter',
        verbose_name="Police d'écriture"
    )
    taille_police = models.PositiveIntegerField(
        default=11, verbose_name="Taille de police (pt)"
    )
    espacement_ligne = models.DecimalField(
        max_digits=3, decimal_places=2, default=1.50,
        verbose_name="Hauteur de ligne"
    )
    marges = models.PositiveIntegerField(default=20, verbose_name="Marges (mm)")

    def __str__(self):
        return f"Template pour {self.formation.nom}"


class Diplome(models.Model):
    """Un diplôme généré pour un étudiant spécifique."""
    formation = models.ForeignKey(
        Formation,
        on_delete=models.CASCADE,
        related_name='diplomes'
    )
    etudiant_prenom = models.CharField(max_length=100)
    etudiant_nom = models.CharField(max_length=100)
    etudiant_email = models.EmailField()
    # Données dynamiques supplémentaires (durée, note, etc.)
    donnees = models.JSONField(default=dict, blank=True, verbose_name="Données dynamiques")
    fichier_pdf = models.FileField(
        upload_to='certificats/pdf/',
        null=True, blank=True
    )
    email_envoye = models.BooleanField(default=False, verbose_name="Email envoyé")
    email_erreur = models.CharField(max_length=500, blank=True, default='', verbose_name="Erreur d'envoi email")
    
    # Authenticité
    numero_serie = models.CharField(max_length=50, blank=True, unique=True, verbose_name="Numéro de série")
    uuid_certificat = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, verbose_name="UUID de vérification")
    numero_certificat = models.CharField(max_length=40, blank=True, verbose_name="Numéro de certificat lisible")
    qr_code = models.ImageField(upload_to='certificats/qrcodes/', blank=True, null=True)

    date_generation = models.DateTimeField(auto_now_add=True)

    def _attribuer_numero_lisible(self):
        if self.numero_certificat or not self.formation_id:
            return
        annee = timezone.now().year
        with transaction.atomic():
            Formation.objects.select_for_update().filter(pk=self.formation_id).update(
                compteur_certificats=F('compteur_certificats') + 1
            )
            formation = Formation.objects.get(pk=self.formation_id)
            prefixe = (formation.prefixe_numero or 'VP').upper()
            self.numero_certificat = f"{prefixe}-{annee}-{formation.compteur_certificats:05d}"

    def save(self, *args, **kwargs):
        if not self.numero_serie:
            self.numero_serie = f"CERT-{uuid.uuid4().hex[:8].upper()}"
        if not self.uuid_certificat:
            self.uuid_certificat = uuid.uuid4()
        self._attribuer_numero_lisible()

        if not self.qr_code:
            try:
                import qrcode
                from io import BytesIO
                from django.core.files import File
                from django.conf import settings
                site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
                url = f"{site_url}/certificats/verification/{self.uuid_certificat}/"
                qr = qrcode.QRCode(version=1, box_size=10, border=4)
                qr.add_data(url)
                qr.make(fit=True)
                img = qr.make_image(fill_color="black", back_color="white")
                buffer = BytesIO()
                img.save(buffer, format="PNG")
                self.qr_code.save(f"qr_{self.uuid_certificat}.png", File(buffer), save=False)
            except ImportError:
                pass  # Si qrcode n'est pas encore installé

        super().save(*args, **kwargs)


    class Meta:
        verbose_name = "Diplôme"
        verbose_name_plural = "Diplômes"
        ordering = ['etudiant_nom', 'etudiant_prenom']
        constraints = [
            models.UniqueConstraint(
                fields=['formation', 'etudiant_email'],
                name='unique_diplome_email_par_formation',
            ),
        ]

    def __str__(self):
        return f"Diplôme : {self.etudiant_prenom} {self.etudiant_nom}"


class BrouillonAssistant(models.Model):
    """
    Conserve l'état du parcours en 7 étapes de l'assistant IA de création de formation et certificats.
    Permet la reprise à tout moment et sauvegarde l'avancement.
    """
    formateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='brouillons_assistant',
        verbose_name="Formateur"
    )
    formation = models.ForeignKey(
        Formation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='brouillons',
        verbose_name="Formation associée (brouillon ou validée)"
    )
    etape_courante = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Étape courante (1 à 7)"
    )
    fichier_excel = models.FileField(
        upload_to='certificats/brouillons/',
        null=True,
        blank=True,
        verbose_name="Fichier Excel source"
    )
    nom_fichier_original = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Nom d'origine du fichier"
    )
    description_phrase = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Description brève de la formation"
    )
    donnees_etapes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Données sauvegardées du parcours"
    )
    est_termine = models.BooleanField(
        default=False,
        verbose_name="Parcours terminé avec succès"
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Brouillon Assistant IA"
        verbose_name_plural = "Brouillons Assistant IA"
        ordering = ['-date_modification']

    def __str__(self):
        titre = self.donnees_etapes.get('etape3', {}).get('titre') or self.nom_fichier_original or f"Brouillon #{self.id}"
        return f"Assistant IA ({titre}) - Étape {self.etape_courante}/7"
