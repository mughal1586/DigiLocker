class SecurityHeadersMiddleware:
    """Ensure key security headers are present on all responses (including static)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # ZAP 10021: ensure nosniff on all responses (including dev static files)
        response.setdefault('X-Content-Type-Options', 'nosniff')
        # ZAP 10038: add a basic CSP compatible with this app's inline styles/scripts
        if 'Content-Security-Policy' not in response:
            response['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com data:; "
                "img-src 'self' data: blob:; "
                "connect-src 'self'; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "form-action 'self'; "
                "object-src 'none'"
            )
        return response


class SecurityHeadersWSGIMiddleware:
    """WSGI-level fallback so static/dev-served responses also get security headers."""

    CSP = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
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
        def custom_start_response(status, headers, exc_info=None):
            names = {n.lower() for n, v in headers}
            if 'x-content-type-options' not in names:
                headers.append(('X-Content-Type-Options', 'nosniff'))
            if 'content-security-policy' not in names:
                headers.append(('Content-Security-Policy', self.CSP))
            return start_response(status, headers, exc_info)
        return self.app(environ, custom_start_response)
