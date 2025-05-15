from django.shortcuts import render
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from .models import Child
from .serializers import ChildSerializer
from users.models import Parent
from users.auth import FlexibleTokenAuthentication
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

class IsParentOfChild(permissions.BasePermission):
    """
    Custom permission to only allow parents to edit their own children.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any parent
        if request.method in permissions.SAFE_METHODS:
            return obj.parent.user == request.user
        # Write permissions are only allowed to the parent of the child
        return obj.parent.user == request.user

@method_decorator(csrf_exempt, name='dispatch')
class ChildViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Child instances.
    """
    serializer_class = ChildSerializer
    permission_classes = [permissions.IsAuthenticated, IsParentOfChild]
    authentication_classes = [FlexibleTokenAuthentication]
    
    def get_queryset(self):
        # Users can only see children linked to their parent profile
        if self.request.user.is_staff:
            return Child.objects.all()
        
        try:
            parent = Parent.objects.get(user=self.request.user)
            return Child.objects.filter(parent=parent)
        except Parent.DoesNotExist:
            return Child.objects.none()
    
    def perform_create(self, serializer):
        # Automatically set parent based on the authenticated user
        parent, created = Parent.objects.get_or_create(user=self.request.user)
        serializer.save(parent=parent)
