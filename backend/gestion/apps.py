from django.apps import AppConfig


class GestionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'gestion'
    verbose_name = "Espace de Gestion CVPro"

    def ready(self):
        # Enregistrement des récepteurs de signaux si nécessaire
        pass
