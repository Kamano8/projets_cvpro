from .base import *

# ==============================================================================
# PARAMÈTRES DE DÉVELOPPEMENT
# ==============================================================================

# Mode debug activé
DEBUG = True

# En développement, on autorise toutes les requêtes locales
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']

# Pour le moment, pas besoin de CORS complexe en dev si même domaine
# CORS_ALLOW_ALL_ORIGINS = True

# Envoi réel des emails via SMTP Gmail (hérité de base.py)
# EMAIL_BACKEND est défini dans base.py avec django.core.mail.backends.smtp.EmailBackend
if not (EMAIL_HOST_USER and EMAIL_HOST_PASSWORD):
	EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

