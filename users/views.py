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



# Create your views here.

# Note: Browser-rendered views use Django's session authentication and need CSRF protection
@login_required
def profile_view(request):
    return render(request, 'account/profile.html')

def home_view(request):
    return render(request, 'home.html')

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

@api_view(['GET'])
@permission_classes([AllowAny])
def test_token_auth(request):
    """
    Manually test token authentication from raw request
    """
    print("[DEBUG-TEST] Raw token test endpoint accessed")
    
    # Get auth header
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    print(f"[DEBUG-TEST] Auth header: {auth_header}")
    
    # Try to manually authenticate
    if auth_header.startswith('Token '):
        token_key = auth_header.split(' ')[1].strip()
        print(f"[DEBUG-TEST] Extracted token: {token_key[:10]}...")
        
        # Look up token in database
        try:
            token = Token.objects.get(key=token_key)
            user = token.user
            print(f"[DEBUG-TEST] Token found! User: {user.email}, ID: {user.id}")
            
            return Response({
                'success': True,
                'message': 'Manual token authentication successful',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'role': user.role
                }
            })
        except Token.DoesNotExist:
            print("[DEBUG-TEST] Token not found in database")
            return Response({
                'error': 'Token not found in database',
                'token_prefix': token_key[:10] if len(token_key) > 10 else token_key
            }, status=401)
    
    # No valid auth header
    return Response({
        'error': 'No valid token in authorization header',
        'header': auth_header
    }, status=401)

@api_view(['GET'])
@permission_classes([AllowAny])
def raw_auth_test(request):
    """Raw token authentication test"""
    print("[DEBUG-RAW] Starting raw auth test")
    
    # Get authorization header
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    print(f"[DEBUG-RAW] Authorization header: {auth_header}")
    
    # Check the token directly
    if auth_header.startswith('Token '):
        token_key = auth_header.split(' ', 1)[1].strip()
        print(f"[DEBUG-RAW] Token key extracted: {token_key[:10]}...")
        
        # Try to get user directly from token
        try:
            token = Token.objects.get(key=token_key)
            user = token.user
            print(f"[DEBUG-RAW] Found user {user.email} (ID: {user.id}) with role {user.role}")
            
            # Create a fresh response with user info
            return Response({
                'raw_auth_success': True,
                'token_key': token_key[:10] + "...",
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'role': user.role,
                    'is_active': user.is_active
                }
            })
        except Token.DoesNotExist:
            print(f"[DEBUG-RAW] Token {token_key[:10]}... not found in database")
            return Response({
                'raw_auth_success': False,
                'error': 'Token not found in database',
                'token_prefix': token_key[:10]
            }, status=401)
    
    # No token found
    return Response({
        'raw_auth_success': False,
        'error': 'No token in authorization header',
        'header': auth_header
    }, status=401)

@api_view(['GET'])
@permission_classes([AllowAny])
def direct_token_query(request):
    """Directly query the token in the database with SQL"""
    print("[DEBUG-SQL] Starting direct token SQL query")
    
    # Extract token from header
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if not auth_header.startswith('Token '):
        return Response({
            'error': 'No valid token header found',
            'header': auth_header
        }, status=400)
    
    token_key = auth_header.split(' ', 1)[1].strip()
    print(f"[DEBUG-SQL] Token key: {token_key[:10]}...")
    
    # Query token directly with SQL
    from django.db import connection
    with connection.cursor() as cursor:
        # Query the token
        cursor.execute(
            "SELECT a.id, a.key, a.created, b.id, b.email, b.role, b.is_active FROM authtoken_token a " +
            "JOIN users_user b ON a.user_id = b.id WHERE a.key = %s", 
            [token_key]
        )
        row = cursor.fetchone()
        
        if row:
            token_id, token_key_db, token_created, user_id, user_email, user_role, user_active = row
            print(f"[DEBUG-SQL] Found token for user {user_email} (ID: {user_id})")
            
            return Response({
                'sql_query_success': True,
                'token': {
                    'id': token_id,
                    'key': token_key_db[:10] + "...",
                    'created': token_created
                },
                'user': {
                    'id': user_id,
                    'email': user_email,
                    'role': user_role,
                    'is_active': user_active
                }
            })
        else:
            print("[DEBUG-SQL] No token found in database")
            return Response({
                'sql_query_success': False,
                'error': 'Token not found in database',
                'token_key': token_key[:10] + "..."
            }, status=404)
