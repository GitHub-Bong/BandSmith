from django.test import TestCase
from django.urls import reverse
from unittest.mock import patch, MagicMock
from rest_framework.test import APIClient
from rest_framework import status
from ..models import User, Topic, BankItem, Run, PartAttempt, EvaluationResult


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


class RegistrationTests(TestCase):
    """Tests for registration endpoint."""
    
    def setUp(self):
        self.client = APIClient()
        # Create an existing user for duplicate username test
        User.objects.create_user(
            username='existing_user',
            password='password123',
            role='LEARNER'
        )
    
    def test_register_creates_learner_user(self):
        """Test that POST /auth/register creates a LEARNER user and returns token."""
        url = reverse('register')
        data = {
            'username': 'newuser',
            'password': 'testpass123',
            'confirmPassword': 'testpass123'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['role'], 'LEARNER')
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['username'], 'newuser')
        self.assertEqual(response.data['user']['role'], 'LEARNER')
        
        # Verify user was created in database
        user = User.objects.get(username='newuser')
        self.assertEqual(user.role, 'LEARNER')
        self.assertTrue(user.check_password('testpass123'))
    
    def test_register_duplicate_username_returns_400(self):
        """Test that registering with existing username returns 400."""
        url = reverse('register')
        data = {
            'username': 'existing_user',
            'password': 'password123',
            'confirmPassword': 'password123'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('already exists', response.data['error'].lower())
    
    def test_register_password_mismatch_returns_400(self):
        """Test that mismatched passwords return 400."""
        url = reverse('register')
        data = {
            'username': 'newuser2',
            'password': 'password123',
            'confirmPassword': 'different_password'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('do not match', response.data['error'].lower())
    
    def test_register_empty_username_returns_400(self):
        """Test that empty username returns 400."""
        url = reverse('register')
        data = {
            'username': '',
            'password': 'password123',
            'confirmPassword': 'password123'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_register_empty_password_returns_400(self):
        """Test that empty password returns 400."""
        url = reverse('register')
        data = {
            'username': 'newuser3',
            'password': '',
            'confirmPassword': ''
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_registered_user_can_use_token_for_me_endpoint(self):
        """Test that a user created via /auth/register can use token for /auth/me."""
        # Register a user
        register_url = reverse('register')
        register_data = {
            'username': 'registered_user',
            'password': 'testpass123',
            'confirmPassword': 'testpass123'
        }
        register_response = self.client.post(register_url, register_data, format='json')
        
        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        token = register_response.data['token']
        
        # Use token to access /auth/me
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        me_url = reverse('me')
        me_response = self.client.get(me_url)
        
        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertIn('user', me_response.data)
        self.assertEqual(me_response.data['user']['username'], 'registered_user')
        self.assertEqual(me_response.data['user']['role'], 'LEARNER')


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
        """Test that ADMIN user can access /api/admin/banks."""
        self.client.force_authenticate(user=self.admin_user)
        url = '/api/admin/banks/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_learner_cannot_access_admin_banks(self):
        """Test that LEARNER user gets 403 on /api/admin/banks."""
        self.client.force_authenticate(user=self.learner_user)
        url = '/api/admin/banks/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_cannot_access_admin_banks(self):
        """Test that unauthenticated user gets 401 on /api/admin/banks."""
        url = '/api/admin/banks/'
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
    
    @patch('speaking.views.runs.ensure_bucket_exists')
    @patch('speaking.views.runs.generate_presigned_put')
    def test_get_upload_url_returns_presigned_url(self, mock_presigned, mock_bucket):
        """Test that POST /runs/{id}/parts/{n}/upload-url returns presigned URL."""
        mock_bucket.return_value = True
        mock_presigned.return_value = {
            'url': 'https://s3.example.com/upload',
            'headers': {'Content-Type': 'audio/wav'},
            'key': 'u/user-id/r/run-id/p/1.wav'
        }
        
        self.client.force_authenticate(user=self.learner_user)
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        
        url = reverse('get-upload-url', kwargs={'run_id': run.id, 'part_number': 1})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('url', response.data)
        self.assertIn('headers', response.data)
        self.assertIn('key', response.data)
        self.assertEqual(response.data['headers']['Content-Type'], 'audio/wav')
        mock_presigned.assert_called_once()
    
    def test_get_upload_url_validates_part_number(self):
        """Test that upload-url validates part_number is 1-3."""
        self.client.force_authenticate(user=self.learner_user)
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        
        # Test invalid part number
        url = reverse('get-upload-url', kwargs={'run_id': run.id, 'part_number': 4})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_get_upload_url_enforces_ownership(self):
        """Test that upload-url enforces run ownership."""
        self.client.force_authenticate(user=self.learner_user)
        other_user = User.objects.create_user(username='other', password='other', role='LEARNER')
        run = Run.objects.create(user=other_user, status='PENDING')
        
        url = reverse('get-upload-url', kwargs={'run_id': run.id, 'part_number': 1})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    @patch('speaking.views.runs.score_audio')
    def test_submit_part_creates_part_attempt(self, mock_score_task):
        """Test that POST /runs/{id}/parts/{n}/submit creates PartAttempt and enqueues task."""
        mock_score_task.delay = MagicMock()
        
        self.client.force_authenticate(user=self.learner_user)
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        
        url = reverse('submit-part', kwargs={'run_id': run.id, 'part_number': 1})
        data = {'key': f'u/{self.learner_user.id}/r/{run.id}/p/1.wav'}
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'queued')
        self.assertIn('attemptId', response.data)
        
        # Verify PartAttempt was created
        part_attempt = PartAttempt.objects.get(run=run, part_number=1)
        self.assertEqual(part_attempt.status, 'QUEUED')
        self.assertEqual(part_attempt.object_key, data['key'])
        
        # Verify task was enqueued
        mock_score_task.delay.assert_called_once_with(str(part_attempt.id))
    
    def test_submit_part_validates_key(self):
        """Test that submit-part validates key is provided."""
        self.client.force_authenticate(user=self.learner_user)
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        
        url = reverse('submit-part', kwargs={'run_id': run.id, 'part_number': 1})
        response = self.client.post(url, {}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('key', str(response.data))
    
    def test_submit_part_enforces_ownership(self):
        """Test that submit-part enforces run ownership."""
        self.client.force_authenticate(user=self.learner_user)
        other_user = User.objects.create_user(username='other', password='other', role='LEARNER')
        run = Run.objects.create(user=other_user, status='PENDING')
        
        url = reverse('submit-part', kwargs={'run_id': run.id, 'part_number': 1})
        data = {'key': f'u/{other_user.id}/r/{run.id}/p/1.wav'}
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_score_audio_task_creates_evaluation_result(self, mock_assess, mock_presigned):
        """Test that score_audio task creates EvaluationResult using Azure assessment."""
        from speaking.tasks import score_audio
        
        # Create a topic and bank item for part 1
        topic = Topic.objects.create(name='Test Topic')
        bank_item = BankItem.objects.create(
            topic=topic,
            type='PART1',
            status='APPROVED',
            text='Describe a book you have read recently.'
        )
        
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Mock Azure assessment
        azure_summary = {
            "transcript": "Hello, my name is John. I would like to talk about my favorite hobby.",
            "overall_scores": {
                "pronunciation": 75,
                "accuracy": 80,
                "fluency": 70,
                "prosody": 72,
                "vocabulary": 78,
                "grammar": 75,
                "topic": 80
            },
            "ielts_bands": {
                "fluency_coherence": 7.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.5
            },
            "problem_words": [],
            "meta": {
                "question": "Describe a book you have read recently.",
                "duration_seconds": 60.0
            }
        }
        mock_assess.return_value = azure_summary
        
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        part_attempt = PartAttempt.objects.create(
            run=run,
            part_number=1,
            object_key='test-key.wav',
            status='QUEUED'
        )
        
        # Execute task synchronously
        score_audio(str(part_attempt.id))
        
        # Refresh from DB
        part_attempt.refresh_from_db()
        self.assertEqual(part_attempt.status, 'DONE')
        
        # Verify transcript_json was populated (Azure format - segments is empty list)
        self.assertIsNotNone(part_attempt.transcript_json)
        self.assertIn("segments", part_attempt.transcript_json)
        self.assertIn("full_transcript_raw", part_attempt.transcript_json)
        self.assertIn("stats", part_attempt.transcript_json)
        # Azure summary doesn't provide segments, so it's an empty list
        self.assertEqual(len(part_attempt.transcript_json["segments"]), 0)
        
        # Verify EvaluationResult was created
        result = EvaluationResult.objects.get(part_attempt=part_attempt)
        # Verify legacy fields are populated from Azure IELTS bands
        self.assertEqual(result.fc, azure_summary["ielts_bands"]["fluency_coherence"])
        self.assertEqual(result.lr, azure_summary["ielts_bands"]["lexical_resource"])
        self.assertEqual(result.gra, azure_summary["ielts_bands"]["grammatical_range_accuracy"])
        self.assertEqual(result.prn, azure_summary["ielts_bands"]["pronunciation"])
        self.assertEqual(result.overall, azure_summary["ielts_bands"]["overall"])
        # Verify eval_json contains Azure summary
        self.assertIn("ielts_bands", result.eval_json)
        self.assertEqual(result.eval_json["ielts_bands"]["overall"], azure_summary["ielts_bands"]["overall"])
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_score_audio_task_populates_transcript_json(self, mock_assess, mock_presigned):
        """Test that score_audio task populates transcript_json correctly from Azure summary."""
        from speaking.tasks import score_audio
        
        # Create a topic and bank item
        topic = Topic.objects.create(name='Test Topic')
        bank_item = BankItem.objects.create(
            topic=topic,
            type='PART1',
            status='APPROVED',
            text='Describe a book you have read recently.'
        )
        
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Mock Azure assessment
        azure_summary = {
            "transcript": "Hello, my name is John. Um, I would like to talk about my favorite hobby.",
            "overall_scores": {
                "pronunciation": 75,
                "accuracy": 80,
                "fluency": 70,
                "prosody": 72,
                "vocabulary": 78,
                "grammar": 75,
                "topic": 80
            },
            "ielts_bands": {
                "fluency_coherence": 7.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.5
            },
            "problem_words": [],
            "meta": {
                "question": "Describe a book you have read recently.",
                "duration_seconds": 90.0
            }
        }
        mock_assess.return_value = azure_summary
        
        run = Run.objects.create(user=self.learner_user, status='PENDING')
        part_attempt = PartAttempt.objects.create(
            run=run,
            part_number=1,
            object_key='test-key.wav',
            status='QUEUED'
        )
        
        # Execute task synchronously
        score_audio(str(part_attempt.id))
        
        # Refresh from DB
        part_attempt.refresh_from_db()
        
        # Verify transcript_json structure (Azure format - segments is empty list)
        transcript_json = part_attempt.transcript_json
        self.assertIn("segments", transcript_json)
        self.assertIn("full_transcript_raw", transcript_json)
        self.assertIn("stats", transcript_json)
        
        # Azure summary doesn't provide segments, so it's an empty list
        self.assertEqual(len(transcript_json["segments"]), 0)
        self.assertEqual(transcript_json["full_transcript_raw"], azure_summary["transcript"])
        # Verify transcript contains expected text
        self.assertIn("Hello", transcript_json["full_transcript_raw"])
        
        # Verify stats
        stats = transcript_json["stats"]
        self.assertGreater(stats["duration_seconds"], 0)
        self.assertGreater(stats["word_count_total"], 0)
        self.assertGreater(stats["word_count_proper"], 0)
        self.assertGreater(stats["words_per_minute"], 0)
        # Azure summary doesn't provide filler analysis, so it defaults to 0
        self.assertEqual(stats["filler_count"], 0)
    
    def test_get_user_runs_returns_completed_runs(self):
        """Test that GET /users/me/runs returns user's runs with scores."""
        self.client.force_authenticate(user=self.learner_user)
        
        # Create a run with evaluation result
        run = Run.objects.create(user=self.learner_user, status='COMPLETED')
        part_attempt = PartAttempt.objects.create(
            run=run,
            part_number=1,
            object_key='test-key.wav',
            status='DONE'
        )
        EvaluationResult.objects.create(
            part_attempt=part_attempt,
            fc=7.0,
            lr=6.5,
            gra=6.0,
            prn=6.5,
            overall=6.5,
            tips=['Test tip']
        )
        
        url = reverse('get-user-runs')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], str(run.id))
        self.assertEqual(response.data[0]['overallScore'], 6.5)
        self.assertEqual(response.data[0]['partsCompleted'], 1)
        self.assertIn('createdAt', response.data[0])
        self.assertIn('status', response.data[0])
    
    def test_get_user_runs_excludes_incomplete_runs(self):
        """Test that GET /users/me/runs excludes runs without evaluation results."""
        self.client.force_authenticate(user=self.learner_user)
        
        # Create a run without evaluation result
        Run.objects.create(user=self.learner_user, status='PENDING')
        
        url = reverse('get-user-runs')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
    
    def test_get_user_runs_requires_authentication(self):
        """Test that GET /users/me/runs requires authentication."""
        url = reverse('get-user-runs')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_get_user_runs_only_returns_own_runs(self):
        """Test that GET /users/me/runs only returns authenticated user's runs."""
        self.client.force_authenticate(user=self.learner_user)
        
        # Create another user with a run
        other_user = User.objects.create_user(username='other', password='other', role='LEARNER')
        other_run = Run.objects.create(user=other_user, status='COMPLETED')
        other_attempt = PartAttempt.objects.create(
            run=other_run,
            part_number=1,
            object_key='test-key.wav',
            status='DONE'
        )
        EvaluationResult.objects.create(
            part_attempt=other_attempt,
            fc=7.0,
            lr=6.5,
            gra=6.0,
            prn=6.5,
            overall=6.5,
            tips=['Test tip']
        )
        
        url = reverse('get-user-runs')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
    
    def test_get_user_stats_returns_statistics(self):
        """Test that GET /users/me/stats returns user statistics."""
        self.client.force_authenticate(user=self.learner_user)
        
        # Create runs with evaluation results
        run1 = Run.objects.create(user=self.learner_user, status='COMPLETED')
        part1 = PartAttempt.objects.create(
            run=run1,
            part_number=1,
            object_key='test-key1.wav',
            status='DONE'
        )
        EvaluationResult.objects.create(
            part_attempt=part1,
            fc=7.0,
            lr=6.5,
            gra=6.0,
            prn=6.5,
            overall=6.5,
            tips=['Test tip']
        )
        
        run2 = Run.objects.create(user=self.learner_user, status='COMPLETED')
        part2 = PartAttempt.objects.create(
            run=run2,
            part_number=1,
            object_key='test-key2.wav',
            status='DONE'
        )
        EvaluationResult.objects.create(
            part_attempt=part2,
            fc=8.0,
            lr=7.5,
            gra=7.0,
            prn=7.5,
            overall=7.5,
            tips=['Test tip 2']
        )
        
        url = reverse('get-user-stats')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['totalTests'], 2)
        self.assertIn('averageScores', response.data)
        self.assertIn('bestScores', response.data)
        self.assertIn('recentAverages', response.data)
        self.assertIn('chartData', response.data)
        self.assertIn('streak', response.data)
        
        # Verify average scores
        self.assertEqual(response.data['averageScores']['overall'], 7.0)
        
        # Verify best scores
        self.assertEqual(response.data['bestScores']['overall'], 7.5)
        
        # Verify streak data structure
        self.assertIn('currentStreak', response.data['streak'])
        self.assertIn('longestStreak', response.data['streak'])
        self.assertIn('practicesLast30Days', response.data['streak'])
        self.assertIn('practiceCalendar', response.data['streak'])
    
    def test_get_user_stats_empty_for_new_user(self):
        """Test that GET /users/me/stats returns zeros for new user."""
        self.client.force_authenticate(user=self.learner_user)
        
        url = reverse('get-user-stats')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['totalTests'], 0)
        self.assertEqual(response.data['averageScores']['overall'], 0)
        self.assertEqual(response.data['streak']['currentStreak'], 0)
    
    def test_get_user_stats_requires_authentication(self):
        """Test that GET /users/me/stats requires authentication."""
        url = reverse('get-user-stats')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

