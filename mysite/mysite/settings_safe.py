from .settings import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_safe.sqlite3",
    }
}

MIGRATION_MODULES = {
    "polls": "polls.migrations_safe",
}

VOTER_HMAC_KEY = os.environ.get("VOTER_HMAC_KEY")
VOTER_ENCRYPTION_KEY = os.environ.get("VOTER_ENCRYPTION_KEY")

if not VOTER_HMAC_KEY or not VOTER_ENCRYPTION_KEY:
    raise RuntimeError("Voting encryption keys are not configured")

SECURITY_MODE = "safe"