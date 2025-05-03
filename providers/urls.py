from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'providers'

router = DefaultRouter()
router.register(r'categories', views.ServiceCategoryViewSet, basename='category')
router.register(r'providers', views.ServiceProviderViewSet, basename='provider')
router.register(r'documents', views.ProviderDocumentViewSet, basename='document')

urlpatterns = [
    path('api/', include(router.urls)),
] 