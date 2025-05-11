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
from kidzgo.utils import format_validation_errors, error_response, success_response, csrf_exempt_api_view
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from users.models import User
from kidzgo.auth import SimpleTokenAuthentication
from rest_framework.authentication import TokenAuthentication


class IsServiceProviderOrReadOnly(permissions.BasePermission):
    """
    Permission to allow providers to edit their own services and others to read them
    """
    def has_permission(self, request, view):
        # Debug: Log permission check
        print(f"[DEBUG-PERM] has_permission check for {request.method} {request.path}")
        print(f"[DEBUG-PERM] User authenticated: {request.user.is_authenticated}")
        
        # Allow GET requests for everyone
        if request.method in permissions.SAFE_METHODS:
            print("[DEBUG-PERM] Safe method allowed")
            return True
            
        # Check if user is authenticated
        if not request.user.is_authenticated:
            print("[DEBUG-PERM] User not authenticated")
            return False
            
        # For POST/PUT/PATCH/DELETE, check if user has provider role
        # Force fetch role from database if using token auth
        try:
            print(f"[DEBUG-PERM] User ID: {request.user.id}, Email: {request.user.email}")
            print(f"[DEBUG-PERM] User role: {request.user.role}")
            has_permission = request.user.role == 'provider'
            print(f"[DEBUG-PERM] Is provider role: {has_permission}")
            return has_permission
        except Exception as e:
            print(f"[DEBUG-PERM] Error checking permissions: {str(e)}")
            return False
        
    def has_object_permission(self, request, view, obj):
        # Debug: Log object permission check
        print(f"[DEBUG-PERM] has_object_permission check for {request.method} {request.path}")
        
        # Allow GET requests for everyone
        if request.method in permissions.SAFE_METHODS:
            print("[DEBUG-PERM] Safe method allowed for object")
            return True
            
        # For POST/PUT/PATCH/DELETE, check if user has access to this service
        # Get fresh user object if using token auth
        user_id = request.user.id
        print(f"[DEBUG-PERM] Checking if user {user_id} has access to service {obj.id}")
        try:
            provider = ServiceProvider.objects.get(user_id=user_id)
            has_permission = obj.provider.id == provider.id
            print(f"[DEBUG-PERM] User provider ID: {provider.id}, Service provider ID: {obj.provider.id}")
            print(f"[DEBUG-PERM] Has object permission: {has_permission}")
            return has_permission
        except ServiceProvider.DoesNotExist:
            print(f"[DEBUG-PERM] ServiceProvider does not exist for user {user_id}")
            return False
        except Exception as e:
            print(f"[DEBUG-PERM] Error in object permission check: {str(e)}")
            return False


@method_decorator(csrf_exempt, name='dispatch')
class ServiceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Services with advanced search functionality
    """
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsServiceProviderOrReadOnly]
    authentication_classes = [SimpleTokenAuthentication]  # Use simple token auth
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ServiceFilter
    search_fields = ['title', 'description']
    ordering_fields = ['price', 'avg_rating']

    def dispatch(self, request, *args, **kwargs):
        # Debug: Print auth header in raw form
        print(f"[DEBUG-VIEW] Dispatching {request.method} {request.path}")
        
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        print(f"[DEBUG-VIEW] Raw Authorization header: {auth_header}")
        
        # Print user auth status
        user = getattr(request, 'user', None)
        if user:
            print(f"[DEBUG-VIEW] User authenticated: {user.is_authenticated}")
            if user.is_authenticated:
                print(f"[DEBUG-VIEW] User ID: {user.id}, Email: {user.email}")
                print(f"[DEBUG-VIEW] User role: {getattr(user, 'role', 'Unknown')}")
        else:
            print("[DEBUG-VIEW] No user on request")
            
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        print(f"[DEBUG-VIEW] get_queryset called by {self.request.method} {self.request.path}")
        print(f"[DEBUG-VIEW] User authenticated: {self.request.user.is_authenticated}")
        
        queryset = Service.objects.all()

        if not self.request.user.is_staff:
            print(f"[DEBUG-VIEW] User is not staff, filtering active only")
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

        print(f"[DEBUG-VIEW] Returning {queryset.count()} services")
        return queryset

    def perform_create(self, serializer):
        # Get user_id from token
        user_id = self.request.user.id
        
        # Get fresh user from database
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise PermissionDenied("User not found.")
        
        # Check if user has provider role
        if user.role != 'provider':
            raise PermissionDenied(
                "You must have a provider role to create services. Please update your profile role first."
            )
        
        # Get or create provider profile
        try:
            provider = ServiceProvider.objects.get(user_id=user_id)
        except ServiceProvider.DoesNotExist:
            provider = ServiceProvider.objects.create(user=user)
        
        # Save with provider
        serializer.save(provider=provider)

    def create(self, request, *args, **kwargs):
        try:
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
                except Exception as e:
                    return error_response(f"Error creating service: {str(e)}", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
            errors = format_validation_errors(serializer.errors)
            return error_response("Failed to create service", errors=errors)
            
        except Exception as e:
            return error_response(f"Unexpected error: {str(e)}", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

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
