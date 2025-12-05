from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from ..serializers import CustomTokenObtainPairSerializer, UserSerializer
from ..models import User
from ..utils import generate_token_response


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """POST /auth/login - Authenticate user and return JWT token."""
    serializer = CustomTokenObtainPairSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.user
        # Update last_login to track BandSmith page logins (not Django admin logins)
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])
        return Response(
            generate_token_response(user),
            status=status.HTTP_200_OK
        )
    
    return Response(
        {'error': 'Invalid credentials'},
        status=status.HTTP_401_UNAUTHORIZED
    )


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """POST /auth/register - Register a new LEARNER user."""
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '')
    confirm_password = request.data.get('confirmPassword', '')
    
    # Validate required fields
    if not username:
        return Response(
            {'error': 'Username is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not password:
        return Response(
            {'error': 'Password is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate password match
    if password != confirm_password:
        return Response(
            {'error': 'Passwords do not match'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if username already exists
    if User.objects.filter(username=username).exists():
        return Response(
            {'error': 'Username already exists'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate password strength
    try:
        validate_password(password)
    except ValidationError as e:
        return Response(
            {'error': 'Password validation failed', 'details': list(e.messages)},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create user with LEARNER role
    try:
        user = User.objects.create_user(
            username=username,
            password=password,
            role='LEARNER'
        )
        
        return Response(
            generate_token_response(user),
            status=status.HTTP_201_CREATED
        )
    except Exception as e:
        return Response(
            {'error': f'Failed to create user: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """GET /auth/me - Get current authenticated user info."""
    return Response({
        'user': UserSerializer(request.user).data
    })

