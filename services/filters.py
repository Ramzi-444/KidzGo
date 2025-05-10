import django_filters
from django.db.models import Q
from django_filters import rest_framework as filters
from .models import Service
from providers.models import ServiceCategory

class ServiceFilter(filters.FilterSet):
    """
    Advanced filter for services with all the requested functionality:
    - age range matching
    - category name (case-insensitive partial match)
    - city from provider
    - provider name
    - price range
    - week day
    - time range
    - keyword search
    """
    # Age filtering
    age = filters.NumberFilter(method='filter_age')
    
    # Category filtering
    category_name = filters.CharFilter(field_name='category__name', lookup_expr='icontains')
    
    # Provider and location filtering
    city = filters.CharFilter(field_name='provider__city', lookup_expr='icontains')
    provider_name = filters.CharFilter(method='filter_provider_name')
    
    # Price range filtering
    price_min = filters.NumberFilter(field_name='price', lookup_expr='gte')
    price_max = filters.NumberFilter(field_name='price', lookup_expr='lte')
    
    # Time and day filtering
    week_day = filters.CharFilter(method='filter_week_day')
    start_time_after = filters.TimeFilter(field_name='start_time', lookup_expr='gte')
    end_time_before = filters.TimeFilter(field_name='end_time', lookup_expr='lte')
    
    # Keyword search
    keyword = filters.CharFilter(method='filter_keyword')
    
    def filter_age(self, queryset, name, value):
        """
        Filter services where the given age is within target_age_min and target_age_max
        - If target_age_min is null, then consider any service with target_age_max >= value
        - If target_age_max is null, then consider any service with target_age_min <= value
        - If both are null, include all services
        """
        if value is None:
            return queryset
        
        # Handle different combinations of null min/max age values
        return queryset.filter(
            Q(target_age_min__isnull=True, target_age_max__isnull=True) |  # Both null - include all
            Q(target_age_min__isnull=True, target_age_max__gte=value) |    # Only min is null
            Q(target_age_max__isnull=True, target_age_min__lte=value) |    # Only max is null
            Q(target_age_min__lte=value, target_age_max__gte=value)        # Both not null
        )
    
    def filter_provider_name(self, queryset, name, value):
        """Filter services by provider name (first_name or last_name or business_name)"""
        return queryset.filter(
            Q(provider__user__first_name__icontains=value) |
            Q(provider__user__last_name__icontains=value) |
            Q(provider__business_name__icontains=value)
        )
    
    def filter_week_day(self, queryset, name, value):
        """Filter services by weekday (checking if the day is in week_days)"""
        return queryset.filter(week_days__icontains=value)
    
    def filter_keyword(self, queryset, name, value):
        """Search in title and description"""
        return queryset.filter(
            Q(title__icontains=value) |
            Q(description__icontains=value)
        )
    
    class Meta:
        model = Service
        fields = [
            'age', 'category_name', 'city', 'provider_name',
            'price_min', 'price_max', 'week_day', 
            'start_time_after', 'end_time_before',
            'keyword'
        ] 