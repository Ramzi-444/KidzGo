from rest_framework import serializers
from .models import ServiceCategory, ServiceProvider, ProviderDocument
from users.serializers import UserSerializer

class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = ['id', 'name', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']

class ProviderDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProviderDocument
        fields = ['id', 'document_type', 'title', 'file', 'is_verified', 'uploaded_at']
        read_only_fields = ['id', 'is_verified', 'uploaded_at']

class ServiceProviderSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    categories = ServiceCategorySerializer(many=True, read_only=True)
    documents = ProviderDocumentSerializer(many=True, read_only=True)
    category_ids = serializers.PrimaryKeyRelatedField(
        many=True, 
        write_only=True,
        queryset=ServiceCategory.objects.all(),
        source='categories',
        required=False
    )
    
    class Meta:
        model = ServiceProvider
        fields = [
            'id', 'user', 'categories', 'category_ids', 'education', 'certificates', 
            'experience', 'business_name', 'business_address', 'business_phone',
            'city', 'bio', 'is_verified', 'documents', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'is_verified', 'created_at', 'updated_at'] 