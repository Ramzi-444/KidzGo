from django.utils.deprecation import MiddlewareMixin
import re
import json
from django.http import JsonResponse
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

class CSRFExemptMiddleware(MiddlewareMixin):
    """
    Middleware to exempt certain URLs from CSRF protection.
    This is useful for:
    1. API endpoints that use token authentication (not session-based auth)
    2. Third-party clients like mobile apps or Postman that can't easily include CSRF tokens
    3. OAuth endpoints used for social authentication
    """
    def process_request(self, request):
        # Debug: Log the request path and method
        print(f"[DEBUG-CSRF] Request: {request.method} {request.path}")
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            print(f"[DEBUG-CSRF] Auth header: {auth_header[:15]}...")
        
        # List of URL patterns to exempt from CSRF
        csrf_exempt_urls = [
            # Auth endpoints
            r'^/dj-rest-auth/registration/',
            r'^/api/profile/register/',
            r'^/dj-rest-auth/login/',
            r'^/dj-rest-auth/logout/',
            r'^/dj-rest-auth/password/',
            
            # Social auth endpoints
            r'^/dj-rest-auth/google/',
            r'^/accounts/social/',
            
            # All API endpoints (since they use token auth, not session auth)
            r'^/api/',
            
            # Swagger documentation
            r'^/swagger/',
            r'^/redoc/',
        ]
        
        # Check if the request path matches any of the exempt URLs
        for pattern in csrf_exempt_urls:
            if re.match(pattern, request.path):
                # Mark this request as CSRF exempt
                setattr(request, '_dont_enforce_csrf_checks', True)
                print(f"[DEBUG-CSRF] CSRF exempted for {request.path}")
                break
        
        # Debug: Display CSRF exemption status
        csrf_exempt = getattr(request, '_dont_enforce_csrf_checks', False)
        print(f"[DEBUG-CSRF] CSRF exempt status: {csrf_exempt}")
        
        return None

class ResponseFormattingMiddleware(MiddlewareMixin):
    """
    Middleware to format API responses, particularly error messages,
    to provide more user-friendly messages.
    """
    
    def process_response(self, request, response):
        # Debug: Log response status code
        print(f"[DEBUG-RESPONSE] Response for {request.method} {request.path}: {response.status_code}")
        
        # Only process API requests
        if not request.path.startswith('/api/') and not request.path.startswith('/dj-rest-auth/'):
            return response
            
        # Only process JSON responses with error status codes
        if response.status_code >= 400 and hasattr(response, 'content'):
            # Debug: Log error responses in detail
            print(f"[DEBUG-RESPONSE] Error response {response.status_code} for {request.path}")
            try:
                content = json.loads(response.content.decode('utf-8'))
                print(f"[DEBUG-RESPONSE] Response content: {content}")
                
                # Format password errors
                if 'password' in content or 'password1' in content or 'password2' in content:
                    error_message = self._format_password_errors(content)
                    if error_message:
                        return JsonResponse(
                            {"error": error_message},
                            status=response.status_code
                        )
                
                # Format non_field_errors
                if 'non_field_errors' in content:
                    return JsonResponse(
                        {"error": content['non_field_errors'][0]},
                        status=response.status_code
                    )
                    
                # Handle serializer validation errors
                if isinstance(content, dict) and any(isinstance(content.get(key), list) for key in content):
                    formatted_errors = {}
                    for field, errors in content.items():
                        if isinstance(errors, list) and errors:
                            formatted_errors[field] = errors[0]
                    
                    if formatted_errors:
                        return JsonResponse(
                            {"errors": formatted_errors, "message": "Validation failed"},
                            status=response.status_code
                        )
                        
            except (json.JSONDecodeError, UnicodeDecodeError, AttributeError) as e:
                # Not JSON or other error, leave as is
                print(f"[DEBUG-RESPONSE] Error parsing response: {str(e)}")
                
        return response
    
    def _format_password_errors(self, content):
        """Format password-related errors into user-friendly messages"""
        if 'password1' in content and isinstance(content['password1'], list):
            error = content['password1'][0]
            if "too short" in error:
                return "Password must be at least 8 characters long."
            if "too common" in error:
                return "Please choose a stronger password. This password is too common."
            if "numeric" in error:
                return "Password cannot be entirely numeric."
            if "similar" in error:
                return "Password cannot be too similar to your personal information."
            return f"Password error: {error}"
            
        if 'password2' in content and isinstance(content['password2'], list):
            error = content['password2'][0]
            if "must match" in error:
                return "The two password fields didn't match."
            return f"Password confirmation error: {error}"
            
        if 'password' in content and isinstance(content['password'], list):
            return f"Password error: {content['password'][0]}"
            
        return None

class TokenAuthMiddleware(MiddlewareMixin):
    """
    Middleware to ensure token authorization headers are properly formatted for DRF.
    Sometimes servers can transform the headers in unexpected ways.
    """
    def process_request(self, request):
        # Check if the authorization header exists
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        print(f"[DEBUG-TOKEN-MW] Original auth header: {auth_header}")
        
        # Try to extract the token if the header exists
        if auth_header.startswith('Token '):
            token = auth_header.split(' ', 1)[1].strip()
            print(f"[DEBUG-TOKEN-MW] Token extracted: {token[:10]}...")
            
            # Ensure the header is properly formatted
            request.META['HTTP_AUTHORIZATION'] = f'Token {token}'
            print(f"[DEBUG-TOKEN-MW] Normalized auth header: {request.META['HTTP_AUTHORIZATION']}")
        
        return None

# You can add more custom middleware classes here 