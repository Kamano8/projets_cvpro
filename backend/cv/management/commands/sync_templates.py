from django.core.management.base import BaseCommand
from templates_cv.models import TemplateCV
import os
from django.conf import settings


# Métadonnées pour chaque template réel dans templates/cv/modeles/
TEMPLATES_META = {
    'classique': {'nom': 'Classique', 'categorie': 'classique', 'couleur': '#2563eb', 'ordre': 1},
    'moderne': {'nom': 'Moderne', 'categorie': 'moderne', 'couleur': '#1e40af', 'ordre': 2},
    'minimaliste': {'nom': 'Minimaliste', 'categorie': 'minimaliste', 'couleur': '#374151', 'ordre': 3},
    'moderne_pro': {'nom': 'Moderne Pro', 'categorie': 'professionnel', 'couleur': '#1a1a2e', 'ordre': 4},
    'elegant': {'nom': 'Élégant', 'categorie': 'classique', 'couleur': '#7c3aed', 'ordre': 5},
    'executive': {'nom': 'Executive', 'categorie': 'professionnel', 'couleur': '#1e3a5f', 'ordre': 6},
    'creative': {'nom': 'Créatif', 'categorie': 'creatif', 'couleur': '#db2777', 'ordre': 7},
    'artistic': {'nom': 'Artistique', 'categorie': 'creatif', 'couleur': '#9333ea', 'ordre': 8},
    'tech': {'nom': 'Tech', 'categorie': 'technique', 'couleur': '#0891b2', 'ordre': 9},
    'circulaire': {'nom': 'Circulaire', 'categorie': 'moderne', 'couleur': '#0d9488', 'ordre': 10},
    'cv': {'nom': 'Standard', 'categorie': 'classique', 'couleur': '#2563eb', 'ordre': 11},
    'nova': {'nom': 'Nova', 'categorie': 'moderne', 'couleur': '#6c3fe0', 'ordre': 12},
    'prestige': {'nom': 'Prestige', 'categorie': 'professionnel', 'couleur': '#c0392b', 'ordre': 13},
    'aqua': {'nom': 'Aqua', 'categorie': 'moderne', 'couleur': '#0d9488', 'ordre': 14},
    'sunset': {'nom': 'Sunset', 'categorie': 'creatif', 'couleur': '#f97316', 'ordre': 15},
    'blueprint': {'nom': 'Blueprint', 'categorie': 'classique', 'couleur': '#2563eb', 'ordre': 16},
    'ingenieur': {'nom': 'Ingénieur Navy', 'categorie': 'professionnel', 'couleur': '#334e68', 'ordre': 17},
    'controleur': {'nom': 'Teal Executive', 'categorie': 'professionnel', 'couleur': '#007A87', 'ordre': 18},
    'wave': {'nom': 'Vague Moderne', 'categorie': 'creatif', 'couleur': '#00a896', 'ordre': 19},
    'stripe_red': {'nom': 'Studio Red', 'categorie': 'creatif', 'couleur': '#c0392b', 'ordre': 20},
    'midnight': {'nom': 'Midnight Dark', 'categorie': 'moderne', 'couleur': '#1e293b', 'ordre': 21},
    'luxuria': {'nom': 'Luxuria Gold', 'categorie': 'professionnel', 'couleur': '#d4af37', 'ordre': 22},
    'titanium': {'nom': 'Titanium Emerald', 'categorie': 'professionnel', 'couleur': '#0f766e', 'ordre': 23},
    'horizon': {'nom': 'Horizon Indigo', 'categorie': 'moderne', 'couleur': '#4f46e5', 'ordre': 24},
}


class Command(BaseCommand):
    help = 'Synchronise les templates CV du dossier modeles/ avec la base de données'

    def handle(self, *args, **kwargs):
        templates_dir = os.path.join(settings.BASE_DIR, 'templates', 'cv', 'modeles')

        if not os.path.exists(templates_dir):
            self.stdout.write(self.style.ERROR(f"Dossier non trouvé : {templates_dir}"))
            return

        # Ne prend que les fichiers .html, pas les .backup
        fichiers = []
        for f in os.listdir(templates_dir):
            chemin_complet = os.path.join(templates_dir, f)
            if os.path.isfile(chemin_complet) and f.endswith('.html') and not f.endswith('.backup'):
                fichiers.append(f)

        self.stdout.write(f"Templates CV trouvés : {len(fichiers)}")

        for fichier in fichiers:
            slug = fichier.replace('.html', '')
            chemin = f"cv/modeles/{fichier}"
            meta = TEMPLATES_META.get(slug, {})
            nom = meta.get('nom', slug.replace('-', ' ').replace('_', ' ').title())
            couleur = meta.get('couleur', '#2563eb')
            categorie = meta.get('categorie', 'classique')
            ordre = meta.get('ordre', 99)

            template, created = TemplateCV.objects.update_or_create(
                slug=slug,
                defaults={
                    'nom': nom,
                    'fichier_template': chemin,
                    'image_preview': f"templates_previews/preview_{slug}.png",
                    'est_actif': True,
                    'couleur_defaut': couleur,
                    'categorie': categorie,
                    'ordre': ordre,
                }
            )

            if created:
                self.stdout.write(self.style.SUCCESS(f"  + Créé : {nom} ({slug})"))
            else:
                self.stdout.write(f"  = Mis à jour : {nom} ({slug})")

        # Désactive les templates dont le fichier n'existe plus
        slugs_fichiers = [f.replace('.html', '') for f in fichiers]
        desactives = TemplateCV.objects.exclude(slug__in=slugs_fichiers)
        count = desactives.count()
        if count > 0:
            desactives.update(est_actif=False)
            self.stdout.write(self.style.WARNING(f"  - Désactivés : {count} templates"))

        total = TemplateCV.objects.filter(est_actif=True).count()
        self.stdout.write(self.style.SUCCESS(f"\nSynchronisation terminée ! {total} templates actifs."))
