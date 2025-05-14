from rest_framework import serializers
from .models import Review
from services.models import Service

class ReviewSerializer(serializers.ModelSerializer):
    service_id = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.filter(is_active=True),
        write_only=True,
        source='service'
    )
    service_title = serializers.CharField(source='service.title', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'service', 'service_id', 'service_title', 'user', 'user_email', 
                 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'service', 'created_at', 'updated_at']
    
    def validate(self, data):
        """
        Check that the user hasn't already reviewed this service
        Only applies validation for new reviews, not updates
        """
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            # Skip validation if this is an update operation (PUT/PATCH)
            if self.instance is not None:
                return data
                
            service = data.get('service')
            user = request.user
            
            # Check if review already exists
            if Review.objects.filter(service=service, user=user).exists():
                raise serializers.ValidationError("You have already reviewed this service")
        
        return data
    
    def create(self, validated_data):
        """Create review with the authenticated user"""
        request = self.context.get('request')
        validated_data['user'] = request.user
        return super().create(validated_data)
        
class ServiceReviewsSerializer(serializers.Serializer):
    """Serializer for service review statistics"""
    service_id = serializers.IntegerField(read_only=True)
    service_title = serializers.CharField(read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True) 