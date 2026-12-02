from django.test import TestCase, Client
from django.test import override_settings
from django.core import mail
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from comptes.forms import InscriptionForm

Utilisateur = get_user_model()


class UtilisateurModelTests(TestCase):
    """Tests unitaires sur le modèle Utilisateur étendu."""

    def test_creation_utilisateur(self):
        user = Utilisateur.objects.create_user(
            username='amadou_dev',
            email='amadou@test.com',
            password='Password123!',
            first_name='Amadou',
            last_name='Kamano',
            telephone='+33612345678',
            ville='Paris',
            pays='France'
        )
        self.assertEqual(user.username, 'amadou_dev')
        self.assertEqual(user.email, 'amadou@test.com')
        self.assertEqual(user.telephone, '+33612345678')
        self.assertFalse(user.est_premium)
        self.assertIn('Amadou Kamano (amadou_dev)', str(user))


class InscriptionFormTests(TestCase):
    """Tests du formulaire d'inscription."""

    def setUp(self):
        Utilisateur.objects.create_user(
            username='existant',
            email='existant@test.com',
            password='Password123!'
        )

    def test_formulaire_valide(self):
        form_data = {
            'username': 'nouveau_user',
            'email': 'nouveau@test.com',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        }
        form = InscriptionForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_email_doublon_rejete(self):
        form_data = {
            'username': 'autre_user',
            'email': 'EXISTANT@test.com',
            'password': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        }
        form = InscriptionForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)


class ComptesVuesTests(TestCase):
    """Tests des vues web d'authentification et de profil."""

    def setUp(self):
        self.client = Client()
        self.user = Utilisateur.objects.create_user(
            username='user_test',
            email='user@test.com',
            password='InitialPassword123!',
            first_name='Jean',
            last_name='Valjean'
        )
        self.autre_user = Utilisateur.objects.create_user(
            username='deuxieme_user',
            email='deuxieme@test.com',
            password='Password123!'
        )

    def test_deconnexion_get_autorisee(self):
        """Vérifie que la déconnexion par GET ne renvoie plus d'erreur 405."""
        self.client.force_login(self.user)
        response = self.client.get(reverse('comptes:deconnexion'))
        self.assertEqual(response.status_code, 302)
        # L'utilisateur doit être déconnecté
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_profil_necessite_connexion(self):
        """L'accès au profil sans être connecté redirige vers la page de login."""
        response = self.client.get(reverse('comptes:profil'))
        self.assertEqual(response.status_code, 302)

    def test_profil_affichage_succes(self):
        """L'utilisateur connecté peut afficher son profil avec le template profil.html."""
        self.client.force_login(self.user)
        response = self.client.get(reverse('comptes:profil'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'comptes/profil.html')
        self.assertContains(response, 'user@test.com')

    def test_profil_mise_a_jour_coordonnees(self):
        """L'utilisateur peut modifier ses coordonnées personnelles."""
        self.client.force_login(self.user)
        post_data = {
            'action': 'infos',
            'first_name': 'Jean-René',
            'last_name': 'Valjean',
            'email': 'jean.rene@test.com',
            'telephone': '0102030405',
            'ville': 'Lyon',
            'pays': 'France',
        }
        response = self.client.post(reverse('comptes:profil'), post_data)
        self.assertEqual(response.status_code, 302)

        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Jean-René')
        self.assertEqual(self.user.email, 'jean.rene@test.com')
        self.assertEqual(self.user.telephone, '0102030405')
        self.assertEqual(self.user.ville, 'Lyon')

    def test_profil_email_doublon_rejete(self):
        """Le changement d'email vers un email déjà pris est rejeté."""
        self.client.force_login(self.user)
        post_data = {
            'action': 'infos',
            'email': 'deuxieme@test.com',  # Déjà pris par autre_user
        }
        response = self.client.post(reverse('comptes:profil'), post_data)
        self.assertEqual(response.status_code, 200)  # Re-rend la page avec message d'erreur
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'user@test.com')  # Pas modifié

    def test_profil_changement_mot_de_passe_succes(self):
        """Changement de mot de passe réussi avec vérification de l'ancien."""
        self.client.force_login(self.user)
        post_data = {
            'action': 'password',
            'ancien_password': 'InitialPassword123!',
            'password': 'NouveauPassword123!',
            'password_confirm': 'NouveauPassword123!',
        }
        response = self.client.post(reverse('comptes:profil'), post_data)
        self.assertEqual(response.status_code, 302)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NouveauPassword123!'))

    def test_profil_changement_mot_de_passe_ancien_invalide(self):
        """Le changement échoue si l'ancien mot de passe est faux."""
        self.client.force_login(self.user)
        post_data = {
            'action': 'password',
            'ancien_password': 'MauvaisPassword!',
            'password': 'NouveauPassword123!',
            'password_confirm': 'NouveauPassword123!',
        }
        response = self.client.post(reverse('comptes:profil'), post_data)
        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('InitialPassword123!'))

    def test_connexion_affiche_le_lien_mot_de_passe_oublie(self):
        response = self.client.get(reverse('comptes:connexion'))

        self.assertContains(response, reverse('comptes:password_reset'))
        self.assertContains(response, 'Mot de passe oublié')

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='CVPro <noreply@example.test>',
    )
    def test_reset_mot_de_passe_envoie_un_lien_sans_confirmer_le_compte(self):
        response = self.client.post(
            reverse('comptes:password_reset'),
            {'email': self.user.email},
        )

        self.assertRedirects(response, reverse('comptes:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.user.username, mail.outbox[0].body)
        self.assertIn('/comptes/mot-de-passe/reinitialiser/', mail.outbox[0].body)

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        DEFAULT_FROM_EMAIL='CVPro <noreply@example.test>',
    )
    def test_reset_inconnu_ne_revele_pas_si_le_compte_existe(self):
        url = reverse('comptes:password_reset')
        inconnu = self.client.post(url, {'email': 'absent@example.test'})
        connu = self.client.post(url, {'email': self.user.email})

        self.assertEqual(inconnu['Location'], connu['Location'])
        self.assertEqual(inconnu['Location'], reverse('comptes:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)


class ComptesAPITests(TestCase):
    """Tests des endpoints REST API du module comptes."""

    def setUp(self):
        self.api_client = APIClient()
        self.user = Utilisateur.objects.create_user(
            username='api_user',
            email='api@test.com',
            password='ApiPassword123!',
            first_name='Api',
            last_name='User'
        )

    def test_api_inscription(self):
        payload = {
            'username': 'client_drf',
            'email': 'client@drf.com',
            'first_name': 'Client',
            'last_name': 'Drf',
            'password': 'DrfPassword123!',
            'password2': 'DrfPassword123!',
        }
        response = self.api_client.post('/api/v1/auth/inscription/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])

    def test_api_profil_lecture_et_modification(self):
        self.api_client.force_authenticate(user=self.user)

        # GET profil
        res_get = self.api_client.get('/api/v1/auth/profil/')
        self.assertEqual(res_get.status_code, status.HTTP_200_OK)
        self.assertEqual(res_get.data['data']['username'], 'api_user')

        # PATCH profil
        patch_payload = {'ville': 'Bordeaux', 'telephone': '0556000000'}
        res_patch = self.api_client.patch('/api/v1/auth/profil/', patch_payload, format='json')
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.ville, 'Bordeaux')
        self.assertEqual(self.user.telephone, '0556000000')

    def test_api_changer_password(self):
        self.api_client.force_authenticate(user=self.user)
        payload = {
            'ancien_password': 'ApiPassword123!',
            'nouveau_password': 'NouveauSuperPass123!',
            'confirmation': 'NouveauSuperPass123!',
        }
        response = self.api_client.post('/api/v1/auth/changer-password/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data['data'])

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NouveauSuperPass123!'))
