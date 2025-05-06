from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from .models import User, Parent
from .serializers import UserSerializer, ParentSerializer
from rest_framework.permissions import AllowAny
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from dj_rest_auth.registration.views import SocialLoginView, RegisterView
from providers.models import ServiceProvider
from dj_rest_auth.registration.serializers import RegisterSerializer
from rest_framework import serializers

# Create your views here.

@login_required
def profile_view(request):
    return render(request, 'account/profile.html')

def home_view(request):
    return render(request, 'home.html')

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
            return Response({"error": f"Invalid role. Must be one of: {', '.join(valid_roles)}"}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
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
        return Response(serializer.data)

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
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter

# Custom registration serializer with role field
class CustomRegisterSerializer(RegisterSerializer):
    role = serializers.ChoiceField(choices=['parent', 'provider'], required=True)
    
    def get_cleaned_data(self):
        data = super().get_cleaned_data()
        data['role'] = self.validated_data.get('role', 'parent')
        return data
    
    def save(self, request):
        user = super().save(request)
        user.role = self.cleaned_data.get('role')
        user.save()
        return user

# Custom registration view
class CustomRegisterView(RegisterView):
    serializer_class = CustomRegisterSerializer

# Custom Google login with role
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
