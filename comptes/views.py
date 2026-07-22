from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from .forms import InscriptionForm


def inscription(request):
    """
    Page d'inscription pour créer un nouveau compte.
    Redirige vers le dashboard après inscription.
    """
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