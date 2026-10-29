import io
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from cv.models import CV, Section
from templates_cv.models import TemplateCV
from export_pdf.models import ExportPDF
from services.pdf_service import generer_pdf_cv

Utilisateur = get_user_model()


class ExportPDFModelTests(TestCase):
    """Tests unitaires sur le modèle ExportPDF."""

    def setUp(self):
        self.user = Utilisateur.objects.create_user(
            username='Amadou_pdf',
            email='Amadou@test.com',
            password='Password123!'
        )
        self.cv = CV.objects.create(
            utilisateur=self.user,
            titre='CV Développeur Senior',
            prenom='Tamba Amadou',
            nom='Kamano'
        )

    def test_creation_export_pdf(self):
        """Vérifie la création d'un enregistrement ExportPDF."""
        export = ExportPDF.objects.create(
            cv=self.cv,
            utilisateur=self.user,
            est_reussi=True
        )
        self.assertEqual(export.cv, self.cv)
        self.assertEqual(export.utilisateur, self.user)
        self.assertTrue(export.est_reussi)
        self.assertIn('CV Développeur Senior', str(export))

    def test_export_pdf_echec(self):
        """Vérifie l'enregistrement d'un échec avec message d'erreur."""
        export = ExportPDF.objects.create(
            cv=self.cv,
            utilisateur=self.user,
            est_reussi=False,
            message_erreur="Problème de rendu de police"
        )
        self.assertFalse(export.est_reussi)
        self.assertEqual(export.message_erreur, "Problème de rendu de police")


class ExportPDFServiceTests(TestCase):
    """Tests du service de génération de PDF pour CV."""

    def setUp(self):
        self.user = Utilisateur.objects.create_user(
            username='claire_pdf',
            email='claire@test.com',
            password='Password123!'
        )
        self.template = TemplateCV.objects.create(
            nom='Classique',
            slug='classique',
            fichier_template='cv/modeles/classique.html',
            est_actif=True
        )
        self.cv = CV.objects.create(
            utilisateur=self.user,
            titre='CV Ingénieur IA',
            template=self.template,
            prenom='Claire',
            nom='Martin'
        )
        Section.objects.create(
            cv=self.cv,
            type_section='experience',
            titre='Expériences professionnelles',
            ordre=0
        )

    def test_generer_pdf_cv_sans_enregistrement(self):
        """Vérifie la génération PDF en mémoire (io.BytesIO)."""
        succes, buffer, msg = generer_pdf_cv(self.cv, enregistrer_export=False)
        self.assertTrue(succes)
        self.assertIsNotNone(buffer)
        self.assertTrue(hasattr(buffer, 'getvalue'))
        self.assertGreater(len(buffer.getvalue()), 100)

    def test_generer_pdf_cv_avec_enregistrement(self):
        """Vérifie la génération et l'enregistrement dans la table ExportPDF."""
        succes, export_obj, msg = generer_pdf_cv(self.cv, enregistrer_export=True)
        self.assertTrue(succes)
        self.assertIsInstance(export_obj, ExportPDF)
        self.assertTrue(export_obj.est_reussi)
        self.assertTrue(bool(export_obj.fichier))
        self.assertTrue(export_obj.fichier.name.endswith('.pdf'))


class ExportPDFVuesTests(TestCase):
    """Tests de sécurité et de fonctionnement des vues d'export PDF."""

    def setUp(self):
        self.client = Client()
        self.user = Utilisateur.objects.create_user(
            username='marc_export',
            email='marc@test.com',
            password='Password123!'
        )
        self.autre_user = Utilisateur.objects.create_user(
            username='autre_user',
            email='autre@test.com',
            password='Password123!'
        )
        self.template = TemplateCV.objects.create(
            nom='Classique',
            slug='classique',
            fichier_template='cv/modeles/classique.html',
            est_actif=True
        )
        self.cv = CV.objects.create(
            utilisateur=self.user,
            titre='Mon CV Marc',
            template=self.template,
            prenom='Marc',
            nom='Lemoine'
        )

    def test_vues_necessitent_connexion(self):
        """Les vues doivent rediriger vers la page de connexion si non connecté."""
        login_url = getattr(settings, 'LOGIN_URL', '/comptes/connexion/')

        urls = [
            reverse('export_pdf:exporter_pdf', args=[self.cv.pk]),
            reverse('export_pdf:telecharger_pdf', args=[self.cv.pk]),
            reverse('export_pdf:historique_exports', args=[self.cv.pk]),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertIn(response.status_code, [302, 301])
            self.assertIn(login_url, response['Location'])

    def test_acces_cv_tiers_interdit(self):
        """Un utilisateur tiers ne peut pas exporter ni télécharger le CV d'un autre (404)."""
        self.client.force_login(self.autre_user)

        res_export = self.client.get(reverse('export_pdf:exporter_pdf', args=[self.cv.pk]))
        self.assertEqual(res_export.status_code, 404)

        res_download = self.client.get(reverse('export_pdf:telecharger_pdf', args=[self.cv.pk]))
        self.assertEqual(res_download.status_code, 404)

        res_hist = self.client.get(reverse('export_pdf:historique_exports', args=[self.cv.pk]))
        self.assertEqual(res_hist.status_code, 404)

    def test_exporter_pdf_proprietaire_succes(self):
        """Le propriétaire accède à la page d'export avec statut 200 et traçage historique."""
        self.client.force_login(self.user)
        nb_avant = ExportPDF.objects.filter(cv=self.cv).count()

        url = reverse('export_pdf:exporter_pdf', args=[self.cv.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'export_pdf/exporter_pdf.html')
        nb_apres = ExportPDF.objects.filter(cv=self.cv).count()
        self.assertEqual(nb_apres, nb_avant + 1)

    def test_telecharger_pdf_proprietaire_succes(self):
        """Le propriétaire télécharge le fichier PDF binaire avec le bon Content-Type."""
        self.client.force_login(self.user)

        url = reverse('export_pdf:telecharger_pdf', args=[self.cv.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename=', response['Content-Disposition'])
        self.assertGreater(len(response.content), 100)

    def test_historique_exports_json(self):
        """La vue historique retourne bien du JSON avec les exports."""
        self.client.force_login(self.user)
        ExportPDF.objects.create(cv=self.cv, utilisateur=self.user, est_reussi=True)

        url = reverse('export_pdf:historique_exports', args=[self.cv.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(len(data['exports']), 1)
