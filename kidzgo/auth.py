from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.authtoken.models import Token

class SimpleTokenAuthentication(authentication.BaseAuthentication):
    """
    Simple token authentication that directly looks up tokens in the database.
    """
    def authenticate(self, request):
        # Get the auth header
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        
        # Extract token if it exists
        if not auth_header.startswith('Token '):
            return None
            
        try:
            token_key = auth_header.split(' ', 1)[1].strip()
            
            # Look up the token in the database
            token = Token.objects.select_related('user').get(key=token_key)
            
            if not token.user.is_active:
                raise AuthenticationFailed('User inactive or deleted')
                
            return (token.user, token)
            
        except Token.DoesNotExist:
            raise AuthenticationFailed('Invalid token')
            
        except Exception:
            return None 