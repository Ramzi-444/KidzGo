from django.shortcuts import render, get_object_or_404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .models import Booking
from .serializers import BookingCreateSerializer, BookingDetailSerializer, RejectBookingSerializer

class IsParentUser(permissions.BasePermission):
    """
    Custom permission to only allow parents to access their bookings
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'parent'
    
    def has_object_permission(self, request, view, obj):
        # Only allow access if obj.parent is the requesting user
        return obj.parent == request.user

class IsProviderUser(permissions.BasePermission):
    """
    Custom permission to only allow providers to access bookings for their services
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'provider'
    
    def has_object_permission(self, request, view, obj):
        # Provider can access only bookings for their services
        if not hasattr(request.user, 'provider_profile'):
            return False
        return obj.provider == request.user.provider_profile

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
        elif self.action == 'simulate_payment':
            return [permissions.IsAuthenticated(), IsParentUser()]
        elif self.action == 'mark_as_paid':
            return [permissions.IsAuthenticated(), IsSuperUser()]
        elif self.action in ['accept_booking', 'reject_booking']:
            return [permissions.IsAuthenticated(), IsProviderUser()]
        elif self.action in ['list', 'retrieve']:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]
    
    def get_queryset(self):
        """
        Return bookings based on user role:
        - Parents see only their own bookings
        - Providers see only bookings for their services
        - Superusers see all bookings
        """
        user = self.request.user
        if user.is_superuser:
            return Booking.objects.all()
        elif user.role == 'parent':
            return Booking.objects.filter(parent=user)
        elif user.role == 'provider':
            # Provider can view bookings for their services
            try:
                provider = user.provider_profile
                return Booking.objects.filter(provider=provider)
            except AttributeError:
                pass
        return Booking.objects.none()
    
    def get_serializer_class(self):
        """
        Return appropriate serializer based on the action
        """
        if self.action == 'create':
            return BookingCreateSerializer
        elif self.action == 'reject_booking':
            return RejectBookingSerializer
        return BookingDetailSerializer
    
    @action(detail=True, methods=['patch'], url_path='simulate-payment')
    def simulate_payment(self, request, pk=None):
        """
        Simulate payment for a booking (parent only)
        """
        booking = self.get_object()
        
        # Check if this booking belongs to the current user
        if booking.parent != request.user:
            return Response(
                {"detail": "You do not have permission to simulate payment for this booking."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check if already paid
        if booking.is_paid:
            return Response(
                {"detail": "This booking is already paid."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Simulate payment by marking as paid
        booking.mark_as_paid()
        serializer = BookingDetailSerializer(booking, context={'request': request})
        return Response(serializer.data)
    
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
        serializer = BookingDetailSerializer(booking, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='accept')
    def accept_booking(self, request, pk=None):
        """
        Accept a booking (provider only)
        """
        booking = self.get_object()
        
        # Check if booking can be accepted (not already rejected, canceled, etc.)
        if booking.status in [Booking.REJECTED, Booking.CANCELED]:
            return Response(
                {"detail": f"Cannot accept booking with status '{booking.get_status_display()}'."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        booking.accept_booking()
        serializer = BookingDetailSerializer(booking, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='reject')
    def reject_booking(self, request, pk=None):
        """
        Reject a booking (provider only)
        """
        booking = self.get_object()
        
        # Check if booking can be rejected (not already accepted, confirmed, etc.)
        if booking.status in [Booking.ACCEPTED, Booking.CANCELED]:
            return Response(
                {"detail": f"Cannot reject booking with status '{booking.get_status_display()}'."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate the rejection reason
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        reason = serializer.validated_data.get('reason')
        booking.reject_booking(reason)
        
        # Return the booking details
        response_serializer = BookingDetailSerializer(booking, context={'request': request})
        return Response(response_serializer.data)
