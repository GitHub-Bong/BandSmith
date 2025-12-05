"""
Tests for run feedback generation Celery task.

Run tests with:
    python manage.py test speaking.tests.test_run_feedback_task
    or
    pytest speaking/tests/test_run_feedback_task.py
"""

from django.test import TestCase
from decimal import Decimal
from unittest.mock import patch, MagicMock
from speaking.models import User, Run, PartAttempt, EvaluationResult, Topic, BankItem
from speaking.tasks import generate_run_feedback_task


class RunFeedbackTaskTests(TestCase):
    """Tests for run feedback generation Celery task."""
    
    def setUp(self):
        """Set up test data."""
        self.learner_user = User.objects.create_user(
            username='test_learner',
            password='test123',
            role='LEARNER'
        )
        
        self.run = Run.objects.create(
            user=self.learner_user,
            status='PENDING'
        )
        
        # Create topic and bank item
        self.topic = Topic.objects.create(
            name='Test Topic',
            description='Test description'
        )
        
        self.bank_item = BankItem.objects.create(
            topic=self.topic,
            type='PART1',
            status='APPROVED',
            text='Describe a book you have read recently.'
        )
        
        # Create PartAttempt with transcript_json
        self.part_attempt = PartAttempt.objects.create(
            run=self.run,
            part_number=1,
            object_key='test/audio.wav',
            status='DONE',
            transcript_json={
                "segments": [],
                "full_transcript_raw": "Test transcript",
                "stats": {
                    "duration_seconds": 2.5,
                    "word_count_total": 6,
                    "word_count_proper": 6,
                    "words_per_minute": 144.0,
                    "filler_count": 2,
                    "fillers_breakdown": {},
                    "pause_longest_seconds": 0.3,
                    "pause_over_threshold_count": 0
                }
            }
        )
        
        # Create EvaluationResult with Azure summary in eval_json
        self.eval_result = EvaluationResult.objects.create(
            part_attempt=self.part_attempt,
            fc=7.0,
            lr=6.5,
            gra=6.0,
            prn=6.5,
            overall=6.5,
            tips=[],
            eval_json={
                "transcript": "Test transcript for feedback generation",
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
                "problem_words": [
                    {
                        "word": "test",
                        "issue": "mispronunciation",
                        "accuracy": 0.65,
                        "confidence": 0.85
                    }
                ],
                "meta": {
                    "question": "Describe a book you have read recently.",
                    "duration_seconds": 2.5
                }
            }
        )
    
    @patch('speaking.tasks.OpenAIFeedbackClient')
    def test_generate_run_feedback_task_creates_json(self, MockClient):
        """Test that generate_run_feedback_task creates final_feedback_json."""
        fake_response = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "In Part 1, you used some filler words. Try to pause instead.",
                        "vocab": "Your vocabulary was appropriate.",
                        "grammar": "Watch your tense consistency.",
                        "pronunciation": "Pronunciation is estimated from text only."
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Good overall performance. Focus on reducing fillers."
            }
        }
        
        # Mock the client
        mock_instance = MagicMock()
        mock_instance.generate.return_value = fake_response
        MockClient.return_value = mock_instance
        
        # Execute task
        generate_run_feedback_task(str(self.run.id))
        
        # Refresh from DB
        self.run.refresh_from_db()
        
        # Verify final_feedback_json was created
        self.assertIsNotNone(self.run.final_feedback_json)
        self.assertEqual(self.run.final_feedback_json["runFeedback"]["overallComment"], fake_response["runFeedback"]["overallComment"])
        self.assertIn("1", self.run.final_feedback_json["perPart"])
    
    @patch('speaking.tasks.OpenAIFeedbackClient')
    def test_generate_run_feedback_task_skips_if_already_exists(self, MockClient):
        """Test that task skips if final_feedback_json already exists."""
        # Set existing feedback
        existing_feedback = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "Existing feedback",
                        "vocab": "Existing",
                        "grammar": "Existing",
                        "pronunciation": "Existing"
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Existing comment"
            }
        }
        self.run.final_feedback_json = existing_feedback
        self.run.save()
        
        # Execute task
        generate_run_feedback_task(str(self.run.id))
        
        # Refresh from DB
        self.run.refresh_from_db()
        
        # Verify feedback was not changed
        self.assertEqual(self.run.final_feedback_json["runFeedback"]["overallComment"], "Existing comment")
        
        # Verify client was not called
        MockClient.assert_not_called()
    
    def test_generate_run_feedback_task_handles_nonexistent_run(self):
        """Test that task handles nonexistent run gracefully."""
        import uuid
        nonexistent_id = str(uuid.uuid4())
        
        # Should not raise exception
        generate_run_feedback_task(nonexistent_id)
        
        # No assertions needed, just verify it doesn't crash
    
    @patch('speaking.tasks.OpenAIFeedbackClient')
    def test_generate_run_feedback_task_handles_llm_failure(self, MockClient):
        """Test that task handles LLM failures gracefully."""
        # Mock client to raise exception
        mock_instance = MagicMock()
        mock_instance.generate.side_effect = Exception("LLM API error")
        MockClient.return_value = mock_instance
        
        # Execute task (will retry, then fail)
        with self.assertRaises(Exception):
            generate_run_feedback_task(str(self.run.id))
        
        # Refresh from DB
        self.run.refresh_from_db()
        
        # Verify final_feedback_json was not created
        self.assertIsNone(self.run.final_feedback_json)

