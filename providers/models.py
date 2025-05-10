from django.db import models
from django.conf import settings
from users.models import User

class ServiceCategory(models.Model):
    """Categories for service providers (e.g., sports, education)"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Service Categories"
    
    def __str__(self):
        return self.name

def provider_document_upload_path(instance, filename):
    """Generate file path for provider documents"""
    return f'providers/{instance.provider.user.id}/documents/{filename}'

class ServiceProvider(models.Model):
    """Service Provider model for professionals offering services"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='provider_profile')
    categories = models.ManyToManyField(ServiceCategory, related_name='providers')
    
    # Professional Information
    education = models.TextField(blank=True, null=True, help_text="Educational background")
    certificates = models.TextField(blank=True, null=True, help_text="Professional certificates and qualifications")
    experience = models.TextField(blank=True, null=True, help_text="Professional experience")
    
    # Business Information
    business_name = models.CharField(max_length=255, blank=True, null=True)
    business_address = models.TextField(blank=True, null=True)
    business_phone = models.CharField(max_length=20, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    
    # Additional Information
    bio = models.TextField(blank=True, null=True, help_text="Short bio or description of services")
    is_verified = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        if self.business_name:
            return f"{self.business_name} ({self.user.email})"
        return f"Provider: {self.user.email}"

class ProviderDocument(models.Model):
    """Documents uploaded by service providers"""
    DOCUMENT_TYPES = [
        ('ID', 'Identification'),
        ('CERT', 'Certificate'),
        ('LICENSE', 'License'),
        ('RESUME', 'Resume/CV'),
        ('OTHER', 'Other'),
    ]
    
    provider = models.ForeignKey(ServiceProvider, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to=provider_document_upload_path)
    is_verified = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.provider.user.email}"
