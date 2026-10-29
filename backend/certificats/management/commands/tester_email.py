import sys
import smtplib
import socket
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


class Command(BaseCommand):
    help = "Teste la configuration et l'envoi reel d'emails (SMTP / Console)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--destinataire',
            type=str,
            help="Adresse email de destination pour le test d'envoi reel.",
            default=None,
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("\n" + "=" * 60))
        self.stdout.write(self.style.MIGRATE_HEADING("   DIAGNOSTIC & TEST D'ENVOI D'EMAILS VALORAPRO"))
        self.stdout.write(self.style.MIGRATE_HEADING("=" * 60 + "\n"))

        backend = getattr(settings, 'EMAIL_BACKEND', '')
        host = getattr(settings, 'EMAIL_HOST', '')
        port = getattr(settings, 'EMAIL_PORT', 587)
        use_tls = getattr(settings, 'EMAIL_USE_TLS', False)
        use_ssl = getattr(settings, 'EMAIL_USE_SSL', False)
        user = getattr(settings, 'EMAIL_HOST_USER', '')
        pwd = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', '')

        destinataire = options['destinataire'] or user

        self.stdout.write(f"- EMAIL_BACKEND      : {backend}")
        self.stdout.write(f"- EMAIL_HOST         : {host}")
        self.stdout.write(f"- EMAIL_PORT         : {port}")
        self.stdout.write(f"- EMAIL_USE_TLS      : {use_tls}")
        self.stdout.write(f"- EMAIL_USE_SSL      : {use_ssl}")
        self.stdout.write(f"- EMAIL_HOST_USER    : {user or '(non renseigne)'}")
        self.stdout.write(f"- EMAIL_HOST_PASSWORD: {'*' * len(pwd)} ({len(pwd)} caracteres)")
        self.stdout.write(f"- DEFAULT_FROM_EMAIL : {from_email}")
        self.stdout.write(f"- Destinataire test  : {destinataire}\n")

        if 'console' in backend.lower():
            self.stdout.write(self.style.WARNING("[!] Le backend actuel est configure en mode 'Console'."))
            self.stdout.write("Les emails ne partiront pas sur Internet mais seront affiches dans la console.")
            self.stdout.write("Pour envoyer de vrais emails, activez dans le fichier .env :")
            self.stdout.write("EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend\n")

        # Test connexion SMTP si le backend est SMTP
        if 'smtp' in backend.lower():
            self.stdout.write("[1/3] Test de la connectivite reseau au serveur SMTP...")
            try:
                sock = socket.create_connection((host, port), timeout=10)
                sock.close()
                self.stdout.write(self.style.SUCCESS(f"  [OK] Port {port} accessible sur {host}."))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  [ERREUR] Impossible de joindre {host}:{port} ({e})"))
                self.stdout.write(self.style.WARNING("  Astuce : Verifiez votre connexion Internet ou votre pare-feu/antivirus.\n"))
                return

            self.stdout.write("[2/3] Test d'authentification SMTP...")
            try:
                if use_ssl:
                    server = smtplib.SMTP_SSL(host, port, timeout=15)
                else:
                    server = smtplib.SMTP(host, port, timeout=15)
                    server.ehlo()
                    if use_tls:
                        server.starttls()
                        server.ehlo()

                server.login(user, pwd)
                server.quit()
                self.stdout.write(self.style.SUCCESS("  [OK] Authentification SMTP reussie avec succes !"))
            except smtplib.SMTPAuthenticationError as e:
                self.stdout.write(self.style.ERROR(f"  [ERREUR] Echec d'authentification SMTP (code {e.smtp_code}) : {e.smtp_error}"))
                self.stdout.write(self.style.WARNING(
                    "\n  Pour Gmail :\n"
                    "  1. Verifiez que la validation en 2 etapes est activee sur votre compte Google.\n"
                    "  2. Generez un Mot de passe d'application sur : https://myaccount.google.com/apppasswords\n"
                    "  3. Copiez le code de 16 lettres dans EMAIL_HOST_PASSWORD du fichier .env sans faute de frappe.\n"
                ))
                return
            except smtplib.SMTPServerDisconnected as e:
                self.stdout.write(self.style.ERROR(f"  [ERREUR] Connexion fermee par le serveur : {e}"))
                self.stdout.write(self.style.WARNING(
                    "\n  Pour Gmail :\n"
                    "  Google ferme la connexion lorsque le mot de passe d'application est rejete (535 Bad Credentials).\n"
                    "  Creez un nouveau mot de passe d'application sur : https://myaccount.google.com/apppasswords\n"
                ))
                return
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  [ERREUR] Erreur SMTP : {e}"))
                return

        # Envoi effectif de l'email via Django
        if not destinataire:
            self.stdout.write(self.style.ERROR("[ERREUR] Aucun destinataire specifie. Ajoutez --destinataire votre@email.com"))
            return

        self.stdout.write(f"[3/3] Envoi d'un email de test a {destinataire}...")
        sujet = f"Test de configuration Email ValoraPro - {timezone.now().strftime('%d/%m/%Y %H:%M:%S')}"
        corps = (
            "Bonjour,\n\n"
            "Ce message confirme que votre serveur ValoraPro est correctement configure "
            "pour envoyer de vrais emails par SMTP.\n\n"
            f"- Serveur SMTP : {host}:{port}\n"
            f"- Expediteur : {from_email}\n"
            f"- Horodatage : {timezone.now().strftime('%d/%m/%Y a %H:%M:%S UTC')}\n\n"
            "Bravo, votre systeme de messagerie est operationnel pour le deploiement !\n\n"
            "L'equipe ValoraPro"
        )

        try:
            nb = send_mail(
                sujet,
                corps,
                from_email,
                [destinataire],
                fail_silently=False,
            )
            if nb > 0:
                self.stdout.write(self.style.SUCCESS(f"\n[SUCCES] L'email de test a bien ete envoye a {destinataire}."))
                self.stdout.write("Verifiez votre boite de reception (et spams si necessaire).\n")
            else:
                self.stdout.write(self.style.WARNING("\n[!] Aucun email n'a ete envoye (backend retour 0)."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n[ERREUR] Lors de l'envoi Django : {e}\n"))
