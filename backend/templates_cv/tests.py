from django.test import TestCase, Client
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from templates_cv.models import TemplateCV


class TemplateCVModelTests(TestCase):
    """Tests unitaires sur le modèle TemplateCV."""

    def test_creation_template_cv(self):
        template = TemplateCV.objects.create(
            nom='Modèle Horizon',
            slug='horizon-test',
            categorie='moderne',
            couleur_defaut='#0ea5e9',
            fichier_template='cv/modeles/horizon.html',
            est_actif=True,
            est_premium=False,
            ordre=1
        )
        self.assertEqual(template.nom, 'Modèle Horizon')
        self.assertEqual(template.slug, 'horizon-test')
        self.assertEqual(template.categorie, 'moderne')
        self.assertEqual(template.get_categorie_display(), 'Moderne')
        self.assertEqual(str(template), 'Modèle Horizon')

    def test_ordre_par_defaut(self):
        t1 = TemplateCV.objects.create(nom='B', slug='b', ordre=10)
        t2 = TemplateCV.objects.create(nom='A', slug='a', ordre=5)
        templates = list(TemplateCV.objects.all())
        # Tri défini dans Meta: ordering = ['ordre', 'nom']
        self.assertEqual(templates[0], t2)
        self.assertEqual(templates[1], t1)


class TemplateCVVuesTests(TestCase):
    """Tests de la vue web liste_templates."""

    def setUp(self):
        self.client = Client()
        self.actif = TemplateCV.objects.create(
            nom='Template Actif',
            slug='actif',
            est_actif=True
        )
        self.inactif = TemplateCV.objects.create(
            nom='Template Inactif',
            slug='inactif',
            est_actif=False
        )

    def test_liste_templates_accessible(self):
        response = self.client.get(reverse('templates_cv:liste_templates'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'templates_cv/liste_templates.html')
        # Vérifier que le template actif est présent et l'inactif absent
        self.assertContains(response, 'Template Actif')
        self.assertNotContains(response, 'Template Inactif')


class TemplateCVAPITests(TestCase):
    """Tests des endpoints REST API pour TemplateCV."""

    def setUp(self):
        self.api_client = APIClient()
        self.t_actif = TemplateCV.objects.create(
            nom='Executive Pro',
            slug='executive-pro',
            categorie='professionnel',
            couleur_defaut='#1e293b',
            fichier_template='cv/modeles/executive.html',
            est_actif=True
        )
        self.t_inactif = TemplateCV.objects.create(
            nom='Secret Inactif',
            slug='secret-inactif',
            est_actif=False
        )

    def test_api_templates_list(self):
        response = self.api_client.get('/api/v1/templates/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [t['slug'] for t in response.data['data']]
        self.assertIn('executive-pro', slugs)
        self.assertNotIn('secret-inactif', slugs)

    def test_api_template_detail_existant(self):
        response = self.api_client.get('/api/v1/templates/executive-pro/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['nom'], 'Executive Pro')
        self.assertEqual(response.data['data']['categorie_display'], 'Professionnel')

    def test_api_template_detail_introuvable(self):
        response = self.api_client.get('/api/v1/templates/slug-inconnu/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
