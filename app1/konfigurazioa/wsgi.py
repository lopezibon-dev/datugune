"""WSGI sarrera-puntua (Apache + mod_wsgi)."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "konfigurazioa.settings")

application = get_wsgi_application()
