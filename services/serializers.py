from rest_framework import serializers
from django.db.models import Avg
from .models import Service
from providers.serializers import ServiceProviderSerializer, ServiceCategorySerializer

class ServiceSerializer(serializers.ModelSerializer):
    provider_detail = ServiceProviderSerializer(source='provider', read_only=True)
    category_detail = ServiceCategorySerializer(source='category', read_only=True)
    provider_name = serializers.CharField(source='provider.user.get_full_name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    city = serializers.CharField(source='provider.city', read_only=True)
    avg_rating = serializers.SerializerMethodField()
    
    def get_avg_rating(self, obj):
        avg = obj.reviews.aggregate(avg=Avg('rating'))['avg']
        return avg or 0.0
    
    class Meta:
        model = Service
        fields = [
            'id', 'title', 'description', 'price', 
            'target_age_min', 'target_age_max', 'week_days',
            'start_time', 'end_time',
            'category', 'category_name', 'category_detail', 
            'provider', 'provider_name', 'provider_detail',
            'city', 'avg_rating',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'avg_rating'] 