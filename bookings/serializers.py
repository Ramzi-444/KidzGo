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
        fields = ['service_id', 'child_id', 'notes']
    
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
    
    class Meta:
        model = Booking
        fields = [
            'id', 'parent', 'child', 'child_name', 'service', 'service_title',
            'service_provider', 'status', 'status_display', 'is_paid',
            'notes', 'created', 'updated'
        ]
        read_only_fields = [
            'id', 'parent', 'child', 'child_name', 'service', 'service_title',
            'service_provider', 'status', 'status_display', 'is_paid',
            'created', 'updated'
        ] 