from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.authtoken.models import Token
import base64

class SimpleTokenAuthentication(authentication.BaseAuthentication):
    """
    Simple token authentication that directly looks up tokens in the database.
    """
    def authenticate(self, request):
        # Get the auth header
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        print(f"[DEBUG-SIMPLE-AUTH] Auth header: {auth_header}")
        
        # Extract token if it exists
        if not auth_header.startswith('Token '):
            print("[DEBUG-SIMPLE-AUTH] No valid token header found")
            return None
            
        try:
            token_key = auth_header.split(' ', 1)[1].strip()
            print(f"[DEBUG-SIMPLE-AUTH] Token extracted: {token_key[:10]}...")
            
            # Look up the token in the database
            token = Token.objects.select_related('user').get(key=token_key)
            print(f"[DEBUG-SIMPLE-AUTH] Token found for user: {token.user.email}, ID: {token.user.id}")
            
            if not token.user.is_active:
                print("[DEBUG-SIMPLE-AUTH] User is not active")
                raise AuthenticationFailed('User inactive or deleted')
                
            print(f"[DEBUG-SIMPLE-AUTH] Authentication successful for {token.user.email}")
            return (token.user, token)
            
        except Token.DoesNotExist:
            print("[DEBUG-SIMPLE-AUTH] Token not found in database")
            raise AuthenticationFailed('Invalid token')
            
        except Exception as e:
            print(f"[DEBUG-SIMPLE-AUTH] Error: {str(e)}")
            return None 