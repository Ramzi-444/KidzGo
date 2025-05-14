from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'parent', 'child', 'service', 'provider', 'appointment_date', 'appointment_time', 'status', 'is_paid', 'created')
    list_filter = ('status', 'is_paid', 'created', 'appointment_date')
    search_fields = ('parent__email', 'child__name', 'service__title', 'provider__business_name', 'rejection_reason')
    readonly_fields = ('created', 'updated')
    actions = ['mark_as_paid', 'mark_as_canceled', 'accept_bookings', 'reject_bookings']
    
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
    
    def accept_bookings(self, request, queryset):
        updated = 0
        for booking in queryset.exclude(status__in=[Booking.REJECTED, Booking.CANCELED]):
            booking.accept_booking()
            updated += 1
        
        self.message_user(
            request,
            f"{updated} booking(s) marked as accepted."
        )
    accept_bookings.short_description = "Accept selected bookings"
    
    def reject_bookings(self, request, queryset):
        updated = 0
        for booking in queryset.exclude(status__in=[Booking.ACCEPTED, Booking.CANCELED]):
            booking.reject_booking("Rejected by admin")
            updated += 1
        
        self.message_user(
            request,
            f"{updated} booking(s) marked as rejected."
        )
    reject_bookings.short_description = "Reject selected bookings"
