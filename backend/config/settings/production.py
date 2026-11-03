from .base import *

# ==============================================================================
# PARAMÈTRES DE PRODUCTION
# ==============================================================================

# Mode debug DÉSACTIVÉ en production
DEBUG = False

# Hôtes autorisés (lus depuis la variable d'environnement, ex: "cvpro.com,www.cvpro.com,mon-app.onrender.com")
hosts_env = os.environ.get('ALLOWED_HOSTS', '*')
if hosts_env == '*':
    ALLOWED_HOSTS = ['*']
else:
    ALLOWED_HOSTS = [h.strip() for h in hosts_env.split(',') if h.strip()]
if '.onrender.com' not in ALLOWED_HOSTS and '*' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('.onrender.com')

# Origines de confiance CSRF pour les requêtes POST sécurisées (HTTPS)
CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
]
csrf_origins_env = os.environ.get('CSRF_TRUSTED_ORIGINS', '')
if csrf_origins_env:
    CSRF_TRUSTED_ORIGINS.extend([o.strip() for o in csrf_origins_env.split(',') if o.strip()])

# Header proxy SSL pour les déploiements cloud (Render, Railway, Fly, Heroku, Nginx)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Sécurité HTTPS
SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'True').lower() in ('true', '1', 'yes')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Emails SMTP réels (déjà configurés dans base.py)
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
