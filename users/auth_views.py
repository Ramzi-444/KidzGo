from dj_rest_auth.registration.views import RegisterView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework.response import Response
from .serializers import CustomRegisterSerializer
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.authentication import TokenAuthentication
from rest_framework.views import APIView
from dj_rest_auth.views import UserDetailsView as DjRestAuthUserDetailsView
from kidzgo.utils import error_response, success_response
from .serializers import UserSerializer
from .auth import FlexibleTokenAuthentication

class PublicRegisterView(RegisterView):
    """Extends RegisterView but accessible to anyone."""
    authentication_classes = []
    permission_classes = []

@method_decorator(csrf_exempt, name='dispatch')
class EnhancedUserDetailsView(DjRestAuthUserDetailsView):
    """
    Enhanced user details view with better token handling
    """
    authentication_classes = [FlexibleTokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    def get(self, request, *args, **kwargs):
        try:
            # Get auth header and validate
            auth_header = request.headers.get('Authorization', '')
            if not auth_header:
                return error_response(
                    "Authentication credentials were not provided", 
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
                
            # Explicitly access user from request
            user = request.user
            if not user or not user.is_authenticated:
                return error_response(
                    "Invalid authentication token", 
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
                
            # Use our custom serializer
            serializer = self.get_serializer(user)
            return success_response(
                data=serializer.data,
                message="User details retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            return error_response(
                f"Error retrieving user details: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 