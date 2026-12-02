import io
import hashlib
import hmac
import json
from unittest.mock import Mock, patch

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from cv.models import CV, Section
from templates_cv.models import TemplateCV
from export_pdf.models import ExportPDF, PaiementTelechargement
from gestion.models import ParametresSite
from services.pdf_service import generer_pdf_cv
from services.djomy_service import DjomyService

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


class DjomyServiceTests(TestCase):
    def setUp(self):
        self.djomy = DjomyService("sandbox-client", "sandbox-secret", is_sandbox=True)

    def test_creation_utilise_le_contrat_officiel_gateway(self):
        self.djomy.obtenir_jeton_authentification = Mock(return_value="token-test")
        response = Mock(status_code=201)
        response.json.return_value = {
            "success": True,
            "data": {
                "transactionId": "txn-123",
                "redirectUrl": "https://sandbox.djomy.africa/pay/txn-123",
            },
        }

        with patch("services.djomy_service.requests.post", return_value=response) as post:
            result = self.djomy.initier_paiement(
                10000,
                "00224620000000",
                "ref-123",
                operateur="orange_money",
                return_url="https://cvpro.example/export/retour/",
            )

        self.assertTrue(result["succes"])
        self.assertEqual(result["transaction_id"], "txn-123")
        self.assertEqual(post.call_args.args[0], "https://sandbox-api.djomy.africa/v1/payments/gateway")
        self.assertEqual(post.call_args.kwargs["json"]["countryCode"], "GN")
        self.assertEqual(post.call_args.kwargs["json"]["allowedPaymentMethods"], ["OM"])
        self.assertEqual(post.call_args.kwargs["json"]["merchantPaymentReference"], "ref-123")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer token-test")
        self.assertIn("X-API-KEY", post.call_args.kwargs["headers"])

    def test_erreur_api_ne_devient_pas_un_succes_simule(self):
        self.djomy.obtenir_jeton_authentification = Mock(return_value=None)

        result = self.djomy.initier_paiement(
            10000,
            "00224620000000",
            "ref-123",
            return_url="https://cvpro.example/export/retour/",
        )

        self.assertFalse(result["succes"])
        self.assertEqual(result["mode"], "erreur")

    def test_verification_interroge_le_endpoint_status_officiel(self):
        self.djomy.obtenir_jeton_authentification = Mock(return_value="token-test")
        response = Mock(status_code=200)
        response.json.return_value = {"success": True, "data": {"status": "SUCCESS"}}

        with patch("services.djomy_service.requests.get", return_value=response) as get:
            result = self.djomy.verifier_paiement("txn/123")

        self.assertTrue(result["succes"])
        self.assertEqual(get.call_args.args[0], "https://sandbox-api.djomy.africa/v1/payments/txn%2F123/status")
        self.assertIn("X-API-KEY", get.call_args.kwargs["headers"])

    def test_signature_webhook_hmac(self):
        body = b'{"eventType":"payment.success"}'
        signature = hmac.new(b"sandbox-secret", body, hashlib.sha256).hexdigest()

        self.assertTrue(self.djomy.verifier_signature_webhook(body, f"v1:{signature}"))
        self.assertFalse(self.djomy.verifier_signature_webhook(body, "v1:invalid"))


class DjomyWebhookTests(TestCase):
    def setUp(self):
        self.user = Utilisateur.objects.create_user(
            username="djomy_webhook",
            email="djomy-webhook@test.com",
            password="Password123!",
        )
        template = TemplateCV.objects.create(
            nom="Classique",
            slug="djomy-classique",
            fichier_template="cv/modeles/classique.html",
            est_actif=True,
        )
        self.cv = CV.objects.create(
            utilisateur=self.user,
            titre="CV test Djomy",
            template=template,
            prenom="Test",
            nom="Djomy",
        )
        self.params = ParametresSite.get_solo()
        self.params.djomy_client_id = "sandbox-client"
        self.params.djomy_client_secret = "sandbox-secret"
        self.params.save()
        self.paiement = PaiementTelechargement.objects.create(
            cv=self.cv,
            utilisateur=self.user,
            operateur="orange_money",
            numero_paiement="00224620000000",
            montant=10000,
            devise="GNF",
            reference_transaction="ref-123",
            djomy_transaction_id="txn-123",
        )

    def _poster_webhook(self, payload):
        raw_body = json.dumps(payload).encode("utf-8")
        signature = hmac.new(b"sandbox-secret", raw_body, hashlib.sha256).hexdigest()
        return self.client.post(
            reverse("export_pdf:djomy_webhook"),
            data=raw_body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SIGNATURE=f"v1:{signature}",
        )

    def test_webhook_non_signe_ne_valide_pas_le_paiement(self):
        response = self.client.post(
            reverse("export_pdf:djomy_webhook"),
            data=json.dumps({"eventType": "payment.success"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)
        self.paiement.refresh_from_db()
        self.assertEqual(self.paiement.statut, "en_attente")

    def test_webhook_signe_valide_le_paiement_correspondant(self):
        response = self._poster_webhook({
            "eventType": "payment.success",
            "data": {
                "transactionId": "txn-123",
                "status": "SUCCESS",
                "merchantPaymentReference": "ref-123",
                "paidAmount": 10000,
                "currency": "GNF",
            },
        })

        self.assertEqual(response.status_code, 200)
        self.paiement.refresh_from_db()
        self.assertEqual(self.paiement.statut, "valide")

    def test_webhook_signe_avec_mauvais_montant_est_refuse(self):
        response = self._poster_webhook({
            "eventType": "payment.success",
            "data": {
                "transactionId": "txn-123",
                "status": "SUCCESS",
                "merchantPaymentReference": "ref-123",
                "paidAmount": 1,
                "currency": "GNF",
            },
        })

        self.assertEqual(response.status_code, 400)
        self.paiement.refresh_from_db()
        self.assertEqual(self.paiement.statut, "en_attente")
