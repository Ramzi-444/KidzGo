from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from .models import User, Parent
from .serializers import UserSerializer, ParentSerializer, CustomRegisterSerializer
from rest_framework.permissions import AllowAny
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from dj_rest_auth.registration.views import SocialLoginView, RegisterView
from providers.models import ServiceProvider
from kidzgo.utils import format_validation_errors, error_response, success_response
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.views import APIView
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication

# Create your views here.

# Note: Browser-rendered views use Django's session authentication and need CSRF protection
@login_required
def profile_view(request):
    return render(request, 'account/profile.html')

def home_view(request):
    return render(request, 'home.html')

@method_decorator(csrf_exempt, name='dispatch')
class CustomLogoutView(APIView):
    """
    Handles logout for token-authenticated users.
    Deletes the user's auth token, effectively logging them out.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        try:
            # Get user's token
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Token '):
                return error_response(
                    "Invalid authorization header. Format should be: Token <token_key>",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Delete the token
            token = request.auth
            if token:
                token.delete()
                return success_response(
                    data={},
                    message="Successfully logged out",
                    status_code=status.HTTP_200_OK
                )
            else:
                return error_response(
                    "No valid token found",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return error_response(
                f"Error during logout: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# Note: API views using TokenAuthentication do not need CSRF protection
# Our middleware exempts these automatically based on URL pattern
class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing User instances.
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Return only the current user (for security)
        return User.objects.filter(id=self.request.user.id)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
        
    @action(detail=False, methods=['post'])
    def update_role(self, request):
        """
        Update user role and create corresponding profile
        """
        user = request.user
        role = request.data.get('role')
        
        # Only allow parent or provider roles
        valid_roles = ['parent', 'provider']
        if not role or role not in valid_roles:
            return error_response(
                f"Please select a valid role. Available options are: {', '.join(valid_roles)}"
            )
        
        # Only update if role is different
        if user.role != role:
            # Update user role
            user.role = role
            user.save()
            
            # Create profile if it doesn't exist
            if role == 'parent':
                Parent.objects.get_or_create(user=user)
            elif role == 'provider':
                ServiceProvider.objects.get_or_create(user=user)
            
        serializer = self.get_serializer(user)
        return success_response(
            serializer.data,
            message=f"Role successfully updated to {role}"
        )

class ParentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Parent instances.
    """
    serializer_class = ParentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Users can only see their own parent profile
        if self.request.user.is_staff:
            return Parent.objects.all()
        return Parent.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Get or update the parent profile of the current user"""
        parent, created = Parent.objects.get_or_create(user=request.user)
        
        if request.method == 'GET':
            serializer = self.get_serializer(parent)
            return Response(serializer.data)
        
        # Update profile
        serializer = self.get_serializer(parent, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return success_response(
                serializer.data,
                message="Parent profile updated successfully"
            )
        
        # Format validation errors
        errors = format_validation_errors(serializer.errors)
        return error_response("Failed to update parent profile", errors=errors)

# Social auth views - exempted from CSRF by middleware
class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter

# Custom registration view using our custom serializer
class CustomRegisterView(RegisterView):
    serializer_class = CustomRegisterSerializer

# Custom Google login with role - CSRF exempt for token auth
@method_decorator(csrf_exempt, name='dispatch')
class GoogleLoginWithRole(GoogleLogin):
    def post(self, request, *args, **kwargs):
        # First perform the standard social login
        response = super().post(request, *args, **kwargs)
        
        # If login was successful and a role was provided, update the user's role
        if response.status_code == 200 and 'role' in request.data:
            role = request.data.get('role')
            if role in ['parent', 'provider']:
                user = self.user
                # Only update if role is different
                if user.role != role:
                    user.role = role
                    user.save()
        
        return response

def perform_create(self, serializer):
    if self.request.user.role != 'provider':
        raise permissions.PermissionDenied(
            "You must have a provider role to create services. Please update your profile role first."
        )
    if not hasattr(self.request.user, 'provider_profile'):
        provider, _ = ServiceProvider.objects.get_or_create(user=self.request.user)
    else:
        provider = self.request.user.provider_profile
    serializer.save(provider=provider)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def verify_token(request):
    """
    Simple endpoint to verify if a token is valid.
    Returns user info if token is valid, 401 if not.
    """
    return success_response({
        'id': request.user.id,
        'email': request.user.email,
        'role': request.user.role,
        'is_authenticated': request.user.is_authenticated,
        'has_provider_profile': hasattr(request.user, 'provider_profile'),
    }, message="Token is valid")

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def get_token(request):
    """
    Endpoint to easily get a token for testing.
    Provide email and password to get a valid token.
    """
    email = request.data.get('email')
    password = request.data.get('password')
    
    if not email or not password:
        return error_response("Email and password are required")
    
    user = authenticate(email=email, password=password)
    
    if user:
        token, created = Token.objects.get_or_create(user=user)
        return success_response({
            'token': token.key,
            'use_with': f'Authorization: Token {token.key}',
            'user_id': user.id,
            'email': user.email,
            'role': user.role,
            'is_authenticated': user.is_authenticated,
            'has_provider_profile': hasattr(user, 'provider_profile'),
        }, message="Token generated successfully")
    else:
        return error_response("Invalid email or password")
