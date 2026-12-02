"""
Tests unitaires et de sécurité pour l'Espace de Gestion CVPro (Phase 1).
Vérifie :
- L'immutabilité du journal d'audit
- Le comportement singleton et cache de ParametresSite
- Le contrôle d'accès strict (RBAC) côté serveur
- La protection 2FA (TOTP)
- Le honeypot sur l'ancienne URL /admin/
"""

import pyotp
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import ParametresSite, JournalAudit, CLE_CACHE_PARAMETRES

Utilisateur = get_user_model()


class ParametresSiteTests(TestCase):
    def setUp(self):
        cache.clear()
        self.params = ParametresSite.get_solo()

    def test_singleton_toujours_pk_1(self):
        """Vérifie que ParametresSite reste toujours un singleton avec pk=1."""
        p2 = ParametresSite(nom_site="Autre Nom")
        p2.save()
        self.assertEqual(p2.pk, 1)
        self.assertEqual(ParametresSite.objects.count(), 1)
        self.assertEqual(ParametresSite.get_solo().nom_site, "Autre Nom")

    def test_interdiction_suppression(self):
        """Vérifie qu'il est impossible de supprimer les paramètres."""
        with self.assertRaises(ValidationError):
            self.params.delete()

    def test_lien_whatsapp_web_format(self):
        """Vérifie la construction automatique du lien wa.me conforme E.164."""
        self.params.numero_whatsapp = "+33612345678"
        self.params.message_whatsapp_predefini = "Bonjour CVPro"
        self.params.canal_whatsapp_actif = True
        self.params.save()

        lien = self.params.lien_whatsapp_web
        self.assertIn("https://wa.me/33612345678", lien)
        self.assertIn("Bonjour%20CVPro", lien)

        # Si désactivé, le lien doit être vide
        self.params.canal_whatsapp_actif = False
        self.assertEqual(self.params.lien_whatsapp_web, "")


class JournalAuditTests(TestCase):
    def setUp(self):
        self.user = Utilisateur.objects.create_user(
            username='admin_test',
            email='admin@test.com',
            password='TestPassword123!',
            role_admin=Utilisateur.ROLE_SUPER_ADMIN
        )

    def test_creation_audit(self):
        """Vérifie la création réussie d'une trace d'audit."""
        entree = JournalAudit.objects.create(
            utilisateur=self.user,
            action='connexion_admin',
            module='auth',
            description="Connexion de test",
            ip_adresse='127.0.0.1',
            statut='succes'
        )
        self.assertIsNotNone(entree.pk)
        self.assertEqual(entree.action, 'connexion_admin')

    def test_journal_immuable_interdiction_modification(self):
        """Garantit qu'une entrée d'audit ne peut jamais être modifiée (anti-fraude)."""
        entree = JournalAudit.objects.create(
            utilisateur=self.user,
            action='scan_securite',
            module='securite',
            description="Scan initial",
            statut='succes'
        )
        entree.description = "Tentative d'altération"
        with self.assertRaises(ValidationError):
            entree.save()

    def test_journal_immuable_interdiction_suppression(self):
        """Garantit qu'une entrée d'audit ne peut jamais être supprimée."""
        entree = JournalAudit.objects.create(
            utilisateur=self.user,
            action='scan_securite',
            module='securite',
            description="Trace indélébile",
            statut='succes'
        )
        with self.assertRaises(ValidationError):
            entree.delete()


class PermissionsGestionTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # 1. Utilisateur standard (aucun droit admin)
        self.user_normal = Utilisateur.objects.create_user(
            username='user_normal',
            email='user@test.com',
            password='PasswordNormal123!',
            role_admin=Utilisateur.ROLE_UTILISATEUR
        )

        # 2. Agent de support
        self.user_support = Utilisateur.objects.create_user(
            username='user_support',
            email='support@test.com',
            password='PasswordSupport123!',
            role_admin=Utilisateur.ROLE_SUPPORT,
            totp_active=True,
            totp_secret=pyotp.random_base32()
        )

        # 3. Super administrateur
        self.super_admin = Utilisateur.objects.create_user(
            username='super_admin',
            email='super@test.com',
            password='PasswordSuper123!',
            role_admin=Utilisateur.ROLE_SUPER_ADMIN,
            totp_active=True,
            totp_secret=pyotp.random_base32()
        )

        # 4. Utilisateur suspendu
        self.user_suspendu = Utilisateur.objects.create_user(
            username='user_suspendu',
            email='suspendu@test.com',
            password='PasswordSuspendu123!',
            role_admin=Utilisateur.ROLE_SUPER_ADMIN,
            est_suspendu=True
        )

    def test_anonyme_redirige_vers_connexion(self):
        """Un visiteur non connecté est redirigé vers /gestion/connexion/."""
        response = self.client.get(reverse('gestion:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('gestion:connexion'), response.url)

    def test_utilisateur_normal_interdit_403(self):
        """Un utilisateur normal ne peut JAMAIS accéder à /gestion/ (HTTP 403)."""
        self.client.force_login(self.user_normal)
        response = self.client.get(reverse('gestion:dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_utilisateur_suspendu_interdit(self):
        """Un administrateur suspendu est immédiatement bloqué."""
        self.client.force_login(self.user_suspendu)
        response = self.client.get(reverse('gestion:dashboard'))
        # Redirigé vers connexion avec message d'erreur
        self.assertEqual(response.status_code, 302)

    def test_admin_sans_2fa_redirige_vers_totp(self):
        """Un administrateur connecté sans session 2FA validée est redirigé vers /gestion/2fa/."""
        self.client.force_login(self.super_admin)
        response = self.client.get(reverse('gestion:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('gestion:verification_2fa'), response.url)

    def test_admin_avec_2fa_acces_autorise(self):
        """Un super-admin avec session 2FA validée accède au tableau de bord."""
        self.client.force_login(self.super_admin)
        session = self.client.session
        session['admin_2fa_verifie'] = True
        session.save()

        response = self.client.get(reverse('gestion:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tableau de Bord CVPro")

    def test_support_interdit_sur_parametres_site(self):
        """Un agent de support ne peut PAS accéder aux Paramètres du site (Super Admin requis)."""
        self.client.force_login(self.user_support)
        session = self.client.session
        session['admin_2fa_verifie'] = True
        session.save()

        response = self.client.get(reverse('gestion:parametres'))
        self.assertEqual(response.status_code, 403)

    def test_super_admin_acces_parametres_site(self):
        """Le Super Administrateur peut accéder et modifier les paramètres."""
        self.client.force_login(self.super_admin)
        session = self.client.session
        session['admin_2fa_verifie'] = True
        session.save()

        response = self.client.get(reverse('gestion:parametres'))
        self.assertEqual(response.status_code, 200)

    def test_piege_admin_honeypot(self):
        """L'ancienne URL /admin/ piège les sondes (404 + trace dans JournalAudit)."""
        nb_avant = JournalAudit.objects.filter(action='tentative_intrusion').count()
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 404)
        nb_apres = JournalAudit.objects.filter(action='tentative_intrusion').count()
        self.assertEqual(nb_apres, nb_avant + 1)


class Phase3SupportEtCommunicationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.user_client = Utilisateur.objects.create_user(
            username='client1', email='client1@test.com', password='Password123!',
            role_admin=Utilisateur.ROLE_UTILISATEUR
        )
        self.admin_support = Utilisateur.objects.create_user(
            username='support_agent', email='support@test.com', password='Password123!',
            role_admin=Utilisateur.ROLE_SUPPORT
        )

    def test_soumission_ticket_public_succes(self):
        """Un utilisateur ou visiteur peut déposer un ticket légitime."""
        url = reverse('gestion:creer_ticket_public')
        data = {
            'nom': 'Jean Test',
            'email': 'jean@test.com',
            'sujet': 'Besoin d aide export',
            'type_demande': 'question',
            'message': 'Bonjour, comment exporter mon CV en PDF ?',
            'website_hp': '', # honeypot vide = légitime
        }
        res = self.client.post(url, data, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        json_data = res.json()
        self.assertTrue(json_data['succes'])
        
        from .models import TicketSupport
        self.assertTrue(TicketSupport.objects.filter(email_demandeur='jean@test.com').exists())

    def test_piege_honeypot_anti_spam(self):
        """Un robot remplissant le champ piège website_hp ne crée pas de ticket réel."""
        from .models import TicketSupport
        url = reverse('gestion:creer_ticket_public')
        data = {
            'nom': 'Spam Bot',
            'email': 'bot@spam.com',
            'sujet': 'Cheap meds',
            'type_demande': 'autre',
            'message': 'Buy cheap crypto now',
            'website_hp': 'http://spamsite.com', # robot détecté
        }
        res = self.client.post(url, data, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        self.assertFalse(TicketSupport.objects.filter(email_demandeur='bot@spam.com').exists())

    def test_permissions_support_tickets_admin(self):
        """Un utilisateur normal ne peut pas accéder à /gestion/support/ (403), l'admin support y a accès."""
        # Utilisateur standard -> 403
        self.client.force_login(self.user_client)
        session = self.client.session
        session['admin_2fa_verifie'] = True
        session.save()
        res_user = self.client.get(reverse('gestion:liste_tickets'))
        self.assertEqual(res_user.status_code, 403)

        # Agent support -> 200
        self.client.force_login(self.admin_support)
        session = self.client.session
        session['admin_2fa_verifie'] = True
        session.save()
        res_support = self.client.get(reverse('gestion:liste_tickets'))
        self.assertEqual(res_support.status_code, 200)

    def test_substitution_variables_campagne(self):
        """Vérifie le remplacement dynamique des balises {prenom}, {nom}, {site_nom}."""
        from .views_campagnes import personnaliser_message
        self.user_client.first_name = "Alice"
        self.user_client.last_name = "Dubois"
        self.user_client.save()

        modele = "Bonjour {prenom} {nom}, bienvenue sur {site_nom} !"
        rendu = personnaliser_message(modele, self.user_client, site_nom="CVPro")
        self.assertEqual(rendu, "Bonjour Alice Dubois, bienvenue sur CVPro !")


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='CVPro <noreply@example.test>',
)
class AdminPasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = Utilisateur.objects.create_user(
            username='reset_admin',
            email='reset-admin@example.test',
            password='OldStrongPassword123!',
            is_staff=True,
            is_superuser=True,
            role_admin=Utilisateur.ROLE_SUPER_ADMIN,
        )
        self.user = Utilisateur.objects.create_user(
            username='reset_user',
            email='reset-user@example.test',
            password='OldStrongPassword123!',
        )

    def test_connexion_affiche_le_lien_mot_de_passe_oublie(self):
        response = self.client.get(reverse('gestion:connexion'))

        self.assertContains(response, reverse('gestion:password_reset'))
        self.assertContains(response, 'Mot de passe oublié')

    def test_reset_envoie_un_lien_seulement_a_un_admin(self):
        response = self.client.post(
            reverse('gestion:password_reset'),
            {'email': self.admin.email},
        )

        self.assertRedirects(response, reverse('gestion:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.admin.username, mail.outbox[0].body)
        self.assertIn('/gestion/mot-de-passe/reinitialiser/', mail.outbox[0].body)

    def test_adresse_inconnue_et_compte_non_admin_ne_sont_pas_reveles(self):
        url = reverse('gestion:password_reset')
        inconnu = self.client.post(url, {'email': 'absent@example.test'})
        non_admin = self.client.post(url, {'email': self.user.email})

        self.assertEqual(inconnu.status_code, 302)
        self.assertEqual(inconnu['Location'], non_admin['Location'])
        self.assertEqual(inconnu['Location'], reverse('gestion:password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)

    def test_lien_valide_change_le_mot_de_passe_et_est_a_usage_unique(self):
        uid = urlsafe_base64_encode(force_bytes(self.admin.pk))
        token = default_token_generator.make_token(self.admin)
        url = reverse(
            'gestion:password_reset_confirm',
            kwargs={'uidb64': uid, 'token': token},
        )
        response = self.client.get(url)
        self.assertRedirects(
            response,
            reverse('gestion:password_reset_confirm', kwargs={'uidb64': uid, 'token': 'set-password'}),
        )

        response = self.client.post(reverse(
            'gestion:password_reset_confirm',
            kwargs={'uidb64': uid, 'token': 'set-password'},
        ), {
            'new_password1': 'NewSecurePassword987!X',
            'new_password2': 'NewSecurePassword987!X',
        })

        self.assertRedirects(response, reverse('gestion:password_reset_complete'))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password('NewSecurePassword987!X'))
        self.assertFalse(default_token_generator.check_token(self.admin, token))

