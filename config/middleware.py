class SecurityHeadersMiddleware:
    """Ensure key security headers are present on all responses (including static)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # ZAP 10021: ensure nosniff on all responses (including dev static files)
        response.setdefault('X-Content-Type-Options', 'nosniff')
        # ZAP 10038: CSP without unsafe-inline (scripts/styles/fonts are self-hosted)
        if 'Content-Security-Policy' not in response:
            if request.path.startswith('/admin/'):
                # Django admin relies on inline scripts/styles.
                response['Content-Security-Policy'] = SecurityHeadersWSGIMiddleware.ADMIN_CSP
            else:
                response['Content-Security-Policy'] = SecurityHeadersWSGIMiddleware.CSP
        # ZAP 10036: suppress verbose server version header
        if 'Server' not in response:
            response['Server'] = 'DigiLocker'
        return response


class SecurityHeadersWSGIMiddleware:
    """WSGI-level fallback so static/dev-served responses also get security headers."""

    CSP = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "font-src 'self' data:; "
        "img-src 'self' data: blob:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    )
    # Django admin uses inline scripts/styles; keep a looser policy for /admin/ only.
    ADMIN_CSP = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "font-src 'self' data:; "
        "img-src 'self' data: blob:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    )

    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        path = environ.get('PATH_INFO', '')

        def custom_start_response(status, headers, exc_info=None):
            names = {n.lower() for n, v in headers}
            if 'x-content-type-options' not in names:
                headers.append(('X-Content-Type-Options', 'nosniff'))
            if 'content-security-policy' not in names:
                headers.append(('Content-Security-Policy', self.ADMIN_CSP if path.startswith('/admin/') else self.CSP))
            # ZAP 10036: replace verbose WSGIServer/CPython version with a generic name
            if 'server' not in names:
                headers.append(('Server', 'DigiLocker'))
            else:
                headers[:] = [(n, ('DigiLocker' if n.lower() == 'server' else v)) for n, v in headers]
            return start_response(status, headers, exc_info)
        return self.app(environ, custom_start_response)
