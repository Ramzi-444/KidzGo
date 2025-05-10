from dj_rest_auth.registration.views import RegisterView
from rest_framework.permissions import AllowAny
from rest_framework import status
from rest_framework.response import Response
from .serializers import CustomRegisterSerializer
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

@method_decorator(csrf_exempt, name='dispatch')
class PublicRegisterView(RegisterView):
    """Registration view with public access (no authentication required) and CSRF exemption"""
    permission_classes = [AllowAny]
    serializer_class = CustomRegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        user = self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        data = self.get_response_data(user)
        if data:
            response = Response(
                data,
                status=status.HTTP_201_CREATED,
                headers=headers
            )
        else:
            response = Response(status=status.HTTP_204_NO_CONTENT, headers=headers)
        return response 