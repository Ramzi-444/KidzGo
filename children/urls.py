from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'children'

router = DefaultRouter()
router.register(r'children', views.ChildViewSet, basename='child')

urlpatterns = [
    path('api/', include(router.urls)),
] 