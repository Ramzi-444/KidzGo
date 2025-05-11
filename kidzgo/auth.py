from rest_framework.authentication import TokenAuthentication

class SimpleTokenAuthentication(TokenAuthentication):
    """
    A simpler token authentication class that is fully compatible with dj-rest-auth.
    """
    keyword = 'Token' 