from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-^%yz^&nc4pr-tqr3#8*ygfk_m7r$*+j=m@=xejj3c!gv2vra7^'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    "rest_framework",
    "rest_framework.authtoken",   # NEW in Step 7: login tokens
    "corsheaders",
    "inventory.apps.InventoryConfig",  # STEP 13: loads the audit-log lock (apps.py)
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    "corsheaders.middleware.CorsMiddleware",   # NEW: must be above CommonMiddleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',  # STEP 13: CSP header
]

ROOT_URLCONF = 'core.urls'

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

WSGI_APPLICATION = 'core.wsgi.application'


# Database (SQLite for now, PostgreSQL later)

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'   # CHANGED: Pakistan time for logs
USE_I18N = True
USE_TZ = True


# Static files

STATIC_URL = 'static/'


# Email

MAILERS = {
    # STEP 15: emails are saved as files in RetailShield\sent_emails (works offline for the demo).
    # For real email later, see STEP15_GUIDE.md ("Real email with Gmail").
    'default': {
        'BACKEND': 'django.core.mail.backends.filebased.EmailBackend',
        'OPTIONS': {'file_path': BASE_DIR.parent / 'sent_emails'},
    },
}
DEFAULT_FROM_EMAIL = "RetailShield AI <no-reply@retailshield.local>"
FRONTEND_URL = "http://localhost:5173"   # the reset link in the email opens this website
PASSWORD_RESET_TIMEOUT = 30 * 60         # reset links expire after 30 minutes


# NEW in Step 7: Django REST Framework uses token login,
# and every API needs a logged-in user unless a view says otherwise.

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
        "inventory.permissions.StaffOnly",  # STEP 19: customers can't use staff APIs
    ],
    # STEP 13: only JSON in and out (no HTML API pages)
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # STEP 13: rate limit for the login page (brute-force protection, layer 2)
    "DEFAULT_THROTTLE_RATES": {"anon": "20/minute", "password_reset": "10/hour", "register": "10/hour"},
}

# NEW: only our React website may call the API from a browser
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
]

# STEP 12: backups are saved OUTSIDE the backend code folder, in RetailShield\backups
BACKUP_DIR = BASE_DIR.parent / "backups"


# STEP 13: security headers (sent with every response)
from django.utils.csp import CSP  # noqa: E402

SECURE_CSP = {                      # Content-Security-Policy: only our own scripts may run
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:"],
    "frame-ancestors": [CSP.NONE],
    "form-action": [CSP.SELF],
}
X_FRAME_OPTIONS = "DENY"            # no other site can show our pages in a frame (clickjacking)
SECURE_CONTENT_TYPE_NOSNIFF = True  # browser must not guess file types
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SESSION_COOKIE_HTTPONLY = True      # JavaScript cannot read the admin session cookie


# STEP 19: uploaded product images are saved here (outside the code folder)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR.parent / "media"
DATA_UPLOAD_MAX_MEMORY_SIZE = 3 * 1024 * 1024   # refuse requests bigger than 3 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 3 * 1024 * 1024

# STEP 19: the brief says audit logs are for the Super Admin. Set True to let a
# Branch Admin also read the logs of their own branch.
BRANCH_ADMIN_CAN_VIEW_LOGS = False


# ---------- CLOUD VERSION (Vercel + PostgreSQL) ----------
# On the laptop nothing below changes anything: there is no DATABASE_URL, so SQLite is used.
# On Vercel, the Neon PostgreSQL database gives us DATABASE_URL, and VERCEL=1 is set.
import os  # noqa: E402
from urllib.parse import parse_qsl, urlparse  # noqa: E402

if os.environ.get("DATABASE_URL"):
    _db = urlparse(os.environ["DATABASE_URL"])
    _options = dict(parse_qsl(_db.query))
    _options.setdefault("sslmode", "require")  # the connection to the database is encrypted
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _db.path.lstrip("/"),
            "USER": _db.username,
            "PASSWORD": _db.password,
            "HOST": _db.hostname,
            "PORT": _db.port or 5432,
            "OPTIONS": _options,
            "CONN_MAX_AGE": 0,
        }
    }

if os.environ.get("VERCEL"):
    SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", SECRET_KEY)  # the real key is kept in Vercel, not in GitHub
    DEBUG = False
    # 127.0.0.1 is only used by the Security Center self-check (it tests the API from inside the server)
    ALLOWED_HOSTS = [".vercel.app", "127.0.0.1"] + [h for h in os.environ.get("EXTRA_HOSTS", "").split(",") if h]
    SESSION_COOKIE_SECURE = True   # cookies only over HTTPS
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # browsers must always use HTTPS for this site
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    _site = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL", "")
    FRONTEND_URL = f"https://{_site}" if _site else FRONTEND_URL
    # Vercel's disk is read-only except /tmp (and /tmp is wiped often)
    MAILERS["default"]["OPTIONS"]["file_path"] = "/tmp/sent_emails"
    BACKUP_DIR = Path("/tmp/backups")
    MEDIA_ROOT = Path("/tmp/media")
