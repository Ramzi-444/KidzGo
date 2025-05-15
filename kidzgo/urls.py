from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.contrib.auth import views as auth_views

from users.views import profile_view, home_view, CustomLogoutView, debug_auth, custom_password_reset_confirm, password_reset_redirect
from users.auth_views import PublicRegisterView, EnhancedUserDetailsView

# Swagger / OpenAPI setup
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
    # Web views
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')),

    # Debug endpoints
    path('api/debug/auth/', debug_auth, name='debug_auth'),

    # Password reset
    path('reset-password/', password_reset_redirect, name='password_reset_redirect'),
    path('dj-rest-auth/password/reset/redirect/', password_reset_redirect, name='password_reset_redirect_path'),

    # Custom API endpoints for auth
    path('dj-rest-auth/logout/', CustomLogoutView.as_view(), name='rest_logout'),
    path('dj-rest-auth/user/', EnhancedUserDetailsView.as_view(), name='rest_user_details'),
    path('dj-rest-auth/password/reset/confirm/', custom_password_reset_confirm, name='rest_password_reset_confirm'),
    path('dj-rest-auth/password/reset/confirm', custom_password_reset_confirm, name='rest_password_reset_confirm_no_slash'),

    # dj-rest-auth endpoints
    path('dj-rest-auth/', include('dj_rest_auth.urls')),
    path('dj-rest-auth/registration/', include('dj_rest_auth.registration.urls')),
    # Custom registration endpoint
    path('dj-rest-auth/registration/custom/', PublicRegisterView.as_view(), name='rest_register'),

    # Django auth URLs
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/logout-direct/',
         auth_views.LogoutView.as_view(next_page='/'),
         name='logout_direct'),

    # Allauth URLs
    path('accounts/', include('allauth.urls')),
    path('accounts/profile/', profile_view, name='account_profile'),
    path('accounts/google/login/',
         RedirectView.as_view(url='/accounts/google/login/'),
         name='google_login'),

    # API endpoints
    path('api/profile/', include('users.urls')),
    path('api/children/', include('children.urls')),
    path('api/providers/', include('providers.urls')),
    path('api/services/', include('services.urls')),
    path('api/bookings/', include('bookings.urls')),
    path('api/reviews/', include('reviews.urls')),

    # API documentation
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Serve static and media in DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
