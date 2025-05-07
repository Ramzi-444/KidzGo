from django.db import models
from providers.models import ServiceProvider, ServiceCategory

class Level(models.Model):
    """Level for services"""
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class GroupSize(models.Model):
    """Group size for services"""
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class Service(models.Model):
    """Services offered by service providers"""
    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    target_age_min = models.IntegerField(null=True, blank=True)
    target_age_max = models.IntegerField(null=True, blank=True)
    week_days = models.CharField(max_length=100, null=True, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    level = models.ForeignKey(Level, on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name='services')
    provider = models.ForeignKey(ServiceProvider, on_delete=models.CASCADE, related_name='services')
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} by {self.provider}"
