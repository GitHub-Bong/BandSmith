from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from ..serializers import UserSerializer, CustomTokenObtainPairSerializer


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """POST /auth/login - Authenticate user and return JWT token."""
    serializer = CustomTokenObtainPairSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.user
        refresh = RefreshToken.for_user(user)
        refresh['role'] = user.role
        
        return Response({
            'token': str(refresh.access_token),
            'role': user.role,
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
    
    return Response(
        {'error': 'Invalid credentials'},
        status=status.HTTP_401_UNAUTHORIZED
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """GET /auth/me - Get current authenticated user info."""
    return Response({
        'user': UserSerializer(request.user).data
    })

