"""Utility functions for authentication."""
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import UserSerializer


def generate_token_response(user):
    """
    Generate JWT token response for a user.
    Returns dict with token, role, and user data.
    """
    refresh = RefreshToken.for_user(user)
    refresh['role'] = user.role
    
    return {
        'token': str(refresh.access_token),
        'role': user.role,
        'user': UserSerializer(user).data
    }

