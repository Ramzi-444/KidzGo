from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

class FlexibleTokenAuthentication(TokenAuthentication):
    """
    A flexible token authentication backend that supports different token formats:
    - 'Token xxx'
    - 'Bearer xxx'
    - Just the token without any prefix
    
    This helps with clients like Postman that might not strictly follow the format.
    """
    keyword = 'Token'
    
    def authenticate(self, request):
        auth = request.META.get('HTTP_AUTHORIZATION', '')
        
        if not auth:
            return None
            
        # Handle different token formats
        if auth.startswith('Token '):
            token = auth[6:]
        elif auth.startswith('Bearer '):
            token = auth[7:]
        elif ' ' not in auth:
            # Just the token without any prefix
            token = auth
        else:
            # Unknown format
            return None
        
        # Set the token back with our expected format
        request.META['HTTP_AUTHORIZATION'] = f'{self.keyword} {token}'
        
        # Call the parent authenticate method with our normalized token
        return super().authenticate(request) 