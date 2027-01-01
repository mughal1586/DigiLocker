import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
application = get_wsgi_application()

from config.middleware import SecurityHeadersWSGIMiddleware
application = SecurityHeadersWSGIMiddleware(application)

# Ensure runserver's StaticFilesHandler (dev static serving) also gets headers.
try:
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    _orig_serve = StaticFilesHandler.serve
    def _serve(self, request):
        resp = _orig_serve(self, request)
        resp.setdefault('X-Content-Type-Options', 'nosniff')
        resp.setdefault('Content-Security-Policy', SecurityHeadersWSGIMiddleware.CSP)
        return resp
    StaticFilesHandler.serve = _serve
except Exception:
    pass
