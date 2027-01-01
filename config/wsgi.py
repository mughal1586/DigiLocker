import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
application = get_wsgi_application()

from config.middleware import SecurityHeadersWSGIMiddleware
application = SecurityHeadersWSGIMiddleware(application)

# Ensure runserver's StaticFilesHandler (dev static serving) also gets headers.
try:
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    _orig_call = StaticFilesHandler.__call__

    def _call(self, environ, start_response):
        def custom_start_response(status, headers, exc_info=None):
            names = {n.lower() for n, _ in headers}
            if 'x-content-type-options' not in names:
                headers.append(('X-Content-Type-Options', 'nosniff'))
            if 'content-security-policy' not in names:
                headers.append(('Content-Security-Policy', SecurityHeadersWSGIMiddleware.CSP))
            if 'server' not in names:
                headers.append(('Server', 'DigiLocker'))
            else:
                headers[:] = [(n, ('DigiLocker' if n.lower() == 'server' else v)) for n, v in headers]
            return start_response(status, headers, exc_info)

        return _orig_call(self, environ, custom_start_response)

    StaticFilesHandler.__call__ = _call
except Exception:
    pass
