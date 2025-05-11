from rest_framework import serializers
from django.utils.translation import gettext as _
from django.contrib.auth import get_user_model
from dj_rest_auth.registration.serializers import RegisterSerializer
from dj_rest_auth.serializers import LoginSerializer, PasswordResetSerializer
from allauth.account import app_settings
from .models import User, Parent
from django.contrib.auth.forms import PasswordResetForm
from django.conf import settings
from rest_framework.authtoken.models import Token

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id', 'email']

class ParentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Parent
        fields = ['id', 'user', 'address', 'created_at']
        read_only_fields = ['id', 'created_at']

class CustomRegisterSerializer(RegisterSerializer):
    # Remove the username field from inherited serializer
    username = None
    
    # Add required fields
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES, default='parent')
    
    class Meta:
        ref_name = "CustomRegisterSerializer"
    
    def validate_email(self, email):
        email = super().validate_email(email)
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                {"email": ["A user with this email already exists."]},
                code='invalid'
            )
        return email
    
    def get_cleaned_data(self):
        return {
            'password1': self.validated_data.get('password1', ''),
            'email': self.validated_data.get('email', ''),
            'first_name': self.validated_data.get('first_name', ''),
            'last_name': self.validated_data.get('last_name', ''),
            'role': self.validated_data.get('role', 'parent'),
        }
    
    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        user.role = self.cleaned_data.get('role', 'parent')
        user.save()
        return user

class CustomLoginSerializer(LoginSerializer):
    username = None
    
    class Meta:
        ref_name = "CustomLoginSerializer"

# Fixed implementation of password reset
class CustomPasswordResetSerializer(PasswordResetSerializer):
    """
    Custom password reset serializer for KidzGo application
    """
    password_reset_form_class = PasswordResetForm
    
    def get_email_options(self):
        # Get domain from settings or use default for development
        domain = getattr(settings, 'FRONTEND_DOMAIN', '127.0.0.1:8000')
        
        return {
            'domain_override': domain,
            'subject_template_name': 'account/email/password_reset_subject.txt',
            'email_template_name': 'account/email/password_reset_email.html',
            'html_email_template_name': 'account/email/password_reset_email.html',
            'extra_email_context': {
                'reset_url_prefix': 'password-reset'
            }
        }

class TokenSerializer(serializers.ModelSerializer):
    """
    Serializer for Token model.
    """
    class Meta:
        model = Token
        fields = ('key',)