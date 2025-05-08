from django.shortcuts import render
from rest_framework import viewsets, permissions, status, parsers
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import ServiceCategory, ServiceProvider, ProviderDocument
from .serializers import ServiceCategorySerializer, ServiceProviderSerializer, ProviderDocumentSerializer
from users.models import User
from kidzgo.utils import format_validation_errors, error_response, success_response

# Create your views here.

class IsProviderUser(permissions.BasePermission):
    """Permission to only allow provider access to their own profile"""
    def has_object_permission(self, request, view, obj):
        # Only allow providers to edit their own profile
        return obj.user == request.user

class ServiceCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing and editing Service Categories"""
    queryset = ServiceCategory.objects.all()
    serializer_class = ServiceCategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_permissions(self):
        """Only allow staff users to create/update/delete categories"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

class ServiceProviderViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing and editing Service Provider profiles"""
    serializer_class = ServiceProviderSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]
    
    def get_queryset(self):
        """Return all providers for staff, or only the user's profile for provider users"""
        if self.request.user.is_staff:
            return ServiceProvider.objects.all()
        # Non-staff can only see verified providers
        if self.action == 'list':
            return ServiceProvider.objects.filter(is_verified=True)
        # For detail views, return own profile for providers
        if self.request.user.role == 'provider':
            return ServiceProvider.objects.filter(user=self.request.user)
        return ServiceProvider.objects.none()
    
    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Get or update the provider profile of the current user"""
        if request.user.role != 'provider':
            return error_response(
                "You must have a provider role to access this endpoint. Please update your role first.",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        provider, created = ServiceProvider.objects.get_or_create(user=request.user)
        
        if request.method == 'GET':
            serializer = self.get_serializer(provider)
            return Response(serializer.data)
        
        # Update profile
        serializer = self.get_serializer(provider, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return success_response(
                serializer.data, 
                message="Provider profile updated successfully"
            )
        
        # Format validation errors
        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to update provider profile", errors=errors)

class ProviderDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for provider documents"""
    serializer_class = ProviderDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    
    def get_queryset(self):
        """Users can only see documents belonging to their provider profile"""
        if self.request.user.is_staff:
            return ProviderDocument.objects.all()
        if self.request.user.role == 'provider':
            try:
                provider = ServiceProvider.objects.get(user=self.request.user)
                return ProviderDocument.objects.filter(provider=provider)
            except ServiceProvider.DoesNotExist:
                pass
        return ProviderDocument.objects.none()
    
    def perform_create(self, serializer):
        """Set provider automatically based on the authenticated user"""
        provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
        serializer.save(provider=provider)
