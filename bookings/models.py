from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class Booking(models.Model):
    """Booking model for services by parents for their children"""
    # Status choices
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELED = "canceled"
    STATUS_CHOICES = [
        (PENDING, _("Pending")),
        (CONFIRMED, _("Confirmed")),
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
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=PENDING,
    )
    is_paid = models.BooleanField(default=False)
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
    
    def mark_as_paid(self):
        """Mark booking as paid and confirmed"""
        self.is_paid = True
        self.status = self.CONFIRMED
        self.save()
