from django.db import models
from django.conf import settings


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
        verbose_name="Fichier PDF"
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
