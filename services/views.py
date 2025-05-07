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
        if not hasattr(self.request.user, 'provider_profile'):
            # Create provider profile if it doesn't exist
            provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
        else:
            provider = self.request.user.provider_profile
            
        serializer.save(provider=provider)
