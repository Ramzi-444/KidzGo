from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'children'

router = DefaultRouter()
router.register(r'', views.ChildViewSet, basename='child')

urlpatterns = [
    path('', include(router.urls)),
] 