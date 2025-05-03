from django.db import models
from providers.models import ServiceProvider, ServiceCategory

class Service(models.Model):
    """Services offered by service providers"""
    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    schedule = models.TextField(help_text="Service availability schedule")
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name='services')
    provider = models.ForeignKey(ServiceProvider, on_delete=models.CASCADE, related_name='services')
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} by {self.provider}"
