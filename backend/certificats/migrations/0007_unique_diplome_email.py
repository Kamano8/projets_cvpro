from collections import defaultdict

from django.db import migrations, models


def dedupe_diplomes(apps, schema_editor):
    """Ne garde qu'un diplôme par (formation, email) et normalise les emails."""
    Diplome = apps.get_model('certificats', 'Diplome')

    groupes = defaultdict(list)
    for diplome in Diplome.objects.all().order_by('id'):
        email = (diplome.etudiant_email or '').strip().lower()
        groupes[(diplome.formation_id, email)].append(diplome)

    for (_, email), diplomes in groupes.items():
        gardien = diplomes[0]
        if gardien.etudiant_email != email:
            gardien.etudiant_email = email
            gardien.save(update_fields=['etudiant_email'])

        for doublon in diplomes[1:]:
            if doublon.fichier_pdf:
                doublon.fichier_pdf.delete(save=False)
            if doublon.qr_code:
                doublon.qr_code.delete(save=False)
            doublon.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('certificats', '0006_diplome_numero_serie_unique'),
    ]

    operations = [
        migrations.RunPython(dedupe_diplomes, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='diplome',
            constraint=models.UniqueConstraint(
                fields=('formation', 'etudiant_email'),
                name='unique_diplome_email_par_formation',
            ),
        ),
    ]
