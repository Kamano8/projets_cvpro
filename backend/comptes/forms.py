from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Utilisateur


class ConnexionForm(AuthenticationForm):
    """
    Formulaire de connexion personnalisé avec message d'erreur court et soigné.
    """
    error_messages = {
        'invalid_login': "Identifiant ou mot de passe incorrect.",
        'inactive': "Ce compte est actuellement inactif.",
    }


class InscriptionForm(UserCreationForm):
    telephone = forms.CharField(
        required=False,
        label="Numéro WhatsApp / Téléphone",
        widget=forms.TextInput(attrs={'placeholder': "ex : +224 620 00 00 00 ou +33 6 12 34 56 78"})
    )

    class Meta:
        model = Utilisateur
        fields = ('username', 'email', 'telephone')
        labels = {
            'username': "Nom d'utilisateur",
            'email': "Adresse email",
            'telephone': "Numéro WhatsApp / Téléphone",
        }
        help_texts = {
            'username': None,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.help_text = None  # Nettoie tous les textes d'aide longs de Django
        # Rendre l'email obligatoire
        self.fields['email'].required = True

    def clean_email(self):
        """
        BUG 17 FIX : vérifier que l'email n'est pas déjà utilisé par un autre compte.
        Permet ainsi un reset de mot de passe fiable et évite les doublons.
        """
        email = self.cleaned_data.get('email', '').strip().lower()
        if not email:
            raise forms.ValidationError("L'adresse email est obligatoire.")
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse email.")
        return email

