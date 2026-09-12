from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from .forms import InscriptionForm


def inscription(request):
    """
    Page d'inscription pour créer un nouveau compte.
    Redirige vers le dashboard après inscription.
    """
    if request.user.is_authenticated:
        return redirect('cv:liste_cv')

    if request.method == 'POST':
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Votre compte a été créé avec succès ! Bienvenue sur CVPro.')
            return redirect('cv:liste_cv')
        else:
            messages.error(request, 'Veuillez corriger les erreurs ci-dessous.')
    else:
        form = InscriptionForm()

    context = {
        'titre': 'Créer un compte',
        'form': form,
    }
    return render(request, 'comptes/inscription.html', context)


from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


@login_required
def profil(request):
    user = request.user
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', user.first_name).strip()
        user.last_name = request.POST.get('last_name', user.last_name).strip()
        user.email = request.POST.get('email', user.email).strip()

        # BUG 7 FIX : Validation robuste du changement de mot de passe
        nouveau_password = request.POST.get('password', '').strip()
        ancien_password = request.POST.get('ancien_password', '').strip()

        if nouveau_password:
            # Vérifier l'ancien mot de passe
            if not user.check_password(ancien_password):
                messages.error(request, 'Ancien mot de passe incorrect.')
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil'})

            # Valider le nouveau mot de passe avec les validateurs Django
            try:
                validate_password(nouveau_password, user=user)
            except ValidationError as e:
                for erreur in e.messages:
                    messages.error(request, erreur)
                return render(request, 'comptes/profil.html', {'titre': 'Mon Profil'})

            user.set_password(nouveau_password)

        user.save()

        if nouveau_password:
            # Reconnecter l'utilisateur pour ne pas le déconnecter suite au changement de mdp
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user)

        messages.success(request, 'Votre profil a été mis à jour avec succès.')
        return redirect('comptes:profil')

    return render(request, 'comptes/profil.html', {'titre': 'Mon Profil'})