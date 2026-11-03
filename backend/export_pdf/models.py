from django.db import models
from django.conf import settings
import secrets


class ExportPDF(models.Model):
    """
    Modèle représentant un export PDF d'un CV.
    """
    cv = models.ForeignKey(
        'cv.CV',
        on_delete=models.CASCADE,
        related_name='exports_pdf',
        verbose_name="CV"
    )
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exports_pdf',
        verbose_name="Utilisateur"
    )
    fichier = models.FileField(
        upload_to='exports/pdf/',
        verbose_name="Fichier PDF",
        blank=True
    )
    date_export = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date d'export"
    )
    est_reussi = models.BooleanField(
        default=True,
        verbose_name="Export réussi"
    )
    message_erreur = models.TextField(
        blank=True,
        verbose_name="Message d'erreur"
    )

    class Meta:
        verbose_name = "Export PDF"
        verbose_name_plural = "Exports PDF"
        ordering = ['-date_export']

    def __str__(self):
        return f"Export de {self.cv.titre} - {self.date_export.strftime('%d/%m/%Y %H:%M')}"


class PaiementTelechargement(models.Model):
    """
    Enregistrement de chaque tentative de paiement avant téléchargement PDF.
    Simule les opérateurs mobiles (Orange Money, Arreeba, Paycard).
    """

    OPERATEUR_CHOICES = [
        ('orange_money', 'Orange Money'),
        ('arreeba', 'Arreeba'),
        ('paycard', 'Paycard'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente de confirmation'),
        ('valide', 'Validé — Téléchargement autorisé'),
        ('echec', 'Échec de paiement'),
        ('expire', 'Expiré'),
    ]

    cv = models.ForeignKey(
        'cv.CV',
        on_delete=models.CASCADE,
        related_name='paiements_telechargement',
        verbose_name="CV concerné"
    )
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='paiements_telechargement',
        verbose_name="Utilisateur"
    )
    operateur = models.CharField(
        max_length=20,
        choices=OPERATEUR_CHOICES,
        verbose_name="Opérateur de paiement"
    )
    numero_paiement = models.CharField(
        max_length=30,
        verbose_name="Numéro de téléphone / Compte",
        help_text="Numéro Mobile Money utilisé pour le paiement"
    )
    montant = models.DecimalField(
        max_digits=10, decimal_places=0,
        verbose_name="Montant payé (FCFA)"
    )
    devise = models.CharField(max_length=10, default="FCFA")
    reference_transaction = models.CharField(
        max_length=64,
        unique=True,
        default=secrets.token_hex,
        verbose_name="Référence de transaction"
    )
    djomy_transaction_id = models.CharField(
        max_length=128,
        blank=True,
        verbose_name="ID Transaction Djomy"
    )
    code_confirmation = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="Code de confirmation saisi"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='en_attente',
        verbose_name="Statut du paiement"
    )
    date_paiement = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_validation = models.DateTimeField(
        null=True, blank=True,
        verbose_name="Date de validation"
    )
    export_pdf = models.OneToOneField(
        ExportPDF,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='paiement',
        verbose_name="Export PDF associé"
    )

    class Meta:
        verbose_name = "Paiement de téléchargement"
        verbose_name_plural = "Paiements de téléchargement"
        ordering = ['-date_paiement']

    def __str__(self):
        return f"Paiement {self.reference_transaction[:8]}… — {self.get_statut_display()} ({self.montant} {self.devise})"

    @property
    def est_valide(self):
        return self.statut == 'valide'
