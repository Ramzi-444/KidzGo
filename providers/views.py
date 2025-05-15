from django.shortcuts import render, get_object_or_404
from rest_framework import viewsets, permissions, status, parsers, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import ServiceCategory, ServiceProvider, ProviderDocument
from .serializers import ServiceCategorySerializer, ServiceProviderSerializer, ProviderDocumentSerializer
from users.models import User
from services.models import Service
from services.serializers import ServiceSerializer
from kidzgo.utils import format_validation_errors, error_response, success_response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.authentication import TokenAuthentication
from users.auth import FlexibleTokenAuthentication
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

# Create your views here.

class IsProviderUser(permissions.BasePermission):
    """Permission to only allow provider access to their own profile"""
    def has_permission(self, request, view):
        # For the 'me' action, we want to allow access even if the role hasn't been set yet
        # The me endpoint itself will handle telling the user they need to set their role
        if view.action == 'me':
            return request.user.is_authenticated
        
        # For other actions, check if the user has the provider role
        return request.user.is_authenticated and request.user.role == 'provider'
        
    def has_object_permission(self, request, view, obj):
        # Only allow providers to edit their own profile
        return obj.user == request.user

@method_decorator(csrf_exempt, name='dispatch')
class ServiceCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing and editing Service Categories"""
    queryset = ServiceCategory.objects.all()
    serializer_class = ServiceCategorySerializer
    permission_classes = [permissions.AllowAny]  # Allow public access
    authentication_classes = [FlexibleTokenAuthentication]
    
    def get_permissions(self):
        """Allow public access for list and retrieve, but restrict other actions"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        # Allow public access for list and retrieve
        return [permissions.AllowAny()]

@method_decorator(csrf_exempt, name='dispatch')
class ServiceProviderViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing and editing Service Provider profiles"""
    serializer_class = ServiceProviderSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsProviderUser]
    authentication_classes = [FlexibleTokenAuthentication]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ['business_name', 'user__first_name', 'user__last_name', 'city', 'bio']
    
    def get_permissions(self):
        """Allow read access to anyone, but require authentication for modifications"""
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'me']:
            return [permissions.IsAuthenticated(), IsProviderUser()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        """Return all providers for staff, or only the user's profile for provider users"""
        # For list/detail/services, return verified providers to everyone
        if self.action in ['list', 'retrieve', 'services']:
            return ServiceProvider.objects.filter(is_verified=True)
            
        # For staff users, return all providers
        if self.request.user.is_staff:
            return ServiceProvider.objects.all()
            
        # For provider users, return their own profile
        if self.request.user.is_authenticated and self.request.user.role == 'provider':
            return ServiceProvider.objects.filter(user=self.request.user)
            
        return ServiceProvider.objects.none()
    
    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Get or update the provider profile of the current user"""
        # Check for token in query params if not authenticated via header
        if not request.user.is_authenticated:
            # Try to get token from query params
            token_param = request.query_params.get('Authorization') or request.query_params.get('token')
            if token_param:
                # Strip 'Token ' prefix if it exists
                if token_param.startswith('Token '):
                    token_param = token_param[6:]
                
                # Try to authenticate with this token
                try:
                    from rest_framework.authtoken.models import Token
                    token = Token.objects.get(key=token_param)
                    user = token.user
                    request.user = user
                except Exception as e:
                    return error_response(
                        "Invalid token provided in query parameter. Please use the Authorization header instead.",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
            else:
                return error_response(
                    "Authentication credentials were not provided. Please include an Authorization header.",
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
        
        # Create a provider profile regardless of role
        provider, created = ServiceProvider.objects.get_or_create(user=request.user)
        
        # If user doesn't have provider role yet, give helpful information
        if request.user.role != 'provider':
            # For GET requests, return the profile but with a warning
            if request.method == 'GET':
                serializer = self.get_serializer(provider)
                data = serializer.data
                return Response({
                    "warning": "Your user account doesn't have the provider role yet. To become a provider, please update your role using the /api/profile/users/update_role/ endpoint with {'role': 'provider'}.",
                    "data": data,
                    "role_update_endpoint": "/api/profile/users/update_role/",
                    "current_role": request.user.role
                })
        
        # Normal flow for all users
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
    
    @action(detail=True, methods=['get'])
    def services(self, request, pk=None):
        """Get all services offered by a specific provider"""
        provider = get_object_or_404(ServiceProvider, pk=pk)
        
        # Only return active services unless user is staff or the provider themselves
        if request.user.is_authenticated and (request.user.is_staff or (request.user.role == 'provider' and provider.user == request.user)):
            services = Service.objects.filter(provider=provider)
        else:
            services = Service.objects.filter(provider=provider, is_active=True)
            
        serializer = ServiceSerializer(services, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        # Check if user already has a provider profile
        if ServiceProvider.objects.filter(user=request.user).exists():
            # Option 1: Return the existing profile
            provider = ServiceProvider.objects.get(user=request.user)
            serializer = self.get_serializer(provider)
            return Response(
                {
                    "success": True,
                    "message": "You already have a provider profile. Use PATCH or PUT to update it.",
                    "data": serializer.data
                }, 
                status=status.HTTP_200_OK
            )
        
        # Continue with standard create process
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)  # This will call your perform_create method
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        """Set the authenticated user as the provider owner"""
        serializer.save(user=self.request.user)

@method_decorator(csrf_exempt, name='dispatch')
class ProviderDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for provider documents"""
    serializer_class = ProviderDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    authentication_classes = [FlexibleTokenAuthentication]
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
