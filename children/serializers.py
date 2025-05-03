from rest_framework import serializers
from .models import Child
from users.serializers import ParentSerializer

class ChildSerializer(serializers.ModelSerializer):
    parent_details = ParentSerializer(source='parent', read_only=True)
    interest_list = serializers.ListField(read_only=True)
    
    class Meta:
        model = Child
        fields = ['id', 'name', 'age', 'gender', 'interests', 'interest_list', 'parent', 'parent_details', 'created_at']
        read_only_fields = ['id', 'created_at', 'interest_list'] 