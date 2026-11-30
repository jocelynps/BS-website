"""Production settings."""
from .base import *  # noqa: F401,F403

DEBUG = False
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
# Enable these once the site is served over HTTPS:
SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", False)  # noqa: F405
CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", False)  # noqa: F405
