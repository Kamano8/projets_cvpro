from django.core.mail import EmailMessage
from django.conf import settings

class _FormatSafe(dict):
    """Dictionnaire qui retourne '{clé}' au lieu de lever KeyError pour les clés manquantes."""
    def __missing__(self, key):
        return f'{{{key}}}'

def envoyer_tous_les_emails(formation):
    """
    Envoie par email les certificats générés pour une formation.
    Retourne (count_ok, erreurs) : nombre d'emails envoyés, nombre d'échecs.
    """
    template = formation.template_diplome
    diplomes = formation.diplomes.exclude(fichier_pdf='')

    count = 0
    erreurs = 0
    
    for diplome in diplomes:
        if not diplome.fichier_pdf:
            continue
        if diplome.email_envoye:
            continue

        try:
            variables = _FormatSafe(
                prenom=diplome.etudiant_prenom,
                nom=diplome.etudiant_nom,
                formation=formation.nom,
            )
            subject = template.sujet_email.format_map(variables)
            message = template.corps_email.format_map(variables)

            email = EmailMessage(
                subject,
                message,
                getattr(settings, 'DEFAULT_FROM_EMAIL', 'contact@votresite.com'),
                [diplome.etudiant_email],
            )
            email.attach_file(diplome.fichier_pdf.path)
            email.send()

            diplome.email_envoye = True
            diplome.email_erreur = ''
            diplome.save(update_fields=['email_envoye', 'email_erreur'])
            count += 1
        except Exception as e:
            diplome.email_erreur = str(e)[:499]
            diplome.save(update_fields=['email_erreur'])
            erreurs += 1

    return count, erreurs
