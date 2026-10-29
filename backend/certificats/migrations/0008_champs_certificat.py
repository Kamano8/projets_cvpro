import uuid

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('certificats', '0007_unique_diplome_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='formation',
            name='organisme',
            field=models.CharField(blank=True, default='', max_length=255, verbose_name='Organisme / formateur'),
        ),
        migrations.AddField(
            model_name='formation',
            name='date_delivrance',
            field=models.DateField(blank=True, null=True, verbose_name='Date de délivrance'),
        ),
        migrations.AddField(
            model_name='formation',
            name='duree',
            field=models.CharField(blank=True, default='', max_length=100, verbose_name='Durée de la formation'),
        ),
        migrations.AddField(
            model_name='formation',
            name='date_debut',
            field=models.DateField(blank=True, null=True, verbose_name='Date de début de session'),
        ),
        migrations.AddField(
            model_name='formation',
            name='date_fin',
            field=models.DateField(blank=True, null=True, verbose_name='Date de fin de session'),
        ),
        migrations.AddField(
            model_name='formation',
            name='programme',
            field=models.TextField(blank=True, default='', verbose_name='Programme / modules suivis'),
        ),
        migrations.AddField(
            model_name='formation',
            name='mention_defaut',
            field=models.CharField(blank=True, default='', max_length=100, verbose_name='Mention par défaut'),
        ),
        migrations.AddField(
            model_name='formation',
            name='prefixe_numero',
            field=models.CharField(default='VP', max_length=10, verbose_name='Préfixe du numéro de certificat'),
        ),
        migrations.AddField(
            model_name='formation',
            name='compteur_certificats',
            field=models.PositiveIntegerField(default=0, verbose_name='Compteur séquentiel de certificats'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='cachet_organisme',
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to='certificats/cachets/',
                verbose_name="Cachet / tampon de l'organisme",
            ),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_dates_session',
            field=models.BooleanField(default=True, verbose_name='Inclure les dates de session'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_cachet',
            field=models.BooleanField(default=True, verbose_name='Inclure le cachet'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_logo',
            field=models.BooleanField(default=True, verbose_name='Inclure le logo'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_numero_certificat',
            field=models.BooleanField(default=True, verbose_name='Inclure le numéro de certificat'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_mention',
            field=models.BooleanField(default=False, verbose_name='Ajouter la mention'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_date_naissance',
            field=models.BooleanField(default=False, verbose_name='Ajouter la date de naissance'),
        ),
        migrations.AddField(
            model_name='diplometemplate',
            name='afficher_programme',
            field=models.BooleanField(default=False, verbose_name='Ajouter le programme'),
        ),
        migrations.AlterField(
            model_name='diplometemplate',
            name='afficher_duree',
            field=models.BooleanField(default=True, verbose_name='Inclure la durée'),
        ),
        migrations.AlterField(
            model_name='diplometemplate',
            name='afficher_note',
            field=models.BooleanField(default=False, verbose_name='Ajouter la note / score'),
        ),
        migrations.AlterField(
            model_name='diplometemplate',
            name='afficher_qrcode',
            field=models.BooleanField(default=True, verbose_name='Afficher QR Code'),
        ),
        migrations.AddField(
            model_name='diplome',
            name='uuid_certificat',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name='UUID de vérification'),
        ),
        migrations.AddField(
            model_name='diplome',
            name='numero_certificat',
            field=models.CharField(blank=True, max_length=40, verbose_name='Numéro de certificat lisible'),
        ),
    ]
