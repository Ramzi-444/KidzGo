from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'parent', 'child', 'service', 'status', 'is_paid', 'created')
    list_filter = ('status', 'is_paid', 'created')
    search_fields = ('parent__email', 'child__name', 'service__title')
    readonly_fields = ('created', 'updated')
    actions = ['mark_as_paid', 'mark_as_canceled']
    
    def mark_as_paid(self, request, queryset):
        updated = 0
        for booking in queryset.filter(is_paid=False):
            booking.mark_as_paid()
            updated += 1
        
        self.message_user(
            request,
            f"{updated} booking(s) marked as paid and confirmed."
        )
    mark_as_paid.short_description = "Mark selected bookings as paid and confirmed"
    
    def mark_as_canceled(self, request, queryset):
        updated = queryset.update(status=Booking.CANCELED)
        self.message_user(
            request,
            f"{updated} booking(s) marked as canceled."
        )
    mark_as_canceled.short_description = "Mark selected bookings as canceled"
