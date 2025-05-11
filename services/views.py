from django.shortcuts import render
from django.db.models import Avg, Count
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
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
        if request.method in permissions.SAFE_METHODS:
            return True
        return hasattr(request.user, 'provider_profile') and obj.provider == request.user.provider_profile


class ServiceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Services with advanced search functionality
    """
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsServiceProviderOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ServiceFilter
    search_fields = ['title', 'description']
    ordering_fields = ['price', 'avg_rating']

    def get_queryset(self):
        queryset = Service.objects.all()

        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True)

        queryset = queryset.annotate(
            avg_rating=Avg('reviews__rating'),
            review_count=Count('reviews')
        )

        ordering = self.request.query_params.get('ordering', None)
        if ordering == 'avg_rating':
            queryset = queryset.order_by('avg_rating', '-review_count')
        elif ordering == '-avg_rating':
            queryset = queryset.order_by('-avg_rating', '-review_count')

        return queryset

    def perform_create(self, serializer):
        if self.request.user.role != 'provider':
            raise PermissionDenied(
                "You must have a provider role to create services. Please update your profile role first."
            )

        if not hasattr(self.request.user, 'provider_profile'):
            provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
        else:
            provider = self.request.user.provider_profile

        serializer.save(provider=provider)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            try:
                self.perform_create(serializer)
                return success_response(
                    serializer.data,
                    message="Service created successfully",
                    status_code=status.HTTP_201_CREATED
                )
            except PermissionDenied as e:
                return error_response(str(e), status_code=status.HTTP_403_FORBIDDEN)

        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to create service", errors=errors)

    def update(self, request, *args, **kwargs):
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
            except PermissionDenied as e:
                return error_response(str(e), status_code=status.HTTP_403_FORBIDDEN)

        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to update service", errors=errors)
