from django.core.management.base import BaseCommand
from templates_cv.models import TemplateCV
import os
from django.conf import settings


# Métadonnées pour chaque template réel dans templates/cv/modeles/
TEMPLATES_META = {
    # Catégorie Étudiants (12 modèles)
    'etudiant_campus': {'nom': 'Étudiant Campus', 'categorie': 'etudiants', 'couleur': '#1a56db', 'ordre': 1},
    'etudiant_academique': {'nom': 'Étudiant Académique', 'categorie': 'etudiants', 'couleur': '#0ea5e9', 'ordre': 2},
    'etudiant_diplome': {'nom': 'Étudiant Diplôme', 'categorie': 'etudiants', 'couleur': '#059669', 'ordre': 3},
    'etudiant_avenir': {'nom': 'Étudiant Avenir', 'categorie': 'etudiants', 'couleur': '#7c3aed', 'ordre': 4},
    'etudiant_stage': {'nom': 'Étudiant Stage', 'categorie': 'etudiants', 'couleur': '#2563eb', 'ordre': 5},
    'etudiant_master': {'nom': 'Étudiant Master', 'categorie': 'etudiants', 'couleur': '#0d9488', 'ordre': 6},
    'etudiant_dynamique': {'nom': 'Étudiant Dynamique', 'categorie': 'etudiants', 'couleur': '#ea580c', 'ordre': 7},
    'etudiant_ingenieur': {'nom': 'Étudiant Ingénieur', 'categorie': 'etudiants', 'couleur': '#1e3a8a', 'ordre': 8},
    'etudiant_polytechnique': {'nom': 'Étudiant Polytechnique', 'categorie': 'etudiants', 'couleur': '#334155', 'ordre': 9},
    'etudiant_ambition': {'nom': 'Étudiant Ambition', 'categorie': 'etudiants', 'couleur': '#0284c7', 'ordre': 10},
    'etudiant_alternance': {'nom': 'Étudiant Alternance', 'categorie': 'etudiants', 'couleur': '#0f766e', 'ordre': 11},
    'etudiant_projet': {'nom': 'Étudiant Projet', 'categorie': 'etudiants', 'couleur': '#4338ca', 'ordre': 12},

    # Catégorie Modernes (10 modèles)
    'moderne_aurora': {'nom': 'Moderne Aurora', 'categorie': 'modernes', 'couleur': '#6366f1', 'ordre': 13},
    'moderne_nexus': {'nom': 'Moderne Nexus', 'categorie': 'modernes', 'couleur': '#0284c7', 'ordre': 14},
    'moderne_indigo': {'nom': 'Moderne Indigo', 'categorie': 'modernes', 'couleur': '#4f46e5', 'ordre': 15},
    'moderne_infographique': {'nom': 'Moderne Infographique', 'categorie': 'modernes', 'couleur': '#0d9488', 'ordre': 16},
    'moderne_epure': {'nom': 'Moderne Épuré', 'categorie': 'modernes', 'couleur': '#2563eb', 'ordre': 17},
    'moderne_editorial': {'nom': 'Moderne Éditorial', 'categorie': 'modernes', 'couleur': '#0f172a', 'ordre': 18},
    'moderne_horizon': {'nom': 'Moderne Horizon', 'categorie': 'modernes', 'couleur': '#1e293b', 'ordre': 19},
    'moderne_tech': {'nom': 'Moderne Tech', 'categorie': 'modernes', 'couleur': '#0284c7', 'ordre': 20},
    'moderne_nordique': {'nom': 'Moderne Nordique', 'categorie': 'modernes', 'couleur': '#2d3748', 'ordre': 21},
    'moderne_studio': {'nom': 'Moderne Studio', 'categorie': 'modernes', 'couleur': '#111827', 'ordre': 22},

    # Catégorie Professionnels (10 modèles)
    'professionnel_executive': {'nom': 'Professionnel Executive', 'categorie': 'professionnels', 'couleur': '#1e3a5f', 'ordre': 23},
    'professionnel_manager': {'nom': 'Professionnel Manager', 'categorie': 'professionnels', 'couleur': '#1e3a5f', 'ordre': 24},
    'professionnel_conseil': {'nom': 'Professionnel Conseil', 'categorie': 'professionnels', 'couleur': '#2b4c7e', 'ordre': 25},
    'professionnel_direction': {'nom': 'Professionnel Direction', 'categorie': 'professionnels', 'couleur': '#1a365d', 'ordre': 26},
    'professionnel_prestige': {'nom': 'Professionnel Prestige', 'categorie': 'professionnels', 'couleur': '#232b2b', 'ordre': 27},
    'professionnel_operations': {'nom': 'Professionnel Opérations', 'categorie': 'professionnels', 'couleur': '#24495c', 'ordre': 28},
    'professionnel_anthracite': {'nom': 'Professionnel Anthracite', 'categorie': 'professionnels', 'couleur': '#2b303a', 'ordre': 29},
    'professionnel_juridique': {'nom': 'Professionnel Juridique', 'categorie': 'professionnels', 'couleur': '#1a252f', 'ordre': 30},
    'professionnel_consultant': {'nom': 'Professionnel Consultant', 'categorie': 'professionnels', 'couleur': '#0f4c81', 'ordre': 31},
    'professionnel_international': {'nom': 'Professionnel International', 'categorie': 'professionnels', 'couleur': '#1e293b', 'ordre': 32},

    # Anciens modèles (temporaires avant suppression)
    'classique': {'nom': 'Classique', 'categorie': 'professionnels', 'couleur': '#2563eb', 'ordre': 101},
    'moderne': {'nom': 'Moderne', 'categorie': 'modernes', 'couleur': '#1e40af', 'ordre': 102},
    'minimaliste': {'nom': 'Minimaliste', 'categorie': 'modernes', 'couleur': '#374151', 'ordre': 103},
    'moderne_pro': {'nom': 'Moderne Pro', 'categorie': 'professionnels', 'couleur': '#1a1a2e', 'ordre': 104},
    'elegant': {'nom': 'Élégant', 'categorie': 'professionnels', 'couleur': '#7c3aed', 'ordre': 105},
    'executive': {'nom': 'Executive', 'categorie': 'professionnels', 'couleur': '#1e3a5f', 'ordre': 106},
    'creative': {'nom': 'Créatif', 'categorie': 'modernes', 'couleur': '#db2777', 'ordre': 107},
    'artistic': {'nom': 'Artistique', 'categorie': 'modernes', 'couleur': '#9333ea', 'ordre': 108},
    'tech': {'nom': 'Tech', 'categorie': 'modernes', 'couleur': '#0891b2', 'ordre': 109},
    'circulaire': {'nom': 'Circulaire', 'categorie': 'modernes', 'couleur': '#0d9488', 'ordre': 110},
    'cv': {'nom': 'Standard', 'categorie': 'professionnels', 'couleur': '#2563eb', 'ordre': 111},
    'nova': {'nom': 'Nova', 'categorie': 'modernes', 'couleur': '#6c3fe0', 'ordre': 112},
    'prestige': {'nom': 'Prestige', 'categorie': 'professionnels', 'couleur': '#c0392b', 'ordre': 113},
    'aqua': {'nom': 'Aqua', 'categorie': 'modernes', 'couleur': '#0d9488', 'ordre': 114},
    'sunset': {'nom': 'Sunset', 'categorie': 'modernes', 'couleur': '#f97316', 'ordre': 115},
    'blueprint': {'nom': 'Blueprint', 'categorie': 'professionnels', 'couleur': '#2563eb', 'ordre': 116},
    'ingenieur': {'nom': 'Ingénieur Navy', 'categorie': 'professionnels', 'couleur': '#334e68', 'ordre': 117},
    'controleur': {'nom': 'Teal Executive', 'categorie': 'professionnels', 'couleur': '#007A87', 'ordre': 118},
    'wave': {'nom': 'Vague Moderne', 'categorie': 'modernes', 'couleur': '#00a896', 'ordre': 119},
    'stripe_red': {'nom': 'Studio Red', 'categorie': 'modernes', 'couleur': '#c0392b', 'ordre': 120},
    'midnight': {'nom': 'Midnight Dark', 'categorie': 'modernes', 'couleur': '#1e293b', 'ordre': 121},
    'luxuria': {'nom': 'Luxuria Gold', 'categorie': 'professionnels', 'couleur': '#d4af37', 'ordre': 122},
    'titanium': {'nom': 'Titanium Emerald', 'categorie': 'professionnels', 'couleur': '#0f766e', 'ordre': 123},
    'horizon': {'nom': 'Horizon Indigo', 'categorie': 'modernes', 'couleur': '#4f46e5', 'ordre': 124},
}


class Command(BaseCommand):
    help = 'Synchronise les templates CV du dossier modeles/ avec la base de données'

    def handle(self, *args, **kwargs):
        templates_dir = os.path.join(settings.BASE_DIR.parent, 'frontend', 'templates', 'cv', 'modeles')
        if not os.path.exists(templates_dir):
            # Fallback path si BASE_DIR est différent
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
            categorie = meta.get('categorie', 'modernes')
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
