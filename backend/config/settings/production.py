from .base import *

# ==============================================================================
# PARAMÈTRES DE PRODUCTION
# ==============================================================================

# Mode debug DÉSACTIVÉ en production
DEBUG = False

# Hôtes autorisés (doivent être définis dans les variables d'environnement)
# ex: ALLOWED_HOSTS = ['cvpro.com', 'www.cvpro.com']

# Sécurité HTTPS
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Emails SMTP réels (déjà configurés dans base.py)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
