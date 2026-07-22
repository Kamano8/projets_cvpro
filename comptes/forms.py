from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Utilisateur


class InscriptionForm(UserCreationForm):
    class Meta:
        model = Utilisateur
        fields = ('username', 'email')
        labels = {
            'username': "Nom d'utilisateur",
            'email': "Adresse email",
        }
        help_texts = {
            'username': None,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.help_text = None  # Nettoie tous les textes d'aide longs de Django
