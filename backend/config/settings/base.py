"""
Configuration Django pour le projet CVPro
"""

import os
from pathlib import Path

# Repertoire de base du projet (pointe vers backend/)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR.parent / '.env', override=True)
except ImportError:
    pass
# ==============================================================================
# SECURITE
# ==============================================================================
# En production, définir SECRET_KEY dans la variable d'environnement
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-cvpro-dev-change-en-production')

# Mode debug (True en developpement, False en production)
DEBUG = os.environ.get('DEBUG', 'True') == 'True'

# Hotes autorises
hosts_env = os.environ.get('ALLOWED_HOSTS', '*')
ALLOWED_HOSTS = ['*'] if hosts_env == '*' else [h.strip() for h in hosts_env.split(',') if h.strip()]

# Applications Django installees
INSTALLED_APPS = [
    # Applications Django par defaut
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Librairies tierces
    'rest_framework',
    'rest_framework_simplejwt',
    'drf_spectacular',
    'corsheaders',
    'axes',

    # Nos applications personnalisees
    'comptes',
    'cv',
    'templates_cv',
    'export_pdf',
    'gestion',
]

# Middleware
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'axes.middleware.AxesMiddleware',
]

# URL racine du projet
ROOT_URLCONF = 'config.urls'

# Configuration des templates
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR.parent / 'frontend' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'gestion.context_processors.parametres_site_processor',
            ],
        },
    },
]

# Application WSGI
WSGI_APPLICATION = 'config.wsgi.application'

# Configuration de la base de données (DATABASE_URL, PostgreSQL via DB_HOST, sinon SQLite)
if os.environ.get('DATABASE_URL'):
    try:
        import dj_database_url
        DATABASES = {
            'default': dj_database_url.config(
                default=os.environ.get('DATABASE_URL'),
                conn_max_age=600,
                conn_health_checks=True,
            )
        }
    except Exception:
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR.parent / 'db.sqlite3',
            }
        }
elif os.environ.get('DB_HOST'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'postgres'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', ''),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR.parent / 'db.sqlite3',
        }
    }
# Validation des mots de passe
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Langue et localisation
LANGUAGE_CODE = 'fr-fr'
LANGUAGES = [
    ('fr', 'Français'),
    ('en', 'English'),
]
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

# Fichiers statiques (CSS, JS, images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR.parent / 'frontend' / 'static',
]
STATIC_ROOT = BASE_DIR.parent / 'frontend' / 'staticfiles'

# Fichiers medias (uploads utilisateurs)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR.parent / 'frontend' / 'media'

# Type de cle primaire par defaut
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Configuration de l'authentification
AUTH_USER_MODEL = 'comptes.Utilisateur'

# Redirection apres connexion/deconnexion
LOGIN_REDIRECT_URL = '/mes-cv/'
LOGOUT_REDIRECT_URL = '/'
LOGIN_URL = '/comptes/connexion/'

# Autoriser les iframes same-origin (pour les miniatures des templates)
X_FRAME_OPTIONS = 'SAMEORIGIN'

# ==============================================================================
# URL DU SITE — utilisée pour les QR codes des certificats (BUG 4 FIX)
# Définir SITE_URL dans la variable d'environnement en production
# ==============================================================================
SITE_URL = os.environ.get('SITE_URL', 'http://127.0.0.1:8000')

# ==============================================================================
# CONFIGURATION EMAIL (SMTP) - Gmail
# BUG 18 FIX : lire les credentials depuis l'environnement, pas en dur dans le code
# Pour définir les valeurs : variables d'environnement EMAIL_HOST_USER et EMAIL_HOST_PASSWORD
# ==============================================================================
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'False') == 'True'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '').strip()
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '').replace(' ', '').strip()
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL') or (f'CVPro <{EMAIL_HOST_USER}>' if EMAIL_HOST_USER else 'CVPro <noreply@CVPro.com>')
EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', 15))

# ==============================================================================
# CLES API EXTERNES (IA)
# BUG 13 FIX : lire les clés API une seule fois au démarrage, pas à chaque requête
# ==============================================================================
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')

# ==============================================================================
# CONFIGURATION DJANGO REST FRAMEWORK
# ==============================================================================
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.StandardPagination',
    'EXCEPTION_HANDLER': 'core.exceptions.custom_exception_handler',
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# ==============================================================================
# CONFIGURATION JWT (JSON Web Tokens)
# ==============================================================================
from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# ==============================================================================
# CONFIGURATION SWAGGER / OPENAPI (drf-spectacular)
# ==============================================================================
SPECTACULAR_SETTINGS = {
    'TITLE': 'CVPro API',
    'DESCRIPTION': 'API pour le générateur de CV Professionnel (Mobile & Web)',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

# CORS & CSRF par défaut
CORS_ALLOW_ALL_ORIGINS = True
CSRF_TRUSTED_ORIGINS = [
    'http://127.0.0.1:8100',
    'http://localhost:8100',
    'http://127.0.0.1:8000',
    'http://localhost:8000',
]

# ==============================================================================
# SÉCURITÉ AUTHENTIFICATION & LIMITATION DES TENTATIVES (AXES)
# ==============================================================================
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'comptes.backends.EmailOrUsernameBackend',
    'django.contrib.auth.backends.ModelBackend',
]

AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 0.25  # 15 minutes (0.25h)
AXES_RESET_ON_SUCCESS = True
AXES_ENABLE_ACCESS_FAILURE_LOG = True
AXES_LOCKOUT_TEMPLATE = None  # Géré via notre propre middleware et messages
# Disable Axes during tests
import sys
if 'test' in sys.argv:
    AXES_ENABLED = False
# ==============================================================================
# SÉCURISATION DE L'ADMIN DJANGO PAR DÉFAUT
# ==============================================================================
# Le /admin/ par défaut est déplacé sur une URL secrète et non évidente
DJANGO_ADMIN_URL = os.environ.get('DJANGO_ADMIN_URL', 'system-vault-admin/')

# ==============================================================================
# SÉCURITÉ DES EN-TÊTES HTTP & SESSIONS (DURCISSEMENT OWASP)
# ==============================================================================
# Protection anti-Clickjacking (autorise les iframes internes du site pour la galerie de modèles)
X_FRAME_OPTIONS = 'SAMEORIGIN'

# Empêche les navigateurs de deviner le type MIME des fichiers (anti-MIME-sniffing)
SECURE_CONTENT_TYPE_NOSNIFF = True

# Filtre XSS pour les navigateurs compatibles
SECURE_BROWSER_XSS_FILTER = True

# Politique de référent stricte (évite de faire fuiter des URLs internes sensibles)
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# Protection des cookies de session contre l'accès par JavaScript (anti-vol de session XSS)
SESSION_COOKIE_HTTPONLY = True

# ==============================================================================
# LIMITATION DE DÉBIT DES APIS REST (RATE LIMITING / ANTI-DDOS)
# ==============================================================================
REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/minute',     # Protège contre les attaques de force brute et le scraping abusif
        'user': '300/minute',    # Très confortable pour une utilisation normale de l'application
    }
}

