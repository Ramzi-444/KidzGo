from django.shortcuts import render
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from .models import Service
from .serializers import ServiceSerializer
from providers.models import ServiceProvider

class IsServiceProviderOrReadOnly(permissions.BasePermission):
    """
    Permission to allow providers to edit their own services and others to read them
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner
        return hasattr(request.user, 'provider_profile') and obj.provider == request.user.provider_profile

class ServiceViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing and editing Services"""
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated, IsServiceProviderOrReadOnly]
    
    def get_queryset(self):
        """Return all active services or all services for staff users"""
        queryset = Service.objects.all()
        
        # Only show active services for non-staff users
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True)
            
        # Filter by category if provided
        category_id = self.request.query_params.get('category', None)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
            
        # Filter by provider if provided
        provider_id = self.request.query_params.get('provider', None)
        if provider_id:
            queryset = queryset.filter(provider_id=provider_id)
            
        return queryset
    
    def perform_create(self, serializer):
        """Set the provider automatically based on the authenticated user"""
        if not hasattr(self.request.user, 'provider_profile'):
            # Create provider profile if it doesn't exist
            provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
        else:
            provider = self.request.user.provider_profile
            
        serializer.save(provider=provider)
