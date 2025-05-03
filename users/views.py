from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from .models import User, Parent
from .serializers import UserSerializer, ParentSerializer
from rest_framework.permissions import AllowAny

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

@api_view(['POST'])
@permission_classes([AllowAny])
def google_login(request):
    access_token = request.data.get('access_token')
    # Validate the token with Google
    # Create or update the user
    # Return a Django token
    return Response({'token': token})
