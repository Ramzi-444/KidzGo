from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.contrib.auth import views as auth_views

from users.views import profile_view, home_view, CustomLogoutView
from users.auth_views import PublicRegisterView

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

    # Custom token logout (takes precedence)
    path('dj-rest-auth/logout/', CustomLogoutView.as_view(), name='rest_logout'),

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

    # Password reset patterns
    path(
        'password-reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='account/password_reset_confirm.html',
            success_url='/accounts/login/?password_reset=success'
        ),
        name='password_reset_confirm'
    ),
    # Legacy/reset redirects
    path(
        'account/reset-password/confirm/<uidb64>/<token>/',
        RedirectView.as_view(
            pattern_name='password_reset_confirm',
            query_string=True
        )
    ),
    path(
        'accounts/reset/confirm/<uidb64>/<token>/',
        RedirectView.as_view(
            pattern_name='password_reset_confirm',
            query_string=True
        )
    ),

    # API endpoints
    path('api/profile/', include('users.urls')),
    path('api/children/', include('children.urls')),
    path('api/providers/', include('providers.urls')),
    path('api/services/', include('services.urls')),

    # API documentation
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Serve static and media in DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
