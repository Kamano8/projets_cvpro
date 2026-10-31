from django.db import models


class TemplateCV(models.Model):
    """
    Modèle de CV disponible dans l'application
    """
    CATEGORIE_CHOICES = [
        ('etudiants', 'Étudiants'),
        ('professionnels', 'Professionnels'),
        ('modernes', 'Modernes'),
        ('classique', 'Classique'),
        ('moderne', 'Moderne'),
        ('creatif', 'Créatif'),
        ('minimaliste', 'Minimaliste'),
        ('professionnel', 'Professionnel'),
        ('technique', 'Technique'),
    ]
    
    nom = models.CharField(max_length=100, verbose_name="Nom du template")
    slug = models.SlugField(unique=True, verbose_name="Slug")
    description = models.TextField(blank=True, verbose_name="Description")
    couleur_defaut = models.CharField(
        max_length=7, 
        default='#2563eb', 
        verbose_name="Couleur par défaut"
    )
    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIE_CHOICES,
        default='modernes',
        verbose_name="Catégorie"
    )
    est_actif = models.BooleanField(default=True, verbose_name="Actif")
    est_premium = models.BooleanField(default=False, verbose_name="Premium")
    fichier_template = models.CharField(
        max_length=200,
        default='cv/modeles/moderne_aurora.html',
        verbose_name="Chemin du fichier template"
    )
    
    # === NOUVEAU : Image de prévisualisation ===
    image_preview = models.ImageField(
        upload_to='templates_previews/',
        blank=True,
        null=True,
        verbose_name="Image de prévisualisation"
    )
    # ============================================
    
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Template CV"
        verbose_name_plural = "Templates CV"
        ordering = ['ordre', 'nom']
    
    def __str__(self):
        return self.nom
    
    def get_categorie_display(self):
        return dict(self.CATEGORIE_CHOICES).get(self.categorie, self.categorie)
