"""
URL configuration for kidzgo project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from users.views import profile_view, home_view

urlpatterns = [
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')),
    path('dj-rest-auth/', include('dj_rest_auth.urls')),
    path('dj-rest-auth/registration/', include('dj_rest_auth.registration.urls')),
    path('dj-rest-auth/password/reset/confirm/<str:uidb64>/<str:token>/', 
         include('dj_rest_auth.urls')),
    path('accounts/', include('allauth.urls')),
    path('accounts/profile/', profile_view, name='account_profile'),
    path('accounts/google/login/', RedirectView.as_view(url='/accounts/google/login/'), name='google_login'),
    
    # New API endpoints for profiles, children, and providers
    path('api/profile/', include('users.urls')),  # Changed from accounts.urls to users.urls
    path('api/', include('children.urls')),
    path('api/service/', include('providers.urls')),
    path('api/', include('services.urls')),  # Services API endpoints
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
