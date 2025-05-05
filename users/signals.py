from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, Parent
from providers.models import ServiceProvider

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Create appropriate profile when a user is created based on role
    """
    if created:
        # Create Parent profile for parent users
        if instance.role == 'parent':
            Parent.objects.create(user=instance)
        
        # Create ServiceProvider profile for provider users
        elif instance.role == 'provider':
            ServiceProvider.objects.create(user=instance)