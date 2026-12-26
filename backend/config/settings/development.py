from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ---------------------------------------------------------------------------
# Quick Local Development Setup (SQLite — no Docker / PostgreSQL / Redis)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}

# SQLite does not support django.contrib.postgres extensions or GIN indexes.
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != "django.contrib.postgres"]  # noqa: F405

# Run Celery tasks synchronously in-process so Redis / worker aren't required locally.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+memory://"

# ---------------------------------------------------------------------------
# PostgreSQL + Redis Setup (uncomment below when running with Docker/Postgres)
# ---------------------------------------------------------------------------
# DATABASES = {
#     "default": {
#         "ENGINE": os.environ.get("DB_ENGINE", "django.db.backends.postgresql"),
#         "NAME": os.environ.get("POSTGRES_DB", "webpharma"),
#         "USER": os.environ.get("POSTGRES_USER", "webpharma"),
#         "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "webpharma"),
#         "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
#         "PORT": os.environ.get("POSTGRES_PORT", "5432"),
#         "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
#     }
# }
# CELERY_TASK_ALWAYS_EAGER = False
# CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
# CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
