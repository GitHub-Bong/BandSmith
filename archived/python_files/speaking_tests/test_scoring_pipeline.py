"""
Tests for scoring pipeline (Celery integration).

DEPRECATED: These tests were written for GPT-based scoring (P2-3).
As of AZ-2, the pipeline uses Azure Pronunciation Assessment.

For Azure-based scoring tests, see: test_scoring_pipeline_azure.py

These tests are kept for reference but may fail with the new Azure-based pipeline.
"""

from django.test import TestCase
from unittest import skip
from unittest.mock import patch, MagicMock
from speaking.models import User, Run, PartAttempt, EvaluationResult, BankItem, Topic
from speaking.tasks import score_audio
from speaking.evaluation_schema import FLUENCY_TAGS, VOCAB_TAGS


class ScoringPipelineTests(TestCase):
    """Tests for the scoring pipeline Celery task."""
    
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
        
        # Create a topic and bank item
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
        
        self.part_attempt = PartAttempt.objects.create(
            run=self.run,
            part_number=1,
            object_key='test/audio.wav',
            status='QUEUED',
            transcript_json={
                "segments": [
                    {
                        "index": 1,
                        "start": 0.0,
                        "end": 2.5,
                        "text": "I recently read The Great Gatsby."
                    }
                ],
                "full_transcript_raw": "I recently read The Great Gatsby.",
                "stats": {
                    "duration_seconds": 2.5,
                    "word_count_total": 6,
                    "word_count_proper": 6,
                    "words_per_minute": 144.0,
                    "filler_count": 0,
                    "fillers_breakdown": {},
                    "pause_longest_seconds": 0.0,
                    "pause_over_threshold_count": 0
                }
            }
        )
    
    @skip("Deprecated: GPT-based scoring replaced by Azure (AZ-2). See test_scoring_pipeline_azure.py")
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.transcribe_to_srt')
    @patch('speaking.tasks.OpenAIEvaluationClient')
    def test_score_audio_creates_eval_json(self, mock_client_class, mock_transcribe, mock_presigned):
        """Test that score_audio task creates EvaluationResult with eval_json."""
        # Setup mocks
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        mock_transcribe.return_value = """1
00:00:00,000 --> 00:00:02,500
I recently read The Great Gatsby.
"""
        
        # Mock LLM client
        mock_client = MagicMock()
        mock_client.score.return_value = {
            "overall_band": 7.0,
            "fluency": {
                "band": 7.0,
                "issues": []
            },
            "vocab": {
                "band": 7.5,
                "issues": []
            },
            "grammar": {
                "band": 7.0,
                "issues": []
            },
            "pronunciation": {
                "band": 6.5,
                "issues": ["word_stress"]
            }
        }
        mock_client_class.return_value = mock_client
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Verify status
        self.assertEqual(self.part_attempt.status, 'DONE')
        
        # Verify EvaluationResult was created
        result = EvaluationResult.objects.get(part_attempt=self.part_attempt)
        
        # Verify eval_json is populated
        self.assertIsNotNone(result.eval_json)
        self.assertNotEqual(result.eval_json, {})
        
        # Verify structure
        self.assertIn("overall_band", result.eval_json)
        self.assertIn("fluency", result.eval_json)
        self.assertIn("vocab", result.eval_json)
        self.assertIn("grammar", result.eval_json)
        self.assertIn("pronunciation", result.eval_json)
        
        # Verify values
        self.assertEqual(result.eval_json["overall_band"], 7.0)
        self.assertEqual(result.eval_json["fluency"]["band"], 7.0)
        self.assertEqual(result.eval_json["pronunciation"]["band"], 6.5)
        self.assertIn("word_stress", result.eval_json["pronunciation"]["issues"])
        
        # Verify legacy fields are also populated (backward compatibility)
        self.assertEqual(result.overall, 7.0)
        self.assertEqual(result.fc, 7.0)
        self.assertEqual(result.lr, 7.5)
        self.assertEqual(result.gra, 7.0)
        self.assertEqual(result.prn, 6.5)
    
    @skip("Deprecated: GPT-based scoring replaced by Azure (AZ-2). See test_scoring_pipeline_azure.py")
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.transcribe_to_srt')
    @patch('speaking.tasks.OpenAIEvaluationClient')
    def test_score_audio_handles_llm_failure(self, mock_client_class, mock_transcribe, mock_presigned):
        """Test that LLM failures are handled gracefully."""
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        mock_transcribe.return_value = """1
00:00:00,000 --> 00:00:02,500
Test transcript.
"""
        
        # Mock LLM client to raise exception
        mock_client = MagicMock()
        mock_client.score.side_effect = Exception("LLM API error")
        mock_client_class.return_value = mock_client
        
        # Execute task (should fail and mark as FAILED after retries)
        try:
            score_audio(str(self.part_attempt.id))
        except Exception:
            pass  # Expected to fail
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Should be marked as FAILED
        self.assertEqual(self.part_attempt.status, 'FAILED')
    
    @skip("Deprecated: GPT-based scoring replaced by Azure (AZ-2). See test_scoring_pipeline_azure.py")
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.transcribe_to_srt')
    @patch('speaking.tasks.OpenAIEvaluationClient')
    def test_score_audio_handles_invalid_eval_json(self, mock_client_class, mock_transcribe, mock_presigned):
        """Test that invalid eval_json from LLM is handled."""
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        mock_transcribe.return_value = """1
00:00:00,000 --> 00:00:02,500
Test transcript.
"""
        
        # Mock LLM client to return invalid response
        mock_client = MagicMock()
        mock_client.score.return_value = {
            "overall_band": 7.0,
            "fluency": {
                "band": 7.0,
                "issues": ["invalid_tag"]  # Invalid tag
            },
            # Missing other criteria
        }
        mock_client_class.return_value = mock_client
        
        # Execute task (should fail validation)
        try:
            score_audio(str(self.part_attempt.id))
        except Exception:
            pass  # Expected to fail
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Should be marked as FAILED due to validation error
        self.assertEqual(self.part_attempt.status, 'FAILED')
    
    @skip("Deprecated: GPT-based scoring replaced by Azure (AZ-2). See test_scoring_pipeline_azure.py")
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.transcribe_to_srt')
    @patch('speaking.tasks.OpenAIEvaluationClient')
    def test_score_audio_updates_existing_evaluation_result(self, mock_client_class, mock_transcribe, mock_presigned):
        """Test that existing EvaluationResult is updated, not duplicated."""
        # Create existing EvaluationResult
        existing_result = EvaluationResult.objects.create(
            part_attempt=self.part_attempt,
            fc=5.0,
            lr=5.0,
            gra=5.0,
            prn=5.0,
            overall=5.0,
            tips=[],
            eval_json={}
        )
        
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        mock_transcribe.return_value = """1
00:00:00,000 --> 00:00:02,500
I recently read The Great Gatsby.
"""
        
        mock_client = MagicMock()
        mock_client.score.return_value = {
            "overall_band": 7.0,
            "fluency": {"band": 7.0, "issues": []},
            "vocab": {"band": 7.5, "issues": []},
            "grammar": {"band": 7.0, "issues": []},
            "pronunciation": {"band": 6.5, "issues": []}
        }
        mock_client_class.return_value = mock_client
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Verify only one EvaluationResult exists
        results = EvaluationResult.objects.filter(part_attempt=self.part_attempt)
        self.assertEqual(results.count(), 1)
        
        # Verify it's the same one, updated
        existing_result.refresh_from_db()
        self.assertEqual(existing_result.overall, 7.0)
        self.assertNotEqual(existing_result.eval_json, {})

