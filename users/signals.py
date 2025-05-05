from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, Parent

@receiver(post_save, sender=User)
def create_parent_profile(sender, instance, created, **kwargs):
    """
    Create a Parent profile when a user with role='parent' is created
    """
    if created and instance.role == 'parent':
        Parent.objects.create(user=instance) 