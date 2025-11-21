from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from .models import User, Topic, BankItem, Run


class AuthTests(TestCase):
    """Tests for authentication endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username='admin1',
            password='admin1',
            role='ADMIN'
        )
        self.learner_user = User.objects.create_user(
            username='learner1',
            password='learner1',
            role='LEARNER'
        )
    
    def test_login_returns_token_and_role(self):
        """Test that login returns token, role, and user info."""
        url = reverse('login')
        data = {'username': 'admin1', 'password': 'admin1'}
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['role'], 'ADMIN')
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'admin1')
        self.assertEqual(response.data['user']['role'], 'ADMIN')
    
    def test_login_invalid_credentials(self):
        """Test that invalid credentials return 401."""
        url = reverse('login')
        data = {'username': 'admin1', 'password': 'wrong'}
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_me_endpoint_returns_user_info(self):
        """Test that /auth/me returns authenticated user info."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('me')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'admin1')
        self.assertEqual(response.data['user']['role'], 'ADMIN')
    
    def test_me_endpoint_requires_authentication(self):
        """Test that /auth/me requires authentication."""
        url = reverse('me')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RBACTests(TestCase):
    """Tests for Role-Based Access Control."""
    
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username='admin1',
            password='admin1',
            role='ADMIN'
        )
        self.learner_user = User.objects.create_user(
            username='learner1',
            password='learner1',
            role='LEARNER'
        )
        self.topic = Topic.objects.create(name='Test Topic')
        self.bank_item = BankItem.objects.create(
            topic=self.topic,
            type='PART1',
            status='DRAFT',
            text='Test question'
        )
    
    def test_admin_can_access_admin_banks(self):
        """Test that ADMIN user can access /admin/banks."""
        self.client.force_authenticate(user=self.admin_user)
        url = '/admin/banks/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_learner_cannot_access_admin_banks(self):
        """Test that LEARNER user gets 403 on /admin/banks."""
        self.client.force_authenticate(user=self.learner_user)
        url = '/admin/banks/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_cannot_access_admin_banks(self):
        """Test that unauthenticated user gets 401 on /admin/banks."""
        url = '/admin/banks/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RunsTests(TestCase):
    """Tests for runs endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        self.learner_user = User.objects.create_user(
            username='learner1',
            password='learner1',
            role='LEARNER'
        )
    
    def test_create_run(self):
        """Test that authenticated user can create a run."""
        self.client.force_authenticate(user=self.learner_user)
        url = reverse('create-run')
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('runId', response.data)
        
        # Verify run was created
        run = Run.objects.get(id=response.data['runId'])
        self.assertEqual(run.user, self.learner_user)
        self.assertEqual(run.status, 'PENDING')
    
    def test_get_result_returns_empty_parts(self):
        """Test that GET /runs/{id}/result returns empty parts if no results."""
        self.client.force_authenticate(user=self.learner_user)
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        
        url = reverse('get-result', kwargs={'run_id': run.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('parts', response.data)
        self.assertEqual(response.data['parts'], [])
        self.assertIn('updatedAt', response.data)
    
    def test_get_result_requires_authentication(self):
        """Test that GET /runs/{id}/result requires authentication."""
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        url = reverse('get-result', kwargs={'run_id': run.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

