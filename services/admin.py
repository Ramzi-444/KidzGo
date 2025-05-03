from django.contrib import admin
from .models import Service

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('title', 'provider', 'category', 'price', 'is_active', 'created_at')
    list_filter = ('is_active', 'category', 'provider')
    search_fields = ('title', 'description', 'provider__user__email', 'provider__business_name')
