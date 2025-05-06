from django.db.models.signals import post_save
from django.dispatch import receiver
from users.models import User
from .models import ServiceProvider

@receiver(post_save, sender=User)
def create_provider_profile(sender, instance, created, **kwargs):
    """
    Create a ServiceProvider profile when a user with role='provider' is created or updated
    """
    # Check if this is a new user with provider role, or an existing user whose role was changed to provider
    if (created and instance.role == 'provider') or (not created and instance.role == 'provider' and not hasattr(instance, 'provider_profile')):
        # Use get_or_create instead of create to prevent duplicates
        ServiceProvider.objects.get_or_create(user=instance) 