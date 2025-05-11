from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from dj_rest_auth.registration.views import RegisterView
from .views import verify_token, get_token, test_token_auth, raw_auth_test, direct_token_query

app_name = 'users'

router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'parents', views.ParentViewSet, basename='parent')

urlpatterns = [
    path('profile/', views.profile_view, name='profile'),
    path('google/login/token/', views.GoogleLogin.as_view(), name='google_login_by_token'),
    path('google/login/token/with-role/', views.GoogleLoginWithRole.as_view(), name='google_login_with_role'),
    path('register/', views.CustomRegisterView.as_view(), name='custom_register'),
    path('', include(router.urls)),
    path('verify-token/', verify_token, name='verify-token'),
    path('get-token/', get_token, name='get-token'),
    path('test-token/', test_token_auth, name='test-token'),
    path('raw-auth-test/', raw_auth_test, name='raw-auth-test'),
    path('direct-token-query/', direct_token_query, name='direct-token-query'),
]