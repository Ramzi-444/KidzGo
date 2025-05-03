from django.contrib import admin
from .models import ServiceCategory, ServiceProvider, ProviderDocument

class ProviderDocumentInline(admin.TabularInline):
    model = ProviderDocument
    extra = 0

@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name', 'description')

@admin.register(ServiceProvider)
class ServiceProviderAdmin(admin.ModelAdmin):
    list_display = ('user', 'business_name', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'categories')
    search_fields = ('user__email', 'business_name', 'business_address')
    filter_horizontal = ('categories',)
    inlines = [ProviderDocumentInline]

@admin.register(ProviderDocument)
class ProviderDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'document_type', 'provider', 'is_verified', 'uploaded_at')
    list_filter = ('document_type', 'is_verified')
    search_fields = ('title', 'provider__user__email')
