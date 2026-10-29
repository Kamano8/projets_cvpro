"""
Système de contrôle d'accès basé sur les rôles (RBAC) pour l'espace /gestion/.
Validation stricte côté serveur avec exigence 2FA (TOTP).
"""

from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from .audit import enregistrer_audit


def admin_requis(view_func):
    """
    Vérifie qu'un utilisateur est authentifié, a un rôle admin (ou superuser),
    n'est pas suspendu, et a validé son 2FA TOTP pour la session en cours.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        
        # 1. Authentification requise
        if not user.is_authenticated:
            return redirect(f"{reverse('gestion:connexion')}?next={request.path}")

        # 2. Compte actif et non suspendu
        if not user.is_active or getattr(user, 'est_suspendu', False):
            enregistrer_audit(
                request,
                action='connexion_echec',
                module='auth',
                description=f"Tentative d'accès par un compte suspendu ou inactif : {user.username}",
                statut='alerte'
            )
            messages.error(request, "Votre compte a été suspendu par la sécurité. Contactez le super-administrateur.")
            return redirect('comptes:connexion')

        # 3. Rôle d'administration vérifié côté serveur
        if not getattr(user, 'a_acces_gestion', False):
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description=f"Tentative d'accès non autorisé à /gestion/ par l'utilisateur normal {user.username}",
                statut='alerte'
            )
            raise PermissionDenied("Accès strictement réservé au personnel administratif de ValoraPro.")

        # 4. Exigence 2FA TOTP pour la session
        if not request.session.get('admin_2fa_verifie'):
            return redirect(f"{reverse('gestion:verification_2fa')}?next={request.path}")

        return view_func(request, *args, **kwargs)

    return _wrapped_view


def super_admin_requis(view_func):
    """Vérifie que l'utilisateur est Super Administrateur."""
    @wraps(view_func)
    @admin_requis
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.est_super_admin:
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description=f"Accès refusé (Privilèges Super Admin requis) pour {request.user.username} sur {request.path}",
                statut='alerte'
            )
            raise PermissionDenied("Cette action requiert les privilèges de Super Administrateur.")
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def support_ou_super_admin_requis(view_func):
    """Vérifie que l'utilisateur est Support ou Super Admin."""
    @wraps(view_func)
    @admin_requis
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.est_super_admin or request.user.est_support):
            enregistrer_audit(
                request,
                action='tentative_intrusion',
                module='auth',
                description=f"Accès refusé (Support/SuperAdmin requis) pour {request.user.username} sur {request.path}",
                statut='alerte'
            )
            raise PermissionDenied("Accès réservé aux agents de Support et Super Administrateurs.")
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def non_analyste_requis(view_func):
    """Empêche les analystes (lecture seule) d'effectuer des modifications."""
    @wraps(view_func)
    @admin_requis
    def _wrapped_view(request, *args, **kwargs):
        if request.user.est_analyste and not request.user.est_super_admin:
            raise PermissionDenied("Le rôle Analyste dispose d'un accès strictement en lecture seule.")
        return view_func(request, *args, **kwargs)

    return _wrapped_view
