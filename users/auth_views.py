from dj_rest_auth.registration.views import RegisterView
from rest_framework.permissions import AllowAny
from .serializers import CustomRegisterSerializer
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

@method_decorator(csrf_exempt, name='dispatch')
class PublicRegisterView(RegisterView):
    """Registration view with public access (no authentication required) and CSRF exemption"""
    permission_classes = [AllowAny]
    serializer_class = CustomRegisterSerializer 