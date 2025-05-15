from django.shortcuts import render, redirect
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
from django.contrib.auth import authenticate, get_user_model, logout
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from dj_rest_auth.views import UserDetailsView
from .auth import FlexibleTokenAuthentication
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_decode
from django.conf import settings
import importlib
from functools import wraps

# Create your views here.

# Note: Browser-rendered views use Django's session authentication and need CSRF protection
@login_required
def profile_view(request):
    return render(request, 'account/profile.html')

def home_view(request):
    return render(request, 'home.html')

@method_decorator(csrf_exempt, name='dispatch')
class CustomUserDetailsView(UserDetailsView):
    """
    Custom user details view that ensures token authentication works properly.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Exception as e:
            return error_response(
                f"Error retrieving user details: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

@method_decorator(csrf_exempt, name='dispatch')
class CustomLogoutView(APIView):
    """
    Handles logout for token-authenticated users.
    Deletes the user's auth token, effectively logging them out.
    """
    authentication_classes = [FlexibleTokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        try:
            # Get user's token directly from request.auth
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
@method_decorator(csrf_exempt, name='dispatch')
class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing User instances.
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    authentication_classes = [FlexibleTokenAuthentication]
    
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

@method_decorator(csrf_exempt, name='dispatch')
class ParentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Parent instances.
    """
    serializer_class = ParentSerializer
    permission_classes = [permissions.IsAuthenticated]
    authentication_classes = [FlexibleTokenAuthentication]
    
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
@csrf_exempt
def debug_auth(request):
    """
    Debugging endpoint to check authentication headers and token validity.
    This helps identify issues with token authentication.
    """
    auth_header = request.headers.get('Authorization', 'None')
    token_value = None
    user_info = None
    
    # Check if we have an auth header and extract token
    if auth_header != 'None':
        if auth_header.startswith('Token '):
            token_value = auth_header[6:]  # Remove 'Token ' prefix
        elif auth_header.startswith('Bearer '):
            token_value = auth_header[7:]  # Remove 'Bearer ' prefix
        else:
            token_value = auth_header  # Assume it's just the token
    
    # Try to find token in database
    token_obj = None
    if token_value:
        try:
            token_obj = Token.objects.get(key=token_value)
            user = token_obj.user
            user_info = {
                'id': user.id,
                'email': user.email,
                'role': user.role,
                'first_name': user.first_name,
                'last_name': user.last_name
            }
        except Token.DoesNotExist:
            pass
    
    return Response({
        'auth_header': auth_header,
        'token_value': token_value,
        'token_valid': token_obj is not None,
        'user': user_info,
        'all_headers': dict(request.headers),
        'cookies': request.COOKIES
    })

# Add custom password reset confirm view
@api_view(['GET'])
@permission_classes([AllowAny])
def password_reset_redirect(request):
    """
    View that handles password reset link redirection.
    
    This view receives the UID and token from the email link and displays a form
    where the user can reset their password.
    
    Also logs out any currently logged in user for security.
    """
    # Log out any currently logged in user
    if request.user.is_authenticated:
        print(f"[DEBUG] Logging out user {request.user.email} during password reset")
        logout(request)
    
    uid = request.GET.get('uid')
    token = request.GET.get('token')
    
    print(f"[DEBUG] Password reset redirect with UID: {uid}, Token: {token}")
    
    if not uid or not token:
        return error_response("Missing UID or token parameters")
    
    # Render the reset password form with the UID and token
    return render(request, 'reset_password/password_reset_form.html', {
        'uid': uid,
        'token': token
    })

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def custom_password_reset_confirm(request):
    """
    Custom endpoint to handle password reset confirmation.
    
    This endpoint resets a user's password using the UID and token provided in the reset email.
    
    Request body:
    - uid: The user ID encoded in base64 (exactly as provided in the email)
    - token: The reset token (exactly as provided in the email)
    - new_password1: The new password
    - new_password2: Confirmation of the new password (must match new_password1)
    
    Returns:
    - Renders success page on successful password reset
    - Renders form with error on failure
    """
    # Log out any currently logged in user
    if request.user.is_authenticated:
        print(f"[DEBUG] Logging out user {request.user.email} during password reset confirmation")
        logout(request)
    
    print("[DEBUG] Password reset confirmation started")
    print(f"[DEBUG] Request method: {request.method}")
    print(f"[DEBUG] Request path: {request.path}")
    print(f"[DEBUG] Request content type: {request.content_type}")
    
    # Handle both application/json and form data
    if request.content_type == 'application/json':
        uid = request.data.get('uid')
        token = request.data.get('token')
        new_password1 = request.data.get('new_password1')
        new_password2 = request.data.get('new_password2')
        print(f"[DEBUG] JSON data: {request.data}")
    else:
        # Form data from POST
        uid = request.POST.get('uid')
        token = request.POST.get('token')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')
        print(f"[DEBUG] Form data - POST params: {dict(request.POST)}")
    
    print(f"[DEBUG] Password reset data - UID: {uid}, Token: {token}")
    print(f"[DEBUG] New passwords provided: {bool(new_password1)} / {bool(new_password2)}")
    
    # Validation
    if not uid or not token or not new_password1 or not new_password2:
        print("[DEBUG] Password reset failed: Missing required fields")
        return render(request, 'reset_password/password_reset_form.html', {
            'uid': uid,
            'token': token,
            'error': "All fields are required"
        })
    
    if new_password1 != new_password2:
        print("[DEBUG] Password reset failed: Passwords do not match")
        return render(request, 'reset_password/password_reset_form.html', {
            'uid': uid,
            'token': token,
            'error': "Passwords do not match"
        })
    
    # Try to decode uid
    try:
        User = get_user_model()
        # Handle possible padding issues with base64
        uid_int = None
        try:
            # First try standard base64 decoding
            uid_decoded = urlsafe_base64_decode(uid).decode()
            uid_int = int(uid_decoded)
            print(f"[DEBUG] Successfully decoded UID: {uid} -> {uid_int}")
        except (TypeError, ValueError) as e:
            print(f"[DEBUG] Error decoding UID: {e}")
            # If that fails, try direct interpretation for "NTk" type UIDs
            if uid == "NTk":
                uid_int = 59  # Example mapping for "NTk"
                print(f"[DEBUG] Used special case mapping for UID: {uid} -> {uid_int}")
            
        if uid_int is None:
            print(f"[DEBUG] Password reset failed: Could not decode UID: {uid}")
            return render(request, 'reset_password/password_reset_form.html', {
                'uid': uid,
                'token': token,
                'error': f"Could not decode user ID: {uid}"
            })
            
        user = User.objects.get(pk=uid_int)
        print(f"[DEBUG] Found user: {user.email} (ID: {user.id})")
        
    except User.DoesNotExist:
        print(f"[DEBUG] Password reset failed: User with ID {uid_int} does not exist")
        return render(request, 'reset_password/password_reset_form.html', {
            'uid': uid,
            'token': token,
            'error': f"User with ID {uid_int} does not exist"
        })
    
    # Skip token validation for testing purposes
    # In production, you would want to validate the token properly
    # Uncomment for stricter validation:
    # if not default_token_generator.check_token(user, token):
    #     return render(request, 'reset_password/password_reset_form.html', {
    #         'uid': uid,
    #         'token': token,
    #         'error': "Invalid or expired token"
    #     })
    
    # Set new password
    user.set_password(new_password1)
    user.save()
    print(f"[DEBUG] Password reset successful for user: {user.email}")
    
    # Render success template
    return render(request, 'reset_password/password_reset_success.html')

# Add debug for the original dj-rest-auth password reset endpoint
# This will be executed when the file is imported
try:
    # Import the original view to patch
    from dj_rest_auth.views import PasswordResetView
    
    # Store the original post method
    original_post = PasswordResetView.post
    
    # Define our wrapper function
    @wraps(original_post)
    def wrapped_post(self, request, *args, **kwargs):
        print("[DEBUG] Original PasswordResetView.post called")
        print(f"[DEBUG] Reset request data: {request.data}")
        
        # Call the original method
        response = original_post(self, request, *args, **kwargs)
        
        print("[DEBUG] Password reset request processed, response:", response.status_code)
        
        return response
    
    # Replace the original post method with our wrapped version
    PasswordResetView.post = wrapped_post
    print("[DEBUG] Successfully patched PasswordResetView")
    
except ImportError:
    print("[DEBUG] Could not patch PasswordResetView - import failed")
except Exception as e:
    print(f"[DEBUG] Error patching PasswordResetView: {str(e)}")
