from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.models import SocialApp
from django.contrib.auth.models import User

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        
        # Get data from Google
        social_data = sociallogin.account.extra_data
        
        # Set username if not set
        if not user.username:
            user.username = social_data.get('email').split('@')[0]
        
        # Set first and last name
        if not user.first_name:
            user.first_name = social_data.get('given_name', '')
        if not user.last_name:
            user.last_name = social_data.get('family_name', '')
            
        # Set role from request if provided, otherwise default to parent
        if request and hasattr(request, 'GET') and 'role' in request.GET:
            user.role = request.GET.get('role')
            
        return user

    def get_app(self, request, provider, client_id=None, **kwargs):
        # If allauth tells us a client_id, use it
        if client_id:
            return SocialApp.objects.get(
                provider=provider,
                client_id=client_id
            )
        # Otherwise (client_id is None), fall back to the one app
        # you have registered for this provider:
        app = SocialApp.objects.filter(provider=provider).first()
        if not app:
            raise SocialApp.DoesNotExist(
                f"No SocialApp configured for provider={provider!r}"
            )
        return app

class CustomAccountAdapter(DefaultAccountAdapter):
    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit=False)
        
        # Username is no longer needed but set to None or a unique value
        user.username = f"user_{user.email}"
            
        # Set role from form data if available
        if 'role' in form.cleaned_data:
            user.role = form.cleaned_data['role']
            
        if commit:
            user.save()
        return user

    def populate_username(self, request, user):
        # Set a unique username based on email to satisfy Django's model requirements
        # but we won't use it for authentication
        return f"user_{user.email}"
