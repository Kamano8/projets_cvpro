from django.db import models
from django.conf import settings


class Formation(models.Model):
    formateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='formations',
        verbose_name="Formateur"
    )
    nom = models.CharField(max_length=255, verbose_name="Nom de la formation")
    date_session = models.DateField(null=True, blank=True, verbose_name="Date de session")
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
    afficher_duree = models.BooleanField(default=False, verbose_name="Afficher la durée")
    afficher_note = models.BooleanField(default=False, verbose_name="Afficher la note")
    afficher_qrcode = models.BooleanField(default=False, verbose_name="Afficher QR Code")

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
    numero_serie = models.CharField(max_length=50, blank=True, verbose_name="Numéro de série")
    qr_code = models.ImageField(upload_to='certificats/qrcodes/', blank=True, null=True)

    date_generation = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.numero_serie:
            import uuid
            self.numero_serie = f"CERT-{uuid.uuid4().hex[:8].upper()}"

        if not self.qr_code:
            try:
                import qrcode
                from io import BytesIO
                from django.core.files import File
                from django.conf import settings
                # BUG 4 FIX : utiliser SITE_URL configurable au lieu de localhost codé en dur
                site_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000').rstrip('/')
                url = f"{site_url}/certificats/verify/{self.numero_serie}/"
                qr = qrcode.QRCode(version=1, box_size=10, border=4)
                qr.add_data(url)
                qr.make(fit=True)
                img = qr.make_image(fill_color="black", back_color="white")
                buffer = BytesIO()
                img.save(buffer, format="PNG")
                self.qr_code.save(f"qr_{self.numero_serie}.png", File(buffer), save=False)
            except ImportError:
                pass  # Si qrcode n'est pas encore installé

        super().save(*args, **kwargs)


    class Meta:
        verbose_name = "Diplôme"
        verbose_name_plural = "Diplômes"
        ordering = ['etudiant_nom', 'etudiant_prenom']

    def __str__(self):
        return f"Diplôme : {self.etudiant_prenom} {self.etudiant_nom}"
