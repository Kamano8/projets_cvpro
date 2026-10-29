# -*- coding: utf-8 -*-
"""
Commande quotidienne : Génération et préparation des codes de secours WhatsApp pour les administrateurs.
Usage : python manage.py envoyer_code_secours_whatsapp
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from gestion.models import ParametresSite, JournalAudit
from gestion.views_auth import obtenir_ou_generer_code_quotidien, obtenir_lien_whatsapp_code_secours

Utilisateur = get_user_model()


class Command(BaseCommand):
    help = "Génère et prépare le code de secours 2FA quotidien envoyé sur WhatsApp pour l'administrateur"

    def handle(self, *args, **options):
        params = ParametresSite.get_solo()
        admins = Utilisateur.objects.filter(is_active=True).exclude(role_admin='utilisateur')

        if not admins.exists():
            self.stdout.write(self.style.WARNING("Aucun compte administrateur trouvé."))
            return

        self.stdout.write(self.style.SUCCESS(f"Traitement des codes de secours pour {admins.count()} administrateur(s)..."))

        for admin in admins:
            code = obtenir_ou_generer_code_quotidien(admin)
            lien = obtenir_lien_whatsapp_code_secours(admin, code)

            # Consigner dans le Journal d'Audit
            JournalAudit.objects.create(
                utilisateur=admin,
                action='autre',
                module='auth',
                description=f"Génération automatique du code de secours quotidien pour WhatsApp ({admin.username})",
                statut='succes'
            )

            self.stdout.write(
                f"[OK] Admin: {admin.username} | Code du jour: {code} | WhatsApp: {params.numero_whatsapp}\n"
                f"     Lien direct: {lien}\n"
            )

        self.stdout.write(self.style.SUCCESS("Opération quotidienne terminée avec succès."))
