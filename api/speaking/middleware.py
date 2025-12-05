"""
Custom middleware to exempt CSRF for API endpoints using JWT authentication.
"""
from django.utils.deprecation import MiddlewareMixin
from django.views.decorators.csrf import csrf_exempt


class DisableCSRFForAPI(MiddlewareMixin):
    """
    Middleware to disable CSRF for API endpoints.
    API endpoints use JWT authentication, so CSRF is not needed.
    """
    
    API_PATHS = [
        '/api/admin/topics',
        '/api/admin/banks',
        '/admin/topics',  # Keep old paths for backward compatibility
        '/admin/banks',
        '/auth/',
        '/runs',
        '/users/me',
    ]
    
    def process_request(self, request):
        """
        Exempt CSRF for API endpoints.
        """
        # Check if this is an API endpoint
        for path in self.API_PATHS:
            if request.path.startswith(path):
                # Mark the request as CSRF exempt
                setattr(request, '_dont_enforce_csrf_checks', True)
                break
        
        return None

