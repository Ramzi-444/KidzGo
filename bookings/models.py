from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
import datetime

def get_default_date():
    return timezone.now().date()

def get_default_time():
    return datetime.time(12, 0)  # Default to noon

class Booking(models.Model):
    """Booking model for services by parents for their children"""
    # Status choices
    PENDING = "pending"
    AWAITING_PAYMENT = "awaiting_payment"
    CONFIRMED = "confirmed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELED = "canceled"
    STATUS_CHOICES = [
        (PENDING, _("Pending")),
        (AWAITING_PAYMENT, _("Awaiting Payment")),
        (CONFIRMED, _("Confirmed")),
        (ACCEPTED, _("Accepted by Provider")),
        (REJECTED, _("Rejected by Provider")),
        (CANCELED, _("Canceled")),
    ]

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={"role": "parent"},
        related_name="bookings",
    )
    child = models.ForeignKey("children.Child", on_delete=models.CASCADE)
    service = models.ForeignKey("services.Service", on_delete=models.CASCADE)
    # Added provider field to easily access provider from booking
    provider = models.ForeignKey(
        "providers.ServiceProvider", 
        on_delete=models.CASCADE,
        related_name="provider_bookings",
        null=True,
        editable=False  # This will be set automatically from service.provider
    )
    appointment_date = models.DateField(default=get_default_date)
    appointment_time = models.TimeField(default=get_default_time)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=AWAITING_PAYMENT,
    )
    is_paid = models.BooleanField(default=False)
    rejection_reason = models.TextField(blank=True, null=True, help_text=_("Reason for rejection (if rejected)"))
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    
    # Additional metadata
    notes = models.TextField(blank=True, null=True, help_text=_("Any additional notes about the booking"))
    
    class Meta:
        ordering = ["-created"]
        verbose_name = _("Booking")
        verbose_name_plural = _("Bookings")
    
    def __str__(self):
        return f"Booking {self.id}: {self.child.name} - {self.service.title} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        # Set provider from service automatically
        if self.service and not self.provider:
            self.provider = self.service.provider
        super().save(*args, **kwargs)
    
    def mark_as_paid(self):
        """Mark booking as paid and confirmed"""
        self.is_paid = True
        self.status = self.CONFIRMED
        self.save()
        
    def accept_booking(self):
        """Accept booking by provider"""
        self.status = self.ACCEPTED
        self.save()
        
    def reject_booking(self, reason=None):
        """Reject booking by provider"""
        self.status = self.REJECTED
        if reason:
            self.rejection_reason = reason
        self.save()
