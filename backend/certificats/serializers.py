"""
Sérialiseurs — App Certificats
================================
Formation, DiplomeTemplate, Diplome
"""

from rest_framework import serializers
from .models import Formation, DiplomeTemplate, Diplome


class DiplomeTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiplomeTemplate
        fields = [
            'id', 'formation', 'mode', 'nom_modele_html',
            'titre_principal', 'texte_intro', 'texte_felicitations',
            'mention_formateur', 'mention_bas_de_page',
            'afficher_duree', 'afficher_dates_session', 'afficher_cachet',
            'afficher_logo', 'afficher_numero_certificat',
            'afficher_note', 'afficher_mention', 'afficher_date_naissance',
            'afficher_programme', 'afficher_qrcode',
            'sujet_email', 'corps_email',
            'couleur_principale', 'couleur_secondaire', 'couleur_entete',
            'couleur_fond', 'police', 'taille_police', 'espacement_ligne', 'marges',
            'filigrane_texte',
        ]
        read_only_fields = ['id']


class DiplomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Diplome
        fields = [
            'id', 'formation', 'etudiant_prenom', 'etudiant_nom', 'etudiant_email',
            'donnees', 'fichier_pdf', 'email_envoye', 'email_erreur',
            'numero_serie', 'uuid_certificat', 'numero_certificat', 'qr_code', 'date_generation',
        ]
        read_only_fields = [
            'id', 'fichier_pdf', 'email_envoye', 'email_erreur',
            'numero_serie', 'uuid_certificat', 'numero_certificat', 'qr_code', 'date_generation',
        ]


class FormationListSerializer(serializers.ModelSerializer):
    """Sérialiseur léger pour la liste des formations."""
    nb_diplomes = serializers.SerializerMethodField()

    class Meta:
        model = Formation
        fields = ['id', 'nom', 'organisme', 'date_session', 'date_creation', 'date_modification', 'nb_diplomes']
        read_only_fields = ['id', 'date_creation', 'date_modification', 'nb_diplomes']

    def get_nb_diplomes(self, obj):
        return obj.diplomes.count()


class FormationDetailSerializer(serializers.ModelSerializer):
    """Sérialiseur complet avec template et diplômes imbriqués."""
    diplomes = DiplomeSerializer(many=True, read_only=True)
    template_diplome = DiplomeTemplateSerializer(read_only=True)

    class Meta:
        model = Formation
        fields = [
            'id', 'formateur', 'nom', 'organisme', 'date_session',
            'date_delivrance', 'duree', 'date_debut', 'date_fin', 'programme',
            'date_creation', 'date_modification',
            'template_diplome', 'diplomes',
        ]
        read_only_fields = ['id', 'formateur', 'date_creation', 'date_modification', 'template_diplome', 'diplomes']


class FormationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Formation
        fields = ['nom', 'date_session']
