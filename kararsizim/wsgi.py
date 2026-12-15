"""
WSGI config for kararsizim project.

It exposes the WSGI callable as a module-level variable named ``application``
(and ``app`` for Vercel Python runtime compatibility).
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "kararsizim.settings")

application = get_wsgi_application()
app = application
