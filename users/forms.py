from django import forms
from allauth.account.forms import SignupForm
from .models import User

class CustomSignupForm(SignupForm):
    first_name = forms.CharField(max_length=30, label='First Name')
    last_name = forms.CharField(max_length=30, label='Last Name')
    role = forms.ChoiceField(
        choices=User.ROLE_CHOICES,
        label='Register as',
        widget=forms.RadioSelect,
        initial='parent'
    )

    def save(self, request):
        user = super(CustomSignupForm, self).save(request)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.username = self.cleaned_data['email'].split('@')[0]
        user.role = self.cleaned_data['role']
        user.save()
        return user