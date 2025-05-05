from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

# Temporarily using default User model for migrations
# When we uncomment AUTH_USER_MODEL in settings.py, we'll restore the custom User model

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        # Set superusers as admin by default
        extra_fields.setdefault('role', 'parent')
        return self.create_user(email, password, **extra_fields)

class User(AbstractUser):
    """Custom User model with role-based permissions"""
    ROLE_CHOICES = [
        ('parent', 'Parent'),
        ('provider', 'Provider'),
    ]
    
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='parent')
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    def __str__(self):
        return self.email

class Parent(models.Model):
    """Parent model with basic information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'Parent: {self.user.email}'
