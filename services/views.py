from django.shortcuts import render
from django.db.models import Avg, Count
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Service
from .serializers import ServiceSerializer
from .filters import ServiceFilter
from providers.models import ServiceProvider
from kidzgo.utils import format_validation_errors, error_response, success_response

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
    """
    ViewSet for viewing and editing Services with advanced search functionality
    
    Supports filtering by:
    - age (match services where age is between target_age_min and target_age_max)
    - category_name (partial, case-insensitive)
    - city (from provider)
    - provider_name
    - price range: price_min and price_max
    - week_day (check if it's in week_days)
    - start_time_after and end_time_before
    - keyword (searches in title and description)
    
    Supports ordering by:
    - price (use ordering=price or ordering=-price)
    - avg_rating (use ordering=avg_rating or ordering=-avg_rating)
    
    Example:
    /api/services?age=6&category_name=sports&city=naryn&price_min=500&price_max=1500&week_day=Mon&ordering=price
    """
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsServiceProviderOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ServiceFilter
    search_fields = ['title', 'description']
    ordering_fields = ['price', 'avg_rating']
    
    # Define custom ordering for avg_rating
    def get_queryset(self):
        """
        Return all active services or all services for staff users,
        with annotation for avg_rating to support ordering
        """
        queryset = Service.objects.all()
        
        # Only show active services for non-staff users
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True)
        
        # Annotate with average rating for ordering
        queryset = queryset.annotate(
            avg_rating=Avg('reviews__rating'),
            review_count=Count('reviews')
        )
        
        # Handle ordering for avg_rating manually as it's a calculated field
        ordering = self.request.query_params.get('ordering', None)
        if ordering == 'avg_rating':
            queryset = queryset.order_by('avg_rating', '-review_count')
        elif ordering == '-avg_rating':
            queryset = queryset.order_by('-avg_rating', '-review_count')
            
        return queryset
    
    def perform_create(self, serializer):
        """Set the provider automatically based on the authenticated user"""
        if self.request.user.role != 'provider':
            raise permissions.PermissionDenied(
                "You must have a provider role to create services. Please update your profile role first."
            )
        
        if not hasattr(self.request.user, 'provider_profile'):
            # Create provider profile if it doesn't exist
            provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
        else:
            provider = self.request.user.provider_profile
            
        serializer.save(provider=provider)
    
    def create(self, request, *args, **kwargs):
        """Override create to provide better error responses"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            try:
                self.perform_create(serializer)
                return success_response(
                    serializer.data, 
                    message="Service created successfully",
                    status_code=status.HTTP_201_CREATED
                )
            except permissions.PermissionDenied as e:
                return error_response(str(e), status_code=status.HTTP_403_FORBIDDEN)
        
        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to create service", errors=errors)

    def update(self, request, *args, **kwargs):
        """Override update to provide better error responses"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        
        if serializer.is_valid():
            try:
                self.perform_update(serializer)
                return success_response(
                    serializer.data,
                    message="Service updated successfully"
                )
            except permissions.PermissionDenied as e:
                return error_response(str(e), status_code=status.HTTP_403_FORBIDDEN)
        
        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to update service", errors=errors)
