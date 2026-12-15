"""
Django settings for smartacademic_project project.
"""

from datetime import timedelta
import importlib.util
import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-change-me-in-production')
DEBUG = os.environ.get('DEBUG', 'False') == 'True'

ALLOWED_HOSTS = ['.onrender.com', 'localhost', '127.0.0.1']

# Render terminates HTTPS at its proxy
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

HAS_WHITENOISE = importlib.util.find_spec('whitenoise') is not None

# ---------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'accounts',
    'student_app',
    'teachers_app',
    'admin_app',
    'django_cleanup.apps.CleanupConfig',
    'parents_app',
    'workers_app',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # must stay first
    'django.middleware.security.SecurityMiddleware',
    *(
        ['whitenoise.middleware.WhiteNoiseMiddleware']
        if HAS_WHITENOISE
        else []
    ),
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ---------------------------------------------------------------------
# Frontend / CORS / CSRF
# ---------------------------------------------------------------------
# Real Vercel URL (it follows the GitHub repo name "smartcademic_project-frondend")
FRONTEND_URL = os.getenv(
    'FRONTEND_URL',
    'https://smartcademic-project-frondend.vercel.app',
).rstrip('/')

CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',
    'https://smartcademic-project-frondend.vercel.app',
]
if FRONTEND_URL not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(FRONTEND_URL)

CSRF_TRUSTED_ORIGINS = [
    'https://smartcademic-project-frondend.vercel.app',
]
if FRONTEND_URL not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(FRONTEND_URL)

# ---------------------------------------------------------------------
# URLs / WSGI  (must match the folder that contains this settings.py)
# ---------------------------------------------------------------------
ROOT_URLCONF = 'smartacademic_project.urls'
WSGI_APPLICATION = 'smartacademic_project.wsgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# ---------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------
db_url = (
    os.getenv('DATABASE_URL')
    or os.getenv('DJ_DATABASE_URL')
    or os.getenv('DJ_DATABASE')
    or ''
).strip()

if db_url:
    is_local = 'localhost' in db_url or '127.0.0.1' in db_url
    DATABASES = {
        'default': dj_database_url.config(
            default=db_url,
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=not is_local,
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ---------------------------------------------------------------------
# Storage (Cloudinary media + WhiteNoise static)
# ---------------------------------------------------------------------
CLOUDINARY_CLOUD_NAME = (
    os.environ.get('CLOUDINARY_CLOUD_NAME') or os.environ.get('CLOUDINARY_NAME') or ''
).strip()
CLOUDINARY_API_KEY = (os.environ.get('CLOUDINARY_API_KEY') or '').strip()
CLOUDINARY_API_SECRET = (os.environ.get('CLOUDINARY_API_SECRET') or '').strip()

CLOUDINARY_STORAGE = {
    'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
    'API_KEY': CLOUDINARY_API_KEY,
    'API_SECRET': CLOUDINARY_API_SECRET,
}

STORAGES = {
    'default': {
        'BACKEND': (
            'cloudinary_storage.storage.MediaCloudinaryStorage'
            if (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {
        'BACKEND': (
            'whitenoise.storage.CompressedManifestStaticFilesStorage'
            if HAS_WHITENOISE
            else 'django.contrib.staticfiles.storage.StaticFilesStorage'
        ),
    },
}

# ---------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------
# Static / media
# ---------------------------------------------------------------------
STATIC_URL = 'static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ---------------------------------------------------------------------
# REST framework / JWT
# ---------------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'login': '10/minute',
        'otp_send': '10/hour',
        'otp_verify': '30/hour',
        'register': '10/hour',
        'password_set': '10/hour',
    },
}

SIMPLE_JWT = {
    'AUTH_HEADER_TYPES': ('Bearer',),
    'TOKEN_OBTAIN_SERIALIZER': 'accounts.serializers.CustomTokenObtainPairSerializer',
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
}

# --- Resend Email Configuration ---
RESEND_API_KEY = os.getenv('RESEND_API_KEY', '')

# ---------------------------------------------------------------------
# Third-party keys
# ---------------------------------------------------------------------
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
GEMINI_PROJECT_NAME = os.getenv('GEMINI_PROJECT_NAME')
GEMINI_PROJECT_NUMBER = os.getenv('GEMINI_PROJECT_NUMBER')
WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID')
WHATSAPP_ACCESS_TOKEN = os.getenv('WHATSAPP_ACCESS_TOKEN')
WHATSAPP_VERIFY_TOKEN = os.getenv('WHATSAPP_VERIFY_TOKEN')

# ---------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = f'SmartAcademic Support <{EMAIL_HOST_USER or "support@smartacademic.local"}>'

# ---------------------------------------------------------------------
# M-Pesa / Daraja
# ---------------------------------------------------------------------
BACKEND_PUBLIC_URL = os.getenv(
    'BACKEND_PUBLIC_URL',
    'https://smartcademic-project.onrender.com',
).rstrip('/')

MPESA_ENVIRONMENT = os.getenv('MPESA_ENVIRONMENT')
MPESA_CONSUMER_KEY = os.getenv('MPESA_CONSUMER_KEY')
MPESA_CONSUMER_SECRET = os.getenv('MPESA_CONSUMER_SECRET')
MPESA_SHORTCODE = os.getenv('MPESA_SHORTCODE')
MPESA_PASSKEY = os.getenv('MPESA_PASSKEY')
MPESA_BASE_URL = os.getenv('MPESA_BASE_URL')
MPESA_CALLBACK_SECRET = os.getenv('MPESA_CALLBACK_SECRET', '')
MPESA_CALLBACK_URL = (
    f'{BACKEND_PUBLIC_URL}/api/parents/mpesa/callback/{MPESA_CALLBACK_SECRET}/'
)
MPESA_WORKER_CALLBACK_SECRET = os.getenv(
    'MPESA_WORKER_CALLBACK_SECRET',
    MPESA_CALLBACK_SECRET,
)
MPESA_WORKER_CALLBACK_URL = (
    f'{BACKEND_PUBLIC_URL}/api/workers/mpesa/callback/{MPESA_WORKER_CALLBACK_SECRET}/'
)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
    'loggers': {
        'parents_app': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
        'workers_app': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
        'admin_app': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
    },
}