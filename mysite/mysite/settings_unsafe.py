from .settings import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_unsafe.sqlite3",
    }
}

MIGRATION_MODULES = {
    "polls": "polls.migrations_unsafe",
}

SECURITY_MODE = "unsafe"