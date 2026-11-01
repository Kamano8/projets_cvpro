from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    """
    Modèle utilisateur personnalisé pour CVPro.
    Étend le modèle User par défaut de Django.
    """
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, verbose_name="Adresse")
    ville = models.CharField(max_length=100, blank=True, verbose_name="Ville")
    code_postal = models.CharField(max_length=10, blank=True, verbose_name="Code postal")
    pays = models.CharField(max_length=100, blank=True, default="France", verbose_name="Pays")
    date_naissance = models.DateField(null=True, blank=True, verbose_name="Date de naissance")
    est_premium = models.BooleanField(default=False, verbose_name="Compte premium")
    date_inscription = models.DateTimeField(auto_now_add=True, verbose_name="Date d'inscription")
    
    # Personnalisation du profil (Fond et Photo de profil)
    photo_profil = models.ImageField(upload_to='photos_profil/', null=True, blank=True, verbose_name="Photo de profil")
    fond_profil = models.CharField(max_length=100, default='ocean', blank=True, verbose_name="Fond de profil")
    couleur_fond_profil = models.CharField(max_length=50, default='#2563EB', blank=True, verbose_name="Couleur du fond de profil")
    banniere_profil = models.ImageField(upload_to='bannieres_profil/', null=True, blank=True, verbose_name="Image de bannière de profil")
    theme_mode = models.CharField(max_length=20, default='light', choices=[('light', 'Clair'), ('dark', 'Sombre')], verbose_name="Thème de l'interface")
    
    # Rôles d'administration ValoraPro
    ROLE_SUPER_ADMIN = 'super_admin'
    ROLE_SUPPORT = 'support'
    ROLE_ANALYSTE = 'analyste'
    ROLE_UTILISATEUR = 'utilisateur'

    ROLES_CHOICES = [
        (ROLE_SUPER_ADMIN, 'Super Administrateur'),
        (ROLE_SUPPORT, 'Agent Support'),
        (ROLE_ANALYSTE, 'Analyste'),
        (ROLE_UTILISATEUR, 'Utilisateur Standard'),
    ]

    role_admin = models.CharField(
        max_length=20,
        choices=ROLES_CHOICES,
        default=ROLE_UTILISATEUR,
        verbose_name="Rôle d'administration",
        help_text="Contrôle les droits d'accès à l'espace de gestion ValoraPro."
    )

    # Sécurité & 2FA (TOTP)
    totp_secret = models.CharField(max_length=64, blank=True, null=True, verbose_name="Secret TOTP 2FA")
    totp_active = models.BooleanField(default=False, verbose_name="2FA TOTP activé")
    backup_codes = models.JSONField(default=list, blank=True, verbose_name="Codes de secours 2FA")

    # OTP email temporaire : généré à chaque envoi, valable 10 minutes seulement
    otp_email_code = models.CharField(max_length=16, blank=True, null=True, verbose_name="Code OTP email temporaire")
    otp_email_expires = models.DateTimeField(null=True, blank=True, verbose_name="Expiration OTP email")

    derniere_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name="Dernière IP connue")
    
    # Gestion des comptes (Suspension / Modération)
    est_suspendu = models.BooleanField(default=False, verbose_name="Compte suspendu")
    motif_suspension = models.TextField(blank=True, verbose_name="Motif de suspension")
    date_suspension = models.DateTimeField(null=True, blank=True, verbose_name="Date de suspension")

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username}) [{self.get_role_admin_display()}]"

    @property
    def est_super_admin(self):
        """Vérifie si l'utilisateur est Super Administrateur."""
        return self.is_superuser or self.role_admin == self.ROLE_SUPER_ADMIN

    @property
    def est_support(self):
        """Vérifie si l'utilisateur est Agent Support."""
        return self.role_admin == self.ROLE_SUPPORT

    @property
    def est_analyste(self):
        """Vérifie si l'utilisateur est Analyste."""
        return self.role_admin == self.ROLE_ANALYSTE

    @property
    def a_acces_gestion(self):
        """Vérifie si l'utilisateur dispose d'un accès à l'espace /gestion/."""
        if not self.is_active or self.est_suspendu:
            return False
        return self.is_superuser or self.role_admin in [
            self.ROLE_SUPER_ADMIN,
            self.ROLE_SUPPORT,
            self.ROLE_ANALYSTE
        ]

    def generer_nouveau_secret_totp(self):
        """Génère une nouvelle clé secrète TOTP."""
        import pyotp
        self.totp_secret = pyotp.random_base32()
        return self.totp_secret

    def obtenir_totp_uri(self):
        """Retourne l'URI standard otpauth:// pour application d'authentification."""
        if not self.totp_secret:
            self.generer_nouveau_secret_totp()
        import pyotp
        totp = pyotp.TOTP(self.totp_secret)
        label = self.email if self.email else self.username
        return totp.provisioning_uri(name=label, issuer_name="ValoraPro Admin")

    def verifier_totp(self, code):
        """Valide un code TOTP à 6 chiffres avec tolérance temporelle."""
        if not self.totp_secret:
            return False
        import pyotp
        totp = pyotp.TOTP(self.totp_secret)
        # valid_window=1 tolère +-30s de décalage d'horloge
        return totp.verify(str(code).strip(), valid_window=1)