"""
Sérialiseurs — App Comptes (authentification)
=============================================
Gère : inscription, connexion (JWT), profil utilisateur.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()


class InscriptionSerializer(serializers.ModelSerializer):
    """Sérialiseur pour créer un nouveau compte utilisateur."""

    password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, style={'input_type': 'password'}, label="Confirmer le mot de passe")

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'password', 'password2',
        ]
        extra_kwargs = {
            'email': {'required': True},
            'first_name': {'required': True},
            'last_name': {'required': True},
        }

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Un compte avec cet email existe déjà.")
        return value.lower()

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password2'):
            raise serializers.ValidationError({"password2": "Les mots de passe ne correspondent pas."})
        try:
            validate_password(attrs['password'])
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            password=validated_data['password'],
        )
        return user


class ProfilUtilisateurSerializer(serializers.ModelSerializer):
    """Sérialiseur pour lire et modifier le profil de l'utilisateur connecté."""

    nb_cvs = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'telephone', 'adresse', 'ville', 'code_postal', 'pays',
            'date_naissance', 'est_premium', 'date_inscription',
            'nb_cvs',
        ]
        read_only_fields = ['id', 'username', 'est_premium', 'date_inscription', 'nb_cvs']

    def get_nb_cvs(self, obj):
        return obj.cvs.count()


class ChangerMotDePasseSerializer(serializers.Serializer):
    """Sérialiseur pour changer le mot de passe en vérifiant l'ancien."""

    ancien_password = serializers.CharField(required=True, style={'input_type': 'password'})
    nouveau_password = serializers.CharField(required=True, min_length=8, style={'input_type': 'password'})
    confirmation = serializers.CharField(required=True, style={'input_type': 'password'})

    def validate(self, attrs):
        if attrs['nouveau_password'] != attrs['confirmation']:
            raise serializers.ValidationError({"confirmation": "Les mots de passe ne correspondent pas."})
        try:
            validate_password(attrs['nouveau_password'])
        except DjangoValidationError as e:
            raise serializers.ValidationError({"nouveau_password": list(e.messages)})
        return attrs
