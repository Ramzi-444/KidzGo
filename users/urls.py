from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'users'

router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'parents', views.ParentViewSet, basename='parent')

urlpatterns = [
    path('profile/', views.profile_view, name='profile'),
    path('api/', include(router.urls)),
]