from rest_framework.response import Response
from rest_framework import status
from functools import wraps
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

def format_validation_errors(serializer_errors):
    """
    Format serializer validation errors to provide cleaner, more user-friendly messages.
    Converts DRF's error format to a simpler structure with single error messages per field.
    
    Args:
        serializer_errors: The errors from serializer.errors
        
    Returns:
        dict: Formatted error messages
    """
    errors = {}
    for field, field_errors in serializer_errors.items():
        if isinstance(field_errors, list) and field_errors:
            errors[field] = field_errors[0]
        else:
            errors[field] = field_errors
    return errors

def error_response(message, errors=None, status_code=status.HTTP_400_BAD_REQUEST, debug=None):
    """
    Standard error response format for all API responses.
    
    Args:
        message (str): Main error message
        errors (dict, optional): Detailed validation errors
        status_code (int, optional): HTTP status code
        debug (dict, optional): Debug data for development purposes
    
    Returns:
        Response: DRF Response object with standardized error format
    """
    response_data = {
        'success': False,
        'message': message
    }
    
    if errors:
        response_data['errors'] = errors
    
    # Include debug data if provided, useful for development and testing
    if debug:
        response_data['debug'] = debug
    
    return Response(
        response_data,
        status=status_code
    )

def success_response(data=None, message=None, status_code=status.HTTP_200_OK):
    """
    Create a consistent success response format
    
    Args:
        data: The data to return
        message (str, optional): Success message
        status_code: HTTP status code
        
    Returns:
        Response: DRF Response object
    """
    response_data = {}
    if data is not None:
        response_data["data"] = data
    if message:
        response_data["message"] = message
    
    # If response_data is empty, just return the data directly
    if not response_data and data is not None:
        return Response(data, status=status_code)
    
    return Response(response_data, status=status_code)

def ensure_csrf_exempt(view_func):
    """
    Decorator to ensure a view function is exempt from CSRF verification.
    This is useful for API endpoints that use token authentication.
    """
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        return view_func(*args, **kwargs)
    return csrf_exempt(wrapped_view)

def csrf_exempt_api_view(cls):
    """
    Class decorator to make all methods of a class-based view exempt from CSRF.
    Useful for API views that use token authentication.
    """
    view_dispatch = cls.dispatch
    
    @method_decorator(csrf_exempt)
    def csrf_exempt_dispatch(self, request, *args, **kwargs):
        return view_dispatch(self, request, *args, **kwargs)
    
    cls.dispatch = csrf_exempt_dispatch
    return cls 