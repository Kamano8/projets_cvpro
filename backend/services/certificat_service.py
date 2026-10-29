"""Suppression des certificats et de leurs fichiers associés."""


def supprimer_fichier_champ(champ_fichier):
    if champ_fichier and champ_fichier.name:
        try:
            champ_fichier.delete(save=False)
        except OSError:
            pass


def supprimer_diplome_avec_fichiers(diplome):
    supprimer_fichier_champ(diplome.fichier_pdf)
    supprimer_fichier_champ(diplome.qr_code)
    diplome.delete()


def supprimer_formation_avec_fichiers(formation):
    for diplome in formation.diplomes.all():
        supprimer_fichier_champ(diplome.fichier_pdf)
        supprimer_fichier_champ(diplome.qr_code)

    template = formation.template_diplome
    supprimer_fichier_champ(template.logo_organisation)
    supprimer_fichier_champ(template.signature_formateur)
    supprimer_fichier_champ(template.filigrane_image)
    supprimer_fichier_champ(template.fichier_fond)

    formation.delete()
