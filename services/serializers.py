from rest_framework import serializers
from .models import Service
from providers.serializers import ServiceProviderSerializer, ServiceCategorySerializer

class ServiceSerializer(serializers.ModelSerializer):
    provider_detail = ServiceProviderSerializer(source='provider', read_only=True)
    category_detail = ServiceCategorySerializer(source='category', read_only=True)
    
    class Meta:
        model = Service
        fields = [
            'id', 'title', 'description', 'price', 'schedule', 
            'category', 'category_detail', 'provider', 'provider_detail',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at'] 