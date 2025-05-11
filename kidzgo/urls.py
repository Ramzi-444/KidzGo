from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.contrib.auth import views as auth_views
from users.views import profile_view, home_view
from users.auth_views import PublicRegisterView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

# Debug endpoint to check token authentication
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def debug_token(request):
    print(f"[DEBUG-TOKEN] Endpoint accessed by user: {request.user}")
    print(f"[DEBUG-TOKEN] User authenticated: {request.user.is_authenticated}")
    print(f"[DEBUG-TOKEN] User details: ID={request.user.id}, Email={request.user.email}, Role={getattr(request.user, 'role', 'Unknown')}")
    
    # Check auth on request
    auth = request.auth
    print(f"[DEBUG-TOKEN] Auth object: {auth}")
    
    # Check headers
    auth_header = request.META.get('HTTP_AUTHORIZATION', 'No auth header')
    print(f"[DEBUG-TOKEN] Authorization header: {auth_header}")
    
    return Response({
        'success': True,
        'message': 'Token authentication successful',
        'user': {
            'id': request.user.id,
            'email': request.user.email,
            'role': getattr(request.user, 'role', None),
            'is_authenticated': request.user.is_authenticated
        }
    })

# Debug endpoint with no auth required to check headers
@api_view(['GET'])
@permission_classes([AllowAny])
def debug_headers(request):
    """Debug endpoint to check all request headers and auth details"""
    # Get all headers
    headers = {}
    meta_auth = {}
    
    # Get all META fields
    for key, value in request.META.items():
        if key.startswith('HTTP_'):
            headers[key] = str(value)
        # Add any potential auth-related keys
        if 'AUTH' in key.upper() or 'TOKEN' in key.upper():
            meta_auth[key] = str(value)
    
    # Check auth header specifically - try different possible keys
    auth_header = request.META.get('HTTP_AUTHORIZATION', 'Not found')
    raw_auth = request.META.get('Authorization', 'Not found')
    wsgi_auth = request.META.get('HTTP_AUTHORIZATION', 'Not found')
    
    # Check if request has user attached
    user_info = 'No user on request'
    if hasattr(request, 'user') and request.user.is_authenticated:
        user_info = {
            'id': request.user.id,
            'email': request.user.email, 
            'is_authenticated': request.user.is_authenticated,
            'role': getattr(request.user, 'role', 'Unknown')
        }
    
    print(f"[DEBUG-HEADERS] All Headers: {headers}")
    print(f"[DEBUG-HEADERS] AUTH META: {meta_auth}")
    print(f"[DEBUG-HEADERS] HTTP_AUTHORIZATION: {auth_header}")
    print(f"[DEBUG-HEADERS] Raw Authorization: {raw_auth}")
    print(f"[DEBUG-HEADERS] WSGI Authorization: {wsgi_auth}")
    print(f"[DEBUG-HEADERS] User info: {user_info}")
    
    return Response({
        'headers': headers,
        'meta_auth': meta_auth,
        'auth_header': auth_header,
        'raw_auth': raw_auth,
        'wsgi_auth': wsgi_auth,
        'user': user_info,
        'method': request.method,
        'path': request.path
    })

# API documentation setup
schema_view = get_schema_view(
    openapi.Info(
        title="KidzGo API",
        default_version='v1',
        description="API documentation for KidzGo",
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')),

    # Debug endpoints for token auth
    path('api/debug-token/', debug_token, name='debug_token'),
    path('api/debug-headers/', debug_headers, name='debug_headers'),

    # dj-rest-auth default auth + registration
    path('dj-rest-auth/', include('dj_rest_auth.urls')),
    path('dj-rest-auth/registration/', include('dj_rest_auth.registration.urls')),

    # Custom registration endpoint to avoid conflict
    path('dj-rest-auth/registration/custom/', PublicRegisterView.as_view(), name='rest_register'),

    path('accounts/', include('django.contrib.auth.urls')),

    # Allauth
    path('accounts/', include('allauth.urls')),
    path('accounts/profile/', profile_view, name='account_profile'),
    path('accounts/google/login/', RedirectView.as_view(url='/accounts/google/login/'), name='google_login'),
    
    # Custom logout URL that directly logs out without confirmation
    path('accounts/logout-direct/', 
         auth_views.LogoutView.as_view(next_page='/'), 
         name='logout_direct'),

    # Standard password reset URL pattern
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="account/password_reset_confirm.html",
            success_url="/accounts/login/?password_reset=success"
        ),
        name="password_reset_confirm",
    ),
    
    # Additional pattern for REST API password reset (for Postman testing)
    path(
        "account/reset-password/confirm/<uidb64>/<token>/",
        RedirectView.as_view(
            pattern_name='password_reset_confirm',
            query_string=True
        ),
    ),
    
    # Handle old links that might be in emails
    path(
        "accounts/reset/confirm/<uidb64>/<token>/",
        RedirectView.as_view(
            pattern_name='password_reset_confirm',
            query_string=True
        ),
    ),

    # API endpoints with clean URLs
    path('api/profile/', include('users.urls')),
    path('api/children/', include('children.urls')),
    path('api/providers/', include('providers.urls')),
    path('api/services/', include('services.urls')),

    # API docs
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Serve static and media files regardless of DEBUG mode
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
