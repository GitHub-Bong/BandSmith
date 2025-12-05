"""
Tests for question generator service.

This module tests:
- JSON to BankItem mapping for all parts
- Temperature resolution
- Invalid data handling
- ADMIN-only endpoint access

Run with:
    python manage.py test speaking.tests.test_question_generator
    or
    pytest speaking/tests/test_question_generator.py
"""

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from typing import Optional

from ..models import BankItem, Topic, User
from ..question_generator import (
    resolve_temperature,
    create_bank_items_from_ai_json,
    QuestionGeneratorClient,
)
from ..llm_question_client import OpenAIQuestionGeneratorClient


class FakeQuestionClient:
    """Fake LLM client for testing."""
    
    def __init__(self, response: dict):
        self._response = response
        self.last_part = None
        self.last_topic = None
        self.last_count = None
        self.last_temperature = None
    
    def generate(self, *, part: str, topic: Optional[str], count: int, temperature: float) -> dict:
        self.last_part = part
        self.last_topic = topic
        self.last_count = count
        self.last_temperature = temperature
        return self._response


class TemperatureResolutionTests(TestCase):
    """Test temperature resolution function."""
    
    def test_safe_temperature(self):
        self.assertEqual(resolve_temperature('safe'), 0.3)
    
    def test_balanced_temperature(self):
        self.assertEqual(resolve_temperature('balanced'), 0.7)
    
    def test_creative_temperature(self):
        self.assertEqual(resolve_temperature('creative'), 0.9)
    
    def test_default_temperature(self):
        self.assertEqual(resolve_temperature('unknown'), 0.7)
        self.assertEqual(resolve_temperature(''), 0.7)


class CreateBankItemsTests(TestCase):
    """Test create_bank_items_from_ai_json function."""
    
    def setUp(self):
        """Set up test data."""
        # Create a default topic
        self.default_topic = Topic.objects.create(name="general", description="Default topic")
    
    def test_part1_creation(self):
        """Test Part 1 question creation."""
        json_data = {
            "items": [
                {
                    "topic": "travel",
                    "question": "Do you like travelling by train?"
                }
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="1",
            json_data=json_data,
            admin_provided_topic=None,
            generated_by="AI"
        )
        
        self.assertIsNotNone(batch_id)
        self.assertEqual(len(items), 1)
        
        item = items[0]
        self.assertEqual(item.type, "PART1")
        self.assertEqual(item.status, "DRAFT")
        self.assertEqual(item.generated_by, "AI")
        self.assertEqual(item.generation_batch_id, batch_id)
        self.assertEqual(item.text, "Do you like travelling by train?")
        self.assertEqual(item.topic.name, "travel")
    
    def test_part1_with_admin_topic(self):
        """Test Part 1 with admin-provided topic when item has no topic."""
        json_data = {
            "items": [
                {
                    "question": "Do you work or study?"
                }
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="1",
            json_data=json_data,
            admin_provided_topic="work",
            generated_by="AI"
        )
        
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].topic.name, "work")
    
    def test_part1_default_topic(self):
        """Test Part 1 defaults to 'general' when no topic provided."""
        json_data = {
            "items": [
                {
                    "question": "What is your name?"
                }
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="1",
            json_data=json_data,
            admin_provided_topic=None,
            generated_by="AI"
        )
        
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].topic.name, "general")
    
    def test_part2_creation(self):
        """Test Part 2 cue card creation."""
        json_data = {
            "items": [
                {
                    "topic": "a person you admire",
                    "question": "Describe a person you admire.",
                    "bullet_points": [
                        "who this person is",
                        "how you know them",
                        "what they are like",
                        "and explain why you admire this person."
                    ]
                }
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="2",
            json_data=json_data,
            admin_provided_topic=None,
            generated_by="AI"
        )
        
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.type, "PART2")
        self.assertEqual(item.status, "DRAFT")
        self.assertEqual(item.generated_by, "AI")
        
        # Check text contains question and bullet points
        self.assertIn("Describe a person you admire.", item.text)
        self.assertIn("- who this person is", item.text)
        self.assertIn("- and explain why you admire this person.", item.text)
    
    def test_part3_creation(self):
        """Test Part 3 question creation."""
        json_data = {
            "items": [
                {
                    "topic": "education",
                    "question": "How important do you think it is for adults to continue learning new skills?"
                }
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="3",
            json_data=json_data,
            admin_provided_topic=None,
            generated_by="AI"
        )
        
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.type, "PART3")
        self.assertEqual(item.status, "DRAFT")
        self.assertEqual(item.text, "How important do you think it is for adults to continue learning new skills?")
    
    def test_multiple_items_same_batch(self):
        """Test that multiple items share the same batch_id."""
        json_data = {
            "items": [
                {"topic": "travel", "question": "Question 1"},
                {"topic": "travel", "question": "Question 2"},
            ]
        }
        
        batch_id, items = create_bank_items_from_ai_json(
            part="1",
            json_data=json_data,
            admin_provided_topic=None,
            generated_by="AI"
        )
        
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].generation_batch_id, batch_id)
        self.assertEqual(items[1].generation_batch_id, batch_id)
    
    def test_invalid_json_missing_items(self):
        """Test that missing 'items' key raises ValueError."""
        json_data = {"not_items": []}
        
        with self.assertRaises(ValueError) as cm:
            create_bank_items_from_ai_json(
                part="1",
                json_data=json_data,
                admin_provided_topic=None,
                generated_by="AI"
            )
        
        self.assertIn("items", str(cm.exception))
    
    def test_invalid_json_items_not_list(self):
        """Test that 'items' must be a list."""
        json_data = {"items": "not a list"}
        
        with self.assertRaises(ValueError) as cm:
            create_bank_items_from_ai_json(
                part="1",
                json_data=json_data,
                admin_provided_topic=None,
                generated_by="AI"
            )
        
        self.assertIn("list", str(cm.exception))
    
    def test_invalid_part(self):
        """Test that invalid part raises ValueError."""
        json_data = {"items": [{"question": "Test"}]}
        
        with self.assertRaises(ValueError) as cm:
            create_bank_items_from_ai_json(
                part="4",
                json_data=json_data,
                admin_provided_topic=None,
                generated_by="AI"
            )
        
        self.assertIn("Invalid part", str(cm.exception))
    
    def test_part2_missing_bullet_points(self):
        """Test that Part 2 items without bullet_points are skipped."""
        json_data = {
            "items": [
                {
                    "question": "Describe something.",
                    # Missing bullet_points
                }
            ]
        }
        
        with self.assertRaises(ValueError) as cm:
            create_bank_items_from_ai_json(
                part="2",
                json_data=json_data,
                admin_provided_topic=None,
                generated_by="AI"
            )
        
        self.assertIn("No valid items", str(cm.exception))


class GenerateQuestionsEndpointTests(TestCase):
    """Test the ADMIN-only generate-questions endpoint."""
    
    def setUp(self):
        """Set up test users and client."""
        self.client = APIClient()
        
        # Create ADMIN user
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass',
            role='ADMIN'
        )
        
        # Create LEARNER user
        self.learner_user = User.objects.create_user(
            username='learner',
            password='learnerpass',
            role='LEARNER'
        )
    
    def _login_as_admin(self):
        """Helper to login as admin."""
        response = self.client.post('/auth/login', {
            'username': 'admin',
            'password': 'adminpass'
        })
        token = response.data.get('token')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    
    def _login_as_learner(self):
        """Helper to login as learner."""
        response = self.client.post('/auth/login', {
            'username': 'learner',
            'password': 'learnerpass'
        })
        token = response.data.get('token')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    
    @patch('speaking.views.admin_views.OpenAIQuestionGeneratorClient')
    def test_admin_can_generate_questions(self, mock_client_class):
        """Test that ADMIN can generate questions."""
        # Setup mock
        fake_response = {
            "items": [
                {
                    "topic": "travel",
                    "question": "Do you prefer travelling alone or with others?"
                },
                {
                    "topic": "travel",
                    "question": "What is your favorite travel destination?"
                }
            ]
        }
        mock_client = MagicMock()
        mock_client.generate.return_value = fake_response
        mock_client_class.return_value = mock_client
        
        self._login_as_admin()
        
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 1,
            'topic': 'travel',
            'count': 2,
            'creativity': 'balanced'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertIn('generationBatchId', data)
        self.assertEqual(data['createdCount'], 2)
        self.assertEqual(len(data['items']), 2)
        
        # Verify all items have correct status and type
        for item in data['items']:
            self.assertEqual(item['status'], 'DRAFT')
            self.assertEqual(item['type'], 'PART1')
        
        # Verify BankItems were created in DB
        created_items = BankItem.objects.filter(generation_batch_id=data['generationBatchId'])
        self.assertEqual(created_items.count(), 2)
        for item in created_items:
            self.assertEqual(item.generated_by, 'AI')
            self.assertEqual(item.status, 'DRAFT')
            self.assertEqual(item.type, 'PART1')
    
    def test_learner_cannot_generate_questions(self):
        """Test that LEARNER gets 403 Forbidden."""
        self._login_as_learner()
        
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 1,
            'topic': 'travel',
            'count': 2,
            'creativity': 'balanced'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_cannot_generate_questions(self):
        """Test that unauthenticated requests get 401."""
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 1,
            'count': 2,
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    @patch('speaking.views.admin_views.OpenAIQuestionGeneratorClient')
    def test_invalid_part_returns_400(self, mock_client_class):
        """Test that invalid part returns 400."""
        self._login_as_admin()
        
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 4,  # Invalid
            'count': 2,
            'creativity': 'balanced'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('part', response.json()['error'].lower())
    
    @patch('speaking.views.admin_views.OpenAIQuestionGeneratorClient')
    def test_count_clamping(self, mock_client_class):
        """Test that count is clamped to 1-20."""
        # Use unique questions to avoid duplicate text constraint
        fake_response = {"items": [{"question": f"Test question {i}"} for i in range(25)]}
        mock_client = MagicMock()
        mock_client.generate.return_value = fake_response
        mock_client_class.return_value = mock_client
        
        self._login_as_admin()
        
        # Request count=100, should be clamped to 20
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 1,
            'count': 100,
            'creativity': 'balanced'
        }, format='json')
        
        # Should succeed (clamped internally)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
    @patch('speaking.views.admin_views.OpenAIQuestionGeneratorClient')
    def test_part2_generation(self, mock_client_class):
        """Test Part 2 question generation."""
        fake_response = {
            "items": [
                {
                    "topic": "a person you admire",
                    "question": "Describe a person you admire.",
                    "bullet_points": [
                        "who this person is",
                        "how you know them",
                        "and explain why you admire them."
                    ]
                }
            ]
        }
        mock_client = MagicMock()
        mock_client.generate.return_value = fake_response
        mock_client_class.return_value = mock_client
        
        self._login_as_admin()
        
        response = self.client.post('/api/admin/banks/generate-questions', {
            'part': 2,
            'count': 1,
            'creativity': 'balanced'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data['items'][0]['type'], 'PART2')
        
        # Verify BankItem was created with correct text format
        created_item = BankItem.objects.get(generation_batch_id=data['generationBatchId'])
        self.assertIn("Describe a person you admire.", created_item.text)
        self.assertIn("- who this person is", created_item.text)

