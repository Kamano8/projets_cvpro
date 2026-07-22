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
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username})"