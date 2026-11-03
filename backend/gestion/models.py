"""
Modèles pour l'espace d'administration CVPro (/gestion/).
Comprend :
- ParametresSite (Singleton avec cache invalidé)
- JournalAudit (Journal d'audit non modifiable conforme RGPD)
"""

import urllib.parse
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


# ==============================================================================
# SINGLETON PARAMÈTRES DU SITE
# ==============================================================================

VALIDATEUR_WHATSAPP = RegexValidator(
    regex=r'^\+[1-9]\d{6,14}$',
    message="Le numéro WhatsApp doit être au format international E.164 débutant par '+' (ex: +33612345678 ou +224620000000)."
)

CLE_CACHE_PARAMETRES = "CVPro_parametres_site_cache"


class ParametresSite(models.Model):
    """
    Singleton pour tous les paramètres métier et canaux de contact de CVPro.
    Aucune clé ou réglage n'est codé en dur.
    """
    # Identité
    nom_site = models.CharField(max_length=100, default="CVPro", verbose_name="Nom de la plateforme")
    slogan = models.CharField(max_length=255, default="Créateur de CV Professionnels d'Excellence", blank=True, verbose_name="Slogan")
    
    # Canaux de Support & Contact
    email_support = models.EmailField(default="support@CVPro.com", verbose_name="Email de support")
    numero_whatsapp = models.CharField(
        max_length=30,
        blank=True,
        validators=[VALIDATEUR_WHATSAPP],
        default="+33612345678",
        verbose_name="Numéro WhatsApp (E.164)",
        help_text="Format international strict avec indicatif pays, ex: +33612345678"
    )
    telephone = models.CharField(max_length=30, blank=True, default="+33 1 23 45 67 89", verbose_name="Téléphone d'assistance")
    horaires_support = models.CharField(
        max_length=200,
        default="Du Lundi au Vendredi : 09h00 - 18h00 (GMT)",
        verbose_name="Horaires d'ouverture du support"
    )
    message_whatsapp_predefini = models.TextField(
        default="Bonjour CVPro, je vous contacte au sujet de mon compte.",
        verbose_name="Message WhatsApp prérempli"
    )
    adresse_physique = models.TextField(
        blank=True,
        default="10 Rue de la Paix, 75002 Paris, France",
        verbose_name="Adresse du siège / Contact"
    )

    # Activation des Canaux de Contact (Feature Toggles)
    canal_whatsapp_actif = models.BooleanField(default=True, verbose_name="Canal WhatsApp activé")
    canal_email_actif = models.BooleanField(default=True, verbose_name="Canal Email activé")
    canal_ticket_actif = models.BooleanField(default=True, verbose_name="Canal Formulaire / Ticket activé")
    canal_telephone_actif = models.BooleanField(default=True, verbose_name="Canal Téléphone visible")

    # Liens Sociaux
    lien_linkedin = models.URLField(blank=True, default="https://linkedin.com", verbose_name="LinkedIn")
    lien_facebook = models.URLField(blank=True, default="https://facebook.com", verbose_name="Facebook")
    lien_twitter = models.URLField(blank=True, default="https://twitter.com", verbose_name="Twitter / X")
    lien_instagram = models.URLField(blank=True, default="https://instagram.com", verbose_name="Instagram")
    lien_github = models.URLField(blank=True, default="https://github.com", verbose_name="GitHub")

    # Sécurité & Politique Admin
    double_auth_obligatoire_admin = models.BooleanField(
        default=True,
        verbose_name="2FA TOTP obligatoire pour tous les administrateurs"
    )
    session_admin_expiration_minutes = models.PositiveIntegerField(
        default=30,
        verbose_name="Expiration de session admin (minutes)"
    )
    tentatives_connexion_max = models.PositiveIntegerField(
        default=5,
        verbose_name="Nombre d'échecs avant verrouillage d'IP"
    )
    duree_blocage_minutes = models.PositiveIntegerField(
        default=15,
        verbose_name="Durée du blocage après échecs (minutes)"
    )

    # État Global de la Plateforme
    mode_maintenance = models.BooleanField(default=False, verbose_name="Activer le mode maintenance")
    message_maintenance = models.TextField(
        blank=True,
        default="CVPro effectue une mise à jour de sécurité planifiée. Nos services reprennent sous peu.",
        verbose_name="Message affiché pendant la maintenance"
    )
    inscriptions_ouvertes = models.BooleanField(default=True, verbose_name="Inscriptions publiques ouvertes")

    # ── Paiement au Téléchargement ──────────────────────────────────────────
    paiement_telechargement_actif = models.BooleanField(
        default=False,
        verbose_name="Paiement requis pour télécharger un CV",
        help_text="Si activé, l'utilisateur devra payer avant chaque téléchargement PDF."
    )
    montant_telechargement = models.DecimalField(
        max_digits=12, decimal_places=0,
        default=10000,
        verbose_name="Montant de référence par téléchargement (GNF)",
        help_text="Montant fixé en Francs Guinéens (GNF), converti automatiquement pour les autres devises (FCFA, EUR, USD, etc.)."
    )
    devise_telechargement = models.CharField(
        max_length=10,
        default="GNF",
        verbose_name="Devise de base",
        help_text="Devise pivot fixée par l'administrateur (par défaut : GNF)."
    )

    # ── Passerelle Djomy (Guinée) ───────────────────────────────────────────
    passerelle_paiement = models.CharField(
        max_length=20,
        default='djomy',
        choices=[
            ('djomy', 'Djomy (Orange Money, MTN MoMo, PayCard)'),
            ('simulation', 'Mode Simulation Interne (Sans API externe)'),
        ],
        verbose_name="Passerelle active"
    )
    djomy_client_id = models.CharField(
        max_length=128,
        blank=True,
        verbose_name="Djomy Client ID",
        help_text="Fourni dans votre espace marchand Djomy (djomy.africa)"
    )
    djomy_client_secret = models.CharField(
        max_length=256,
        blank=True,
        verbose_name="Djomy Client Secret",
        help_text="Clé secrète de signature API Djomy"
    )
    djomy_mode_sandbox = models.BooleanField(
        default=True,
        verbose_name="Mode Test (Sandbox) Djomy",
        help_text="Cochez pour utiliser l'environnement de test Sandbox de Djomy. Décochez en Production."
    )

    date_modification = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")

    class Meta:
        verbose_name = "Paramètres du Site CVPro"
        verbose_name_plural = "Paramètres du Site CVPro"

    def __str__(self):
        return f"{self.nom_site} - Paramètres généraux (mis à jour le {self.date_modification.strftime('%d/%m/%Y %H:%M')})"

    def clean(self):
        """Validation des règles métier."""
        if self.numero_whatsapp:
            self.numero_whatsapp = self.numero_whatsapp.replace(' ', '').replace('-', '')
        super().clean()

    def save(self, *args, **kwargs):
        """Force l'ID singleton à 1 et purge le cache."""
        self.pk = 1
        super().save(*args, **kwargs)
        cache.set(CLE_CACHE_PARAMETRES, self, timeout=86400)

    def delete(self, *args, **kwargs):
        """Empêche la suppression du singleton."""
        raise ValidationError("Le modèle ParametresSite ne peut pas être supprimé.")

    @classmethod
    def get_solo(cls):
        """
        Récupère l'instance singleton depuis le cache, ou la charge / crée en base.
        """
        params = cache.get(CLE_CACHE_PARAMETRES)
        if params is None:
            params, _ = cls.objects.get_or_create(pk=1)
            cache.set(CLE_CACHE_PARAMETRES, params, timeout=86400)
        return params

    @property
    def lien_whatsapp_web(self):
        """Génère l'URL officielle wa.me avec message prérempli."""
        if not self.numero_whatsapp or not self.canal_whatsapp_actif:
            return ""
        # Format sans le '+' pour wa.me
        num_clean = self.numero_whatsapp.replace('+', '').strip()
        msg_encoded = urllib.parse.quote(self.message_whatsapp_predefini or "")
        return f"https://wa.me/{num_clean}?text={msg_encoded}"


# ==============================================================================
# JOURNAL D'AUDIT IMMUABLE (RGPD & SÉCURITÉ)
# ==============================================================================

class JournalAudit(models.Model):
    """
    Journal d'audit immuable (append-only).
    Trace rigoureusement toutes les actions des utilisateurs privilégiés
    pour empêcher toute contestation, piratage ou abus interne.
    """
    ACTIONS_CHOICES = [
        # Authentification & Accès
        ('connexion_admin', 'Connexion administration'),
        ('connexion_echec', 'Échec de connexion'),
        ('deconnexion_admin', 'Déconnexion'),
        ('2fa_valide', 'Double authentification 2FA validée'),
        ('2fa_echec', 'Échec code 2FA'),
        ('2fa_reinit', 'Réinitialisation 2FA'),
        
        # Données personnelles & RGPD
        ('consultation_fiche', 'Consultation fiche utilisateur'),
        ('consultation_contenu', 'Consultation contenu utilisateur (motif requis)'),
        ('export_csv', 'Export de données CSV/Excel'),
        
        # Actions administratives & Modération
        ('suspension_compte', 'Suspension de compte'),
        ('reactivation_compte', 'Réactivation de compte'),
        ('suppression_compte', 'Suppression/Anonymisation compte'),
        ('changement_role', 'Modification de rôle administrateur'),
        ('envoi_lien_reset_mdp', 'Envoi lien réinitialisation mot de passe'),
        
        # Paramètres & Configuration
        ('maj_parametres', 'Mise à jour des paramètres du site'),
        ('activation_module', 'Activation de module'),
        ('desactivation_module', 'Désactivation de module'),
        ('envoi_message_global', 'Envoi message ciblé ou global'),
        
        # Support & Tickets
        ('reponse_ticket', 'Réponse ticket support'),
        ('changement_statut_ticket', 'Changement statut ticket'),
        
        # Sécurité
        ('scan_securite', 'Lancement scan de sécurité'),
        ('tentative_intrusion', 'Alerte tentative d intrusion'),
        ('autre', 'Autre action'),
    ]

    MODULES_CHOICES = [
        ('auth', 'Authentification & Rôles'),
        ('parametres', 'Paramètres Plateforme'),
        ('utilisateurs', 'Gestion Utilisateurs'),
        ('cv', 'Module Curriculum Vitae'),
        ('certificats', 'Module Certificats & Formations'),
        ('support', 'Support & Tickets'),
        ('messages', 'Messagerie & Communication'),
        ('securite', 'Centre de Sécurité'),
        ('systeme', 'Système & Infrastructure'),
    ]

    STATUTS_CHOICES = [
        ('succes', 'Succès'),
        ('echec', 'Échec'),
        ('alerte', 'Alerte Sécurité'),
    ]

    # Acteur
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='actions_audit_effectuees',
        verbose_name="Administrateur / Auteur"
    )

    action = models.CharField(max_length=64, choices=ACTIONS_CHOICES, db_index=True, verbose_name="Action effectuée")
    module = models.CharField(max_length=40, choices=MODULES_CHOICES, db_index=True, verbose_name="Module concerné")
    description = models.TextField(verbose_name="Détails de l'opération")
    
    # Obligation RGPD : Si consultation de CV, liste d'étudiants ou contenu privé
    motif_justification = models.TextField(
        blank=True,
        verbose_name="Motif légitime (RGPD)",
        help_text="Motif impératif lors de la consultation de données privées."
    )

    # Cible éventuelle (l'utilisateur dont on a inspecté ou modifié la fiche)
    cible_utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audits_subis',
        verbose_name="Utilisateur ciblé"
    )

    # Contexte réseau & machine
    ip_adresse = models.GenericIPAddressField(null=True, blank=True, db_index=True, verbose_name="Adresse IP")
    user_agent = models.CharField(max_length=500, blank=True, verbose_name="Navigateur / User Agent")
    statut = models.CharField(max_length=20, choices=STATUTS_CHOICES, default='succes', db_index=True, verbose_name="Statut")

    # Diff / Historique
    donnees_avant = models.JSONField(null=True, blank=True, verbose_name="État antérieur")
    donnees_apres = models.JSONField(null=True, blank=True, verbose_name="État postérieur")

    date_creation = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Date & Heure")

    class Meta:
        verbose_name = "Entrée du Journal d'Audit"
        verbose_name_plural = "Journal d'Audit Général"
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['-date_creation', 'action']),
            models.Index(fields=['ip_adresse', '-date_creation']),
        ]

    def __str__(self):
        auteur = self.utilisateur.username if self.utilisateur else "Système/Anonyme"
        return f"[{self.date_creation.strftime('%d/%m/%Y %H:%M:%S')}] {auteur} -> {self.get_action_display()} ({self.statut})"

    def save(self, *args, **kwargs):
        """Garantit l'immutabilité : interdiction formelle de modifier une entrée existante."""
        if self.pk:
            raise ValidationError("Le journal d'audit est immuable et ne peut pas être modifié après création.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Interdiction formelle de supprimer des traces d'audit."""
        raise ValidationError("Le journal d'audit est protégé contre toute suppression.")


# ==============================================================================
# GESTION DES MODULES DE LA PLATEFORME (FEATURE FLAGS)
# ==============================================================================

class ModulePlateforme(models.Model):
    """
    Gestion dynamique des modules de la plateforme (Feature Flags).
    Permet d'activer ou de désactiver globalement une fonctionnalité.
    """
    code = models.CharField(max_length=50, unique=True, verbose_name="Code identifiant")
    nom = models.CharField(max_length=100, verbose_name="Nom du module")
    description = models.TextField(blank=True, verbose_name="Description")
    icone = models.CharField(max_length=50, default="box", verbose_name="Icône")
    est_actif = models.BooleanField(default=True, verbose_name="Module activé")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Module de la Plateforme"
        verbose_name_plural = "Modules de la Plateforme"
        ordering = ['ordre', 'nom']

    def __str__(self):
        statut = "Actif" if self.est_actif else "Désactivé"
        return f"{self.nom} ({statut})"

    @classmethod
    def est_actif_pour(cls, code):
        """Vérifie en cache si un module est globalement activé."""
        cache_key = f"module_actif_{code}"
        statut = cache.get(cache_key)
        if statut is None:
            module = cls.objects.filter(code=code).first()
            statut = module.est_actif if module else True
            cache.set(cache_key, statut, timeout=3600)
        return statut

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        cache.delete(f"module_actif_{self.code}")


# ==============================================================================
# PHASE 3 : SUPPORT, TICKETS & ASSISTANCE UTILISATEUR
# ==============================================================================

class TicketSupport(models.Model):
    """
    Ticket d'assistance ou signalement transmis par un utilisateur ou visiteur.
    Inclut automatiquement les métadonnées de navigation et supporte les captures.
    """
    TYPES_CHOICES = [
        ('question', 'Question / Aide générale'),
        ('bug', 'Signalement de bug ou dysfonctionnement'),
        ('suggestion', 'Suggestion d\'amélioration'),
        ('signalement', 'Signalement de contenu ou sécurité'),
        ('autre', 'Autre demande'),
    ]

    STATUTS_CHOICES = [
        ('nouveau', 'Nouveau (non traité)'),
        ('en_cours', 'En cours d\'analyse'),
        ('resolu', 'Résolu'),
        ('ferme', 'Fermé / Sans suite'),
    ]

    PRIORITES_CHOICES = [
        ('basse', 'Basse'),
        ('normale', 'Normale'),
        ('haute', 'Haute'),
        ('urgente', 'Urgente / Critique'),
    ]

    # Demandeur
    demandeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets_support',
        verbose_name="Compte utilisateur (si connecté)"
    )
    nom_demandeur = models.CharField(max_length=150, verbose_name="Nom complet")
    email_demandeur = models.EmailField(verbose_name="Adresse email")

    # Contenu
    type_demande = models.CharField(max_length=30, choices=TYPES_CHOICES, default='question', verbose_name="Type de demande")
    sujet = models.CharField(max_length=200, verbose_name="Sujet de la demande")
    message = models.TextField(verbose_name="Message / Description")
    capture_ecran = models.ImageField(
        upload_to='support_captures/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Capture d'écran (optionnel)"
    )

    # Contexte technique automatique
    page_url = models.CharField(max_length=500, blank=True, verbose_name="URL de la page concernée")
    user_agent = models.CharField(max_length=500, blank=True, verbose_name="Navigateur & OS")
    ip_adresse = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")

    # Gestion interne & Statut
    statut = models.CharField(max_length=20, choices=STATUTS_CHOICES, default='nouveau', db_index=True, verbose_name="Statut")
    priorite = models.CharField(max_length=20, choices=PRIORITES_CHOICES, default='normale', db_index=True, verbose_name="Priorité")
    assigne_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets_assignes',
        verbose_name="Assigné à"
    )

    date_creation = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Date d'ouverture")
    date_mise_a_jour = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")

    class Meta:
        verbose_name = "Ticket de Support"
        verbose_name_plural = "Tickets de Support"
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['statut', '-date_creation']),
            models.Index(fields=['email_demandeur']),
        ]

    def __str__(self):
        return f"Ticket #{self.id} [{self.get_statut_display()}] - {self.sujet}"


class ReponseTicket(models.Model):
    """
    Message ou échange au sein d'un ticket.
    Peut être envoyé par un administrateur par email au demandeur,
    ou servir de note interne pour l'équipe support.
    """
    ticket = models.ForeignKey(TicketSupport, on_delete=models.CASCADE, related_name='reponses', verbose_name="Ticket")
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Auteur de la réponse"
    )
    message = models.TextField(verbose_name="Contenu de la réponse")
    est_note_interne = models.BooleanField(
        default=False,
        verbose_name="Note interne (visible uniquement par l'équipe admin)"
    )
    envoye_par_email = models.BooleanField(default=True, verbose_name="Notification email expédiée au demandeur")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date d'envoi")

    class Meta:
        verbose_name = "Réponse à un Ticket"
        verbose_name_plural = "Réponses aux Tickets"
        ordering = ['date_creation']

    def __str__(self):
        auteur_nom = self.auteur.get_full_name() if self.auteur else "Système"
        return f"Réponse #{self.id} sur Ticket #{self.ticket_id} par {auteur_nom}"


# ==============================================================================
# PHASE 3 : MESSAGERIE, ANNONCES & CAMPAGNES SEGMENTÉES
# ==============================================================================

class CampagneMessage(models.Model):
    """
    Campagne d'information, newsletter ou annonce ciblée par segment.
    Permet l'envoi asynchrone avec limitation de débit et variables de fusion.
    """
    SEGMENTS_CHOICES = [
        ('tous', 'Tous les utilisateurs inscrits'),
        ('createurs_cv', 'Créateurs actifs (ayant créé au moins un CV)'),
        ('inactifs', 'Utilisateurs inactifs (> 30 jours sans connexion)'),
        ('recents', 'Nouveaux inscrits (< 7 jours)'),
    ]

    STATUTS_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('en_cours', 'Envoi en cours'),
        ('termine', 'Envoyée avec succès'),
        ('annule', 'Annulée'),
    ]

    titre = models.CharField(max_length=200, verbose_name="Titre interne de la campagne")
    sujet_email = models.CharField(max_length=255, verbose_name="Objet de l'email")
    segment_cible = models.CharField(max_length=30, choices=SEGMENTS_CHOICES, default='tous', verbose_name="Segment cible")
    contenu_corps = models.TextField(
        verbose_name="Corps du message",
        help_text="Balises autorisées : {prenom}, {nom}, {email}, {site_nom}"
    )

    statut = models.CharField(max_length=20, choices=STATUTS_CHOICES, default='brouillon', db_index=True)
    nb_destinataires = models.PositiveIntegerField(default=0, verbose_name="Nombre de destinataires ciblés")
    nb_envoyes = models.PositiveIntegerField(default=0, verbose_name="Emails expédiés avec succès")
    nb_echecs = models.PositiveIntegerField(default=0, verbose_name="Échecs d'expédition")

    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Créateur"
    )
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_envoi = models.DateTimeField(null=True, blank=True, verbose_name="Date d'expédition effective")

    class Meta:
        verbose_name = "Campagne de Message"
        verbose_name_plural = "Campagnes de Messages"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.titre} ({self.get_segment_cible_display()}) - {self.get_statut_display()}"


class MessageQueue(models.Model):
    """
    File d'attente pour chaque message individuel avec suivi du statut.
    Évite les envois massifs synchrones et garantit le rate limiting.
    """
    STATUTS_CHOICES = [
        ('en_attente', 'En attente'),
        ('envoye', 'Envoyé'),
        ('echec', 'Échec'),
    ]

    campagne = models.ForeignKey(
        CampagneMessage,
        on_delete=models.CASCADE,
        related_name='messages_queue',
        null=True,
        blank=True,
        verbose_name="Campagne parente"
    )
    destinataire_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Utilisateur ciblé"
    )
    destinataire_email = models.EmailField(verbose_name="Email destinataire")
    destinataire_nom = models.CharField(max_length=150, blank=True, verbose_name="Nom complet")

    sujet = models.CharField(max_length=255, verbose_name="Objet")
    corps_html = models.TextField(verbose_name="Corps HTML personnalisé")
    statut = models.CharField(max_length=20, choices=STATUTS_CHOICES, default='en_attente', db_index=True)
    erreur_details = models.TextField(blank=True, verbose_name="Détails de l'erreur éventuelle")

    date_creation = models.DateTimeField(auto_now_add=True, db_index=True)
    date_envoi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Message en File d'Attente"
        verbose_name_plural = "Messages en File d'Attente"
        ordering = ['date_creation']
        indexes = [
            models.Index(fields=['statut', 'date_creation']),
        ]

    def __str__(self):
        return f"Queue #{self.id} -> {self.destinataire_email} ({self.statut})"


