"""
Test script to verify admin API endpoints are working.

Usage:
    python manage.py test_admin_api --username admin1
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory
from rest_framework_simplejwt.tokens import RefreshToken
from speaking.views.admin_views import TopicViewSet, BankItemViewSet
from speaking.models import Topic, BankItem
import json

User = get_user_model()


class Command(BaseCommand):
    help = 'Test admin API endpoints'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='admin1',
            help='Username to test with (default: admin1)'
        )

    def handle(self, *args, **options):
        username = options['username']
        
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User {username} not found'))
            return
        
        self.stdout.write(f'\nTesting with user: {username} (role: {user.role})')
        
        if user.role != 'ADMIN':
            self.stdout.write(
                self.style.WARNING(
                    f'⚠️  User {username} is not an ADMIN. Admin endpoints require ADMIN role.'
                )
            )
        
        # Create JWT token
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        
        self.stdout.write(f'\nJWT Token created: {access_token[:50]}...')
        
        # Test Topics endpoint
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Testing Topics API')
        self.stdout.write('='*80)
        
        factory = APIRequestFactory()
        request = factory.get('/api/admin/topics/')
        request.META['HTTP_AUTHORIZATION'] = f'Bearer {access_token}'
        
        viewset = TopicViewSet()
        viewset.request = request
        viewset.format_kwarg = None
        
        try:
            response = viewset.list(request)
            self.stdout.write(f'Status: {response.status_code}')
            if response.status_code == 200:
                data = response.data
                self.stdout.write(f'✓ Topics endpoint works! Found {len(data)} topics')
                if len(data) > 0:
                    self.stdout.write(f'  Sample topics: {[t["name"] for t in data[:3]]}')
            else:
                self.stdout.write(self.style.ERROR(f'✗ Topics endpoint failed: {response.status_code}'))
                self.stdout.write(f'  Response: {response.data}')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Error testing topics: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
        
        # Test BankItems endpoint
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Testing BankItems API')
        self.stdout.write('='*80)
        
        request = factory.get('/api/admin/banks/')
        request.META['HTTP_AUTHORIZATION'] = f'Bearer {access_token}'
        
        viewset = BankItemViewSet()
        viewset.request = request
        viewset.format_kwarg = None
        
        try:
            response = viewset.list(request)
            self.stdout.write(f'Status: {response.status_code}')
            if response.status_code == 200:
                data = response.data
                self.stdout.write(f'✓ BankItems endpoint works! Found {len(data)} bank items')
                if len(data) > 0:
                    self.stdout.write(f'  Sample items: {[item["text"][:50] for item in data[:3]]}')
            else:
                self.stdout.write(self.style.ERROR(f'✗ BankItems endpoint failed: {response.status_code}'))
                self.stdout.write(f'  Response: {response.data}')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Error testing bank items: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
        
        # Summary
        self.stdout.write('\n' + '='*80)
        self.stdout.write('Summary')
        self.stdout.write('='*80)
        self.stdout.write(f'Total topics in DB: {Topic.objects.count()}')
        self.stdout.write(f'Total bank items in DB: {BankItem.objects.count()}')
        self.stdout.write(f'User role: {user.role}')
        self.stdout.write('\nIf endpoints returned 403, the user needs ADMIN role.')
        self.stdout.write('If endpoints returned 401, check JWT authentication.')

