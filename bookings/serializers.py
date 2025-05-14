from rest_framework import serializers
from .models import Booking
from services.models import Service
from children.models import Child

class BookingCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating bookings"""
    service_id = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.filter(is_active=True),
        source='service'
    )
    child_id = serializers.PrimaryKeyRelatedField(
        queryset=Child.objects.all(),
        source='child'
    )
    
    class Meta:
        model = Booking
        fields = ['service_id', 'child_id', 'appointment_date', 'appointment_time', 'notes']
    
    def validate_child_id(self, value):
        """Ensure child belongs to the authenticated parent"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            # Check parent role
            if request.user.role != 'parent':
                raise serializers.ValidationError("Only parents can make bookings")
            
            # Check if child belongs to this parent
            try:
                parent = request.user.parent_profile
                if not parent.children.filter(id=value.id).exists():
                    raise serializers.ValidationError("This child doesn't belong to you")
            except Exception:
                raise serializers.ValidationError("Invalid parent profile")
        return value
    
    def create(self, validated_data):
        """Create booking with the authenticated user as parent"""
        request = self.context.get('request')
        validated_data['parent'] = request.user
        return super().create(validated_data)

class BookingDetailSerializer(serializers.ModelSerializer):
    """Serializer for retrieving booking details"""
    child_name = serializers.ReadOnlyField(source='child.name')
    service_title = serializers.ReadOnlyField(source='service.title')
    service_provider = serializers.ReadOnlyField(source='service.provider.business_name')
    status_display = serializers.ReadOnlyField(source='get_status_display')
    provider_id = serializers.ReadOnlyField(source='provider.id')
    provider_name = serializers.ReadOnlyField(source='provider.business_name')
    
    class Meta:
        model = Booking
        fields = [
            'id', 'parent', 'child', 'child_name', 'service', 'service_title',
            'service_provider', 'provider_id', 'provider_name', 'status', 'status_display', 'is_paid',
            'appointment_date', 'appointment_time', 'notes', 'rejection_reason', 'created', 'updated'
        ]
        read_only_fields = [
            'id', 'parent', 'child', 'child_name', 'service', 'service_title',
            'service_provider', 'provider_id', 'provider_name', 'status', 'status_display', 'is_paid',
            'rejection_reason', 'created', 'updated'
        ]

class RejectBookingSerializer(serializers.Serializer):
    """Serializer for rejecting a booking"""
    reason = serializers.CharField(max_length=500, required=False, 
                                   help_text="Reason for rejecting the booking") 