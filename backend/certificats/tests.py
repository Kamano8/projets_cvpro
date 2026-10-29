# Tests unitaires du module certificats
# Couvre : Formation CRUD, DiplomeTemplate, génération Diplome,
# numéro de série unique, QR code, service email, service excel.
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, RequestFactory
from django.urls import reverse
from unittest.mock import patch, MagicMock

from certificats.models import Diplome, DiplomeTemplate, Formation
from services.email_service import envoyer_email_diplome, envoyer_tous_les_emails

User = get_user_model()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def creer_utilisateur(username='formateur', password='testpass123'):
    return User.objects.create_user(username=username, password=password, email=f'{username}@test.com')


def creer_formation(user, nom='Formation Test'):
    formation = Formation.objects.create(formateur=user, nom=nom)
    DiplomeTemplate.objects.create(
        formation=formation,
        mode='predefini',
        nom_modele_html='classique',
        titre_principal='Certificat de Réussite',
        texte_intro='Nous certifions que',
        texte_felicitations='a suivi avec succès la formation',
        mention_formateur='Le Formateur',
        sujet_email='Votre certificat',
        corps_email='Bonjour {prenom}, veuillez trouver votre certificat.',
    )
    return formation


# ---------------------------------------------------------------------------
# Tests Formation
# ---------------------------------------------------------------------------

class FormationModelTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()

    def test_creation_formation(self):
        """Une Formation est créée avec le bon nom et formateur."""
        f = Formation.objects.create(formateur=self.user, nom='Django Avancé')
        self.assertEqual(f.nom, 'Django Avancé')
        self.assertEqual(f.formateur, self.user)

    def test_str_formation(self):
        """__str__ retourne le nom de la formation."""
        f = Formation.objects.create(formateur=self.user, nom='Test Str')
        self.assertEqual(str(f), 'Test Str')

    def test_suppression_formation_cascade_diplomes(self):
        """Supprimer une formation supprime ses diplômes en cascade."""
        formation = creer_formation(self.user)
        Diplome.objects.create(
            formation=formation,
            etudiant_prenom='Alice', etudiant_nom='Martin', etudiant_email='alice@test.com'
        )
        formation.delete()
        self.assertEqual(Diplome.objects.count(), 0)


# ---------------------------------------------------------------------------
# Tests DiplomeTemplate
# ---------------------------------------------------------------------------

class DiplomeTemplateTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()
        self.formation = creer_formation(self.user)

    def test_template_lie_formation(self):
        """Le template est lié à la formation via OneToOne."""
        self.assertIsNotNone(self.formation.template_diplome)
        self.assertEqual(self.formation.template_diplome.formation, self.formation)

    def test_une_seule_formation_par_template(self):
        """On ne peut pas créer deux templates pour la même formation."""
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            DiplomeTemplate.objects.create(
                formation=self.formation,
                mode='predefini',
                nom_modele_html='elegant',
            )


# ---------------------------------------------------------------------------
# Tests Diplome — génération automatique
# ---------------------------------------------------------------------------

class DiplomeModelTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()
        self.formation = creer_formation(self.user)

    def _creer_diplome(self, prenom='Bob', nom='Dupont', email='bob@test.com'):
        return Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom=prenom,
            etudiant_nom=nom,
            etudiant_email=email,
        )

    def test_numero_serie_auto_genere(self):
        """Le numéro de série est auto-généré au format CERT-XXXXXXXX."""
        d = self._creer_diplome()
        self.assertTrue(d.numero_serie.startswith('CERT-'))
        self.assertEqual(len(d.numero_serie), 13)  # "CERT-" + 8 chars

    def test_numero_serie_unique(self):
        """Deux diplômes n'ont pas le même numéro de série."""
        d1 = self._creer_diplome('Alice', 'Martin', 'alice@test.com')
        d2 = self._creer_diplome('Bob', 'Dupont', 'bob@test.com')
        self.assertNotEqual(d1.numero_serie, d2.numero_serie)

    def test_numero_serie_doublon_interdit(self):
        """Forcer un doublon de numéro de série lève une IntegrityError."""
        from django.db import IntegrityError
        d = self._creer_diplome()
        with self.assertRaises(IntegrityError):
            Diplome.objects.create(
                formation=self.formation,
                etudiant_prenom='Autre', etudiant_nom='Autre', etudiant_email='autre@test.com',
                numero_serie=d.numero_serie,
            )

    def test_email_unique_par_formation(self):
        """Un même email ne peut pas avoir deux diplômes dans une formation."""
        from django.db import IntegrityError, transaction
        self._creer_diplome()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._creer_diplome('Bobby', 'Dupont', 'bob@test.com')

    def test_str_diplome(self):
        """__str__ contient prénom et nom."""
        d = self._creer_diplome('Claire', 'Leblanc')
        self.assertIn('Claire', str(d))
        self.assertIn('Leblanc', str(d))

    def test_champs_par_defaut(self):
        """Les champs email_envoye et email_erreur ont les bonnes valeurs par défaut."""
        d = self._creer_diplome()
        self.assertFalse(d.email_envoye)
        self.assertEqual(d.email_erreur, '')


# ---------------------------------------------------------------------------
# Tests service email
# ---------------------------------------------------------------------------

class EmailServiceTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()
        self.formation = creer_formation(self.user)

    def _diplome_avec_pdf(self):
        """Crée un diplôme avec un faux PDF attaché."""
        d = Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom='Emma', etudiant_nom='Petit', etudiant_email='emma@test.com',
        )
        faux_pdf = SimpleUploadedFile('cert.pdf', b'%PDF-1.4 fake', content_type='application/pdf')
        d.fichier_pdf = faux_pdf
        d.save()
        return d

    def test_envoyer_email_sans_pdf_leve_exception(self):
        """envoyer_email_diplome lève ValueError si le diplôme n'a pas de PDF."""
        d = Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom='Sans', etudiant_nom='PDF', etudiant_email='sanspdf@test.com',
        )
        with self.assertRaises(ValueError):
            envoyer_email_diplome(d, self.formation)

    @patch('services.email_service.EmailMessage')
    def test_envoyer_email_diplome_appelle_send(self, mock_email_class):
        """envoyer_email_diplome construit bien l'objet EmailMessage et appelle send()."""
        mock_instance = MagicMock()
        mock_email_class.return_value = mock_instance

        d = self._diplome_avec_pdf()
        envoyer_email_diplome(d, self.formation)

        mock_email_class.assert_called_once()
        mock_instance.attach_file.assert_called_once()
        mock_instance.send.assert_called_once()

    @patch('services.email_service.EmailMessage')
    def test_envoyer_tous_les_emails_retourne_tuple(self, mock_email_class):
        """envoyer_tous_les_emails retourne (int_ok, int_erreurs)."""
        mock_instance = MagicMock()
        mock_email_class.return_value = mock_instance

        d = self._diplome_avec_pdf()
        count, erreurs = envoyer_tous_les_emails(self.formation)

        self.assertIsInstance(count, int)
        self.assertIsInstance(erreurs, int)

    @patch('services.email_service.EmailMessage')
    def test_envoyer_tous_emails_marque_diplome_envoye(self, mock_email_class):
        """Après envoi réussi, diplome.email_envoye passe à True."""
        mock_instance = MagicMock()
        mock_email_class.return_value = mock_instance

        d = self._diplome_avec_pdf()
        envoyer_tous_les_emails(self.formation)

        d.refresh_from_db()
        self.assertTrue(d.email_envoye)


# ---------------------------------------------------------------------------
# Tests service Excel
# ---------------------------------------------------------------------------

class ExcelServiceTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()
        self.formation = creer_formation(self.user)

    def _creer_excel_bytes(self, lignes):
        """Génère un fichier xlsx en mémoire avec les lignes données."""
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(['Prénom', 'Nom', 'Email'])
        for ligne in lignes:
            ws.append(ligne)
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        return SimpleUploadedFile('test.xlsx', buf.read(),
                                  content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    @patch('services.excel_service.generer_pdf_certificat')
    def test_import_excel_cree_diplomes(self, mock_pdf):
        """traiter_excel_et_creer_diplomes crée autant de Diplome que de lignes valides."""
        from services.excel_service import traiter_excel_et_creer_diplomes
        fichier = self._creer_excel_bytes([
            ['Alice', 'Martin', 'alice@test.com'],
            ['Bob', 'Dupont', 'bob@test.com'],
        ])
        count, erreurs = traiter_excel_et_creer_diplomes(fichier, self.formation)
        self.assertEqual(count, 2)
        self.assertEqual(erreurs, [])
        self.assertEqual(Diplome.objects.filter(formation=self.formation).count(), 2)

    @patch('services.excel_service.generer_pdf_certificat')
    def test_import_excel_ligne_incomplete_est_signalee(self, mock_pdf):
        """Une ligne sans email est signalée dans erreurs_lignes."""
        from services.excel_service import traiter_excel_et_creer_diplomes
        fichier = self._creer_excel_bytes([
            ['Alice', 'Martin', ''],   # email manquant
            ['Bob', 'Dupont', 'bob@test.com'],
        ])
        count, erreurs = traiter_excel_et_creer_diplomes(fichier, self.formation)
        self.assertEqual(count, 1)
        self.assertEqual(len(erreurs), 1)

    @patch('services.excel_service.generer_pdf_certificat')
    def test_import_excel_deux_fois_ne_cree_pas_de_doublons(self, mock_pdf):
        """Un réimport du même fichier met à jour les participants existants."""
        from services.excel_service import traiter_excel_et_creer_diplomes
        lignes = [
            ['Alice', 'Martin', 'alice@test.com'],
            ['Bob', 'Dupont', 'bob@test.com'],
        ]
        traiter_excel_et_creer_diplomes(self._creer_excel_bytes(lignes), self.formation)
        count, erreurs = traiter_excel_et_creer_diplomes(self._creer_excel_bytes(lignes), self.formation)

        self.assertEqual(count, 2)
        self.assertEqual(erreurs, [])
        self.assertEqual(Diplome.objects.filter(formation=self.formation).count(), 2)

    @patch('services.excel_service.generer_pdf_certificat')
    def test_import_excel_met_a_jour_et_normalise_email(self, mock_pdf):
        """L'email est normalisé et les informations du participant sont mises à jour."""
        from services.excel_service import traiter_excel_et_creer_diplomes
        traiter_excel_et_creer_diplomes(
            self._creer_excel_bytes([['Alice', 'Martin', 'Alice@Test.com']]),
            self.formation,
        )
        traiter_excel_et_creer_diplomes(
            self._creer_excel_bytes([['Alicia', 'Martin', 'alice@test.com']]),
            self.formation,
        )

        diplome = Diplome.objects.get(formation=self.formation, etudiant_email='alice@test.com')
        self.assertEqual(diplome.etudiant_prenom, 'Alicia')

    @patch('services.excel_service.generer_pdf_certificat')
    def test_import_excel_doublon_dans_le_fichier_est_signale(self, mock_pdf):
        """Deux lignes avec le même email dans un fichier : la seconde est ignorée."""
        from services.excel_service import traiter_excel_et_creer_diplomes
        fichier = self._creer_excel_bytes([
            ['Alice', 'Martin', 'alice@test.com'],
            ['Alice', 'Martin', 'alice@test.com'],
        ])
        count, erreurs = traiter_excel_et_creer_diplomes(fichier, self.formation)

        self.assertEqual(count, 1)
        self.assertEqual(len(erreurs), 1)
        self.assertEqual(Diplome.objects.filter(formation=self.formation).count(), 1)

    def test_exporter_excel_retourne_workbook(self):
        """exporter_diplomes_excel retourne bien un objet Workbook."""
        import openpyxl
        from services.excel_service import exporter_diplomes_excel
        Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom='Test', etudiant_nom='Export', etudiant_email='export@test.com'
        )
        wb = exporter_diplomes_excel(Diplome.objects.all())
        self.assertIsInstance(wb, openpyxl.Workbook)


# ---------------------------------------------------------------------------
# Tests vues HTTP (sécurité)
# ---------------------------------------------------------------------------

class VuesSecuriteTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur()
        self.formation = creer_formation(self.user)
        self.client.login(username='formateur', password='testpass123')

    def test_supprimer_formation_requiert_post(self):
        """La vue supprimer_formation doit refuser les requêtes GET (require_POST)."""
        url = reverse('certificats:supprimer_formation', args=[self.formation.id])
        response = self.client.get(url)
        # require_POST retourne 405 Method Not Allowed
        self.assertEqual(response.status_code, 405)
        # La formation doit toujours exister
        self.assertTrue(Formation.objects.filter(id=self.formation.id).exists())

    def test_regenerer_pdfs_requiert_post(self):
        """La vue regenerer_pdfs doit refuser les requêtes GET."""
        url = reverse('certificats:regenerer_pdfs', args=[self.formation.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_envoyer_email_requiert_post(self):
        """La vue envoyer_certificats_email doit refuser les requêtes GET."""
        url = reverse('certificats:envoyer_certificats_email', args=[self.formation.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_dupliquer_formation_requiert_post(self):
        """La duplication d'une formation doit refuser les requêtes GET."""
        url = reverse('certificats:dupliquer_formation', args=[self.formation.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_choisir_modele_requiert_post(self):
        """Le choix d'un modèle de certificat doit refuser les requêtes GET."""
        url = reverse('certificats:choisir_modele', args=[self.formation.id, 'moderne'])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_vues_necessite_connexion(self):
        """Les vues redirigent vers la page de connexion si l'utilisateur n'est pas connecté."""
        from django.conf import settings
        self.client.logout()
        url = reverse('certificats:details_formation', args=[self.formation.id])
        response = self.client.get(url)
        self.assertIn(response.status_code, [302, 301])
        # Vérifier la redirection vers l'URL de login configurée dans le projet
        login_url = getattr(settings, 'LOGIN_URL', '/accounts/login/')
        self.assertIn(login_url, response['Location'])


# ---------------------------------------------------------------------------
# Tests des actions Formations (formulaires POST)
# ---------------------------------------------------------------------------

class ActionsFormationsTests(TestCase):

    def setUp(self):
        self.user = creer_utilisateur(username='actions')
        self.formation = creer_formation(self.user)
        self.client.login(username='actions', password='testpass123')

    def test_supprimer_diplome_post(self):
        diplome = Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom='Alice', etudiant_nom='Martin', etudiant_email='alice@test.com',
        )
        url = reverse('certificats:supprimer_diplome', args=[self.formation.id, diplome.id])
        response = self.client.post(url)

        self.assertRedirects(response, reverse('certificats:details_formation', args=[self.formation.id]))
        self.assertFalse(Diplome.objects.filter(id=diplome.id).exists())

    @patch('certificats.views.generer_pdf_certificat', return_value=True)
    def test_regenerer_pdfs_post(self, mock_generer):
        Diplome.objects.create(
            formation=self.formation,
            etudiant_prenom='Alice', etudiant_nom='Martin', etudiant_email='alice@test.com',
        )
        url = reverse('certificats:regenerer_pdfs', args=[self.formation.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        mock_generer.assert_called_once()

    @patch('certificats.views.envoyer_tous_les_emails', return_value=(1, 0))
    def test_envoyer_emails_post(self, mock_envoyer):
        url = reverse('certificats:envoyer_certificats_email', args=[self.formation.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        mock_envoyer.assert_called_once_with(self.formation)

    def test_dupliquer_formation_post(self):
        url = reverse('certificats:dupliquer_formation', args=[self.formation.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Formation.objects.filter(formateur=self.user).count(), 2)

    def test_choisir_modele_post(self):
        url = reverse('certificats:choisir_modele', args=[self.formation.id, 'moderne'])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.formation.refresh_from_db()
        self.assertEqual(self.formation.template_diplome.nom_modele_html, 'moderne')

    def test_telecharger_modele_excel(self):
        url = reverse('certificats:telecharger_modele_excel', args=[self.formation.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('spreadsheetml', response['Content-Type'])

    def test_ajouter_diplome_manuel(self):
        url = reverse('certificats:ajouter_diplome', args=[self.formation.id])
        response = self.client.post(url, {
            'prenom': 'Sophie',
            'nom': 'Germain',
            'email': 'sophie.germain@example.com'
        })
        self.assertEqual(response.status_code, 302)
        diplome = Diplome.objects.filter(formation=self.formation, etudiant_email='sophie.germain@example.com').first()
        self.assertIsNotNone(diplome)
        self.assertEqual(diplome.etudiant_prenom, 'Sophie')

    def test_modifier_formation(self):
        url = reverse('certificats:modifier_formation', args=[self.formation.id])
        response = self.client.post(url, {
            'nom': 'Formation Python & IA',
            'date_session': '2026-11-15'
        })
        self.assertEqual(response.status_code, 302)
        self.formation.refresh_from_db()
        self.assertEqual(self.formation.nom, 'Formation Python & IA')

    def test_supprimer_tous_diplomes(self):
        Diplome.objects.create(formation=self.formation, etudiant_prenom='Alice', etudiant_nom='Smith', etudiant_email='alice@example.com')
        Diplome.objects.create(formation=self.formation, etudiant_prenom='Bob', etudiant_nom='Jones', etudiant_email='bob@example.com')
        self.assertEqual(self.formation.diplomes.count(), 2)

        url = reverse('certificats:supprimer_tous_diplomes', args=[self.formation.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.formation.diplomes.count(), 0)
