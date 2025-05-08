# CSRF Protection Strategy for KidzGo

## What is CSRF?

CSRF (Cross-Site Request Forgery) is a security vulnerability where attackers trick authenticated users into performing unwanted actions on websites where they're logged in. The attacker creates a malicious website that sends requests to the target site, and if the user is logged in with a cookie-based session, the browser automatically includes those credentials.

## Our Authentication Strategy

KidzGo uses two primary authentication methods:

1. **Token Authentication** (Primary for API)

   - Used for mobile apps, Next.js frontend, and Postman testing
   - Tokens are sent in request headers, not cookies
   - **CSRF Protection: Not Required**

2. **Session Authentication** (Secondary, for Django admin and browser views)
   - Used for Django admin interface and some browser-rendered views
   - Sessions are stored in cookies
   - **CSRF Protection: Required**

## CSRF Protection Implementation

### 1. Middleware Approach

We use the `CSRFExemptMiddleware` to exempt specific URL patterns from CSRF protection:

- All API endpoints (`/api/`)
- Authentication endpoints (`/dj-rest-auth/`)
- Social authentication endpoints
- Documentation (Swagger/ReDoc)

This middleware sets `_dont_enforce_csrf_checks = True` for these requests.

### 2. View-Level Exemptions

For specific views that require CSRF exemption but don't match our URL patterns:

```python
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

@method_decorator(csrf_exempt, name='dispatch')
class MyView(View):
    # View implementation
```

### 3. CSRF Settings in settings.py

```python
# CSRF settings
CSRF_COOKIE_SECURE = not DEBUG  # Use secure cookie in production
CSRF_COOKIE_HTTPONLY = True  # JavaScript can't access the CSRF cookie
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS  # Trust the same origins as CORS
CSRF_USE_SESSIONS = True  # Store CSRF token in the session instead of the cookie
```

## When to Use CSRF Protection

| Scenario                                 | CSRF Protection Needed? |
| ---------------------------------------- | ----------------------- |
| API endpoints using Token Authentication | ❌ No                   |
| Django Admin interface                   | ✅ Yes                  |
| Browser-rendered views with forms        | ✅ Yes                  |
| OAuth endpoints                          | ❌ No                   |
| Swagger/ReDoc documentation              | ❌ No                   |

## Testing CSRF Protection

### For Protected Endpoints

1. Try making a POST request without a CSRF token
2. The request should be rejected with a 403 Forbidden error

### For Exempt Endpoints

1. Make a POST request with a token in the Authorization header
2. The request should succeed without a CSRF token

## Best Practices

1. Always use token authentication for API endpoints
2. Keep the CSRF middleware enabled for browser-rendered views
3. Be cautious when using `csrf_exempt` decorator - only use when necessary
4. Document any changes to the CSRF strategy

## References

- [Django CSRF Documentation](https://docs.djangoproject.com/en/5.2/ref/csrf/)
- [Django REST Framework Authentication](https://www.django-rest-framework.org/api-guide/authentication/)
- [dj-rest-auth Documentation](https://dj-rest-auth.readthedocs.io/en/latest/)
