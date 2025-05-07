from django.utils.deprecation import MiddlewareMixin
import re

class CSRFExemptMiddleware(MiddlewareMixin):
    """
    Middleware to exempt certain URLs from CSRF protection.
    This is useful for API endpoints that are accessed by third-party clients.
    """
    def process_request(self, request):
        # List of URL patterns to exempt from CSRF
        csrf_exempt_urls = [
            r'^/dj-rest-auth/registration/$',
            r'^/api/profile/register/$',
            r'^/dj-rest-auth/login/$',
            r'^/dj-rest-auth/logout/$',
        ]
        
        # Check if the request path matches any of the exempt URLs
        for pattern in csrf_exempt_urls:
            if re.match(pattern, request.path):
                # Mark this request as CSRF exempt
                setattr(request, '_dont_enforce_csrf_checks', True)
                break
        
        return None 