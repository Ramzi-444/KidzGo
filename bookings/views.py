from django.shortcuts import render, get_object_or_404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .models import Booking
from .serializers import BookingCreateSerializer, BookingDetailSerializer

class IsParentUser(permissions.BasePermission):
    """
    Custom permission to only allow parents to access their bookings
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'parent'
    
    def has_object_permission(self, request, view, obj):
        # Only allow access if obj.parent is the requesting user
        return obj.parent == request.user

class IsSuperUser(permissions.BasePermission):
    """
    Custom permission to only allow superusers to mark bookings as paid
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_superuser

@method_decorator(csrf_exempt, name='dispatch')
class BookingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Booking CRUD operations
    """
    serializer_class = BookingDetailSerializer
    authentication_classes = [TokenAuthentication]
    
    def get_permissions(self):
        """
        Return appropriate permissions based on the action
        """
        if self.action == 'create':
            return [permissions.IsAuthenticated(), IsParentUser()]
        elif self.action == 'mark_as_paid':
            return [permissions.IsAuthenticated(), IsSuperUser()]
        elif self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]
    
    def get_queryset(self):
        """
        Return bookings based on user role:
        - Parents see only their own bookings
        - Superusers see all bookings
        """
        user = self.request.user
        if user.is_superuser:
            return Booking.objects.all()
        elif user.role == 'parent':
            return Booking.objects.filter(parent=user)
        return Booking.objects.none()
    
    def get_serializer_class(self):
        """
        Return appropriate serializer based on the action
        """
        if self.action == 'create':
            return BookingCreateSerializer
        return BookingDetailSerializer
    
    @action(detail=True, methods=['post'], url_path='mark-paid')
    def mark_as_paid(self, request, pk=None):
        """
        Mark booking as paid (superuser only)
        """
        booking = self.get_object()
        if booking.is_paid:
            return Response(
                {"detail": "This booking is already marked as paid."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        booking.mark_as_paid()
        serializer = self.get_serializer(booking)
        return Response(serializer.data)
