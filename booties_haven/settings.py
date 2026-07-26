from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Loads variables from a .env file at the project root, if one exists, into
# os.environ -- this is what lets EMAIL_HOST_PASSWORD etc. below be set
# locally without exporting them by hand every session. .env is gitignored;
# never commit real credentials.
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-insecure-change-me-booties-haven-8f3a2c1b9d7e4f0a6c2b8d1e3f5a7c9b",
)
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.sites",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "accounts",
    "products",
    "store",
    "gallery",
    "payments",
]

# django.contrib.sites requires this. Only matters for things like the
# "Sites" table in admin; doesn't need to be a real domain for local dev.
SITE_ID = 1

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # allauth needs its own middleware (handles things like flashing a
    # message when an email is confirmed, rate limiting, etc).
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "booties_haven.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "store.context_processors.store_globals",
                "store.context_processors.cart_count",
            ],
        },
    },
]

WSGI_APPLICATION = "booties_haven.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    # Regular Django admin login, and a fallback ModelBackend allauth needs.
    "django.contrib.auth.backends.ModelBackend",
    # allauth's own backend -- lets people log in with email + password.
    "allauth.account.auth_backends.AuthenticationBackend",
]

# ---- django-allauth: Google Sign-In only (no email/password) ----
# Authentication is simplified to a single "Continue with Google" button.
# Guest checkout is fully supported — no account is required to purchase.
# Our User model has no username field; email is the identifier.
ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter"
SOCIALACCOUNT_ADAPTER = "accounts.adapters.SocialAccountAdapter"

ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = "email"
# Disable direct email+password login — Google only
# allauth 65.x: ACCOUNT_LOGIN_METHODS must be a set of strings
ACCOUNT_LOGIN_METHODS = {"email"}  # kept for allauth compat; email/password form is hidden in templates
ACCOUNT_SIGNUP_FIELDS = ["email*"]  # minimal: only email required (no password for social-only)
ACCOUNT_UNIQUE_EMAIL = True

# No email verification needed — Google has already verified the address
ACCOUNT_EMAIL_VERIFICATION = "none"
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[Booties Haven] "

ACCOUNT_RATE_LIMITS = {
    "login_failed": "5/5m/ip,10/5m/key",
}

# Where people land after sign-in / sign-out
LOGIN_REDIRECT_URL = "/"
ACCOUNT_LOGOUT_REDIRECT_URL = "/"
# Allow GET-based logout (sign-out links in header/footer)
ACCOUNT_LOGOUT_ON_GET = True
ACCOUNT_SIGNUP_REDIRECT_URL = "/"

# Social login (Google) skips password + email-verification entirely --
# Google has already verified the address for us.
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": os.environ.get("GOOGLE_OAUTH_CLIENT_ID", ""),
            "secret": os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", ""),
            "key": "",
        },
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
        "OAUTH_PKCE_ENABLED": True,
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---- Auth ----
LOGIN_URL = "/accounts/login/"

# In development, printing outgoing emails (verification links, etc.) to
# the console is enough. Set DJANGO_EMAIL_BACKEND to Django's SMTP backend
# (below) once you have real credentials, so verification links actually
# reach an inbox instead of only appearing in the runserver terminal.
EMAIL_BACKEND = os.environ.get(
    "DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)

# SMTP connection settings, only used when EMAIL_BACKEND above is set to
# "django.core.mail.backends.smtp.EmailBackend". Populate these via
# environment variables -- never hardcode real credentials here.
#
# Gmail example (needs a Google Account App Password, not your normal
# password -- Google Account -> Security -> 2-Step Verification -> App
# passwords):
#   DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
#   EMAIL_HOST=smtp.gmail.com
#   EMAIL_PORT=587
#   EMAIL_USE_TLS=true
#   EMAIL_HOST_USER=youraddress@gmail.com
#   EMAIL_HOST_PASSWORD=<16-character app password>
#
# SendGrid example:
#   EMAIL_HOST=smtp.sendgrid.net
#   EMAIL_PORT=587
#   EMAIL_USE_TLS=true
#   EMAIL_HOST_USER=apikey
#   EMAIL_HOST_PASSWORD=<your SendGrid API key>
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 587))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "true").lower() == "true"
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "false").lower() == "true"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", 10))

DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "no-reply@bootieshavenboutique.com")

# Simple cache-based throttling for the signup endpoint. LocMemCache is
# fine for a single-process dev server; use a shared cache (Redis/
# Memcached) once you run more than one worker process, or these limits
# won't be shared across workers.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

# ---- Paystack ----
# Get these from dashboard.paystack.com -> Settings -> API Keys & Webhooks.
# Use the test keys (pk_test_/sk_test_) until you're ready to go live.
# Never commit real keys -- set them in your .env, which is gitignored.
PAYSTACK_SECRET_KEY = os.environ.get("PAYSTACK_SECRET_KEY", "")
PAYSTACK_PUBLIC_KEY = os.environ.get("PAYSTACK_PUBLIC_KEY", "")
PAYSTACK_CURRENCY = os.environ.get("PAYSTACK_CURRENCY", "KES")
