"""
AZ-2/AZ-5 scoring pipeline tests.

Tests the Celery scoring pipeline using Azure Pronunciation Assessment.

- Ensure Celery scoring uses Azure summary (assess_speaking, which can be MOCK or LIVE).
- Ensure EvaluationResult.eval_json and PartAttempt.transcript_json are populated correctly.

Run via:
    python manage.py test speaking.tests.test_scoring_pipeline_azure
or:
    pytest speaking/tests/test_scoring_pipeline_azure.py
"""

from django.test import TestCase
from unittest.mock import patch, MagicMock
from speaking.models import User, Run, PartAttempt, EvaluationResult, BankItem, Topic
from speaking.tasks import score_audio
from speaking.azure_summary import validate_azure_summary


class AzureScoringPipelineTests(TestCase):
    """Tests for the Azure-based scoring pipeline Celery task."""
    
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
            status='QUEUED'
        )
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_uses_azure_summary(self, mock_assess, mock_presigned):
        """Test that score_audio task uses Azure assessment and creates Azure summary."""
        # Setup mocks
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Create a valid Azure summary
        azure_summary = {
            "transcript": "I recently read The Great Gatsby. It was a very interesting book.",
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
                "lexical_resource": 7.5,
                "grammatical_range_accuracy": 7.0,
                "pronunciation": 7.0,
                "overall": 7.0
            },
            "problem_words": [
                {
                    "word": "Gatsby",
                    "issue": "mispronunciation",
                    "accuracy": 0.65,
                    "confidence": 0.85
                }
            ],
            "meta": {
                "question": "Describe a book you have read recently.",
                "duration_seconds": 60.0
            }
        }
        
        # Validate it's a proper summary
        validate_azure_summary(azure_summary)
        
        mock_assess.return_value = azure_summary
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Verify status
        self.assertEqual(self.part_attempt.status, 'DONE')
        
        # Verify Azure adapter was called with correct args
        mock_assess.assert_called_once()
        call_args = mock_assess.call_args
        self.assertEqual(call_args[0][0], 'https://s3.example.com/audio.wav')  # audio_url
        self.assertEqual(call_args[0][1], 'Describe a book you have read recently.')  # question
        
        # Verify EvaluationResult was created
        result = EvaluationResult.objects.get(part_attempt=self.part_attempt)
        
        # Verify eval_json contains Azure summary
        self.assertIsNotNone(result.eval_json)
        self.assertNotEqual(result.eval_json, {})
        
        # Verify Azure summary structure
        self.assertIn("transcript", result.eval_json)
        self.assertIn("overall_scores", result.eval_json)
        self.assertIn("ielts_bands", result.eval_json)
        self.assertIn("problem_words", result.eval_json)
        self.assertIn("meta", result.eval_json)
        
        # Verify values match
        self.assertEqual(result.eval_json["transcript"], azure_summary["transcript"])
        self.assertEqual(result.eval_json["overall_scores"], azure_summary["overall_scores"])
        self.assertEqual(result.eval_json["ielts_bands"], azure_summary["ielts_bands"])
        self.assertEqual(result.eval_json["meta"]["question"], azure_summary["meta"]["question"])
        
        # Verify legacy fields are populated from IELTS bands (backward compatibility)
        self.assertEqual(result.overall, 7.0)
        self.assertEqual(result.fc, 7.0)  # fluency_coherence
        self.assertEqual(result.lr, 7.5)  # lexical_resource
        self.assertEqual(result.gra, 7.0)  # grammatical_range_accuracy
        self.assertEqual(result.prn, 7.0)  # pronunciation
        
        # Verify transcript_json is populated from Azure summary
        self.assertIsNotNone(self.part_attempt.transcript_json)
        self.assertEqual(
            self.part_attempt.transcript_json["full_transcript_raw"],
            azure_summary["transcript"]
        )
        self.assertEqual(
            self.part_attempt.transcript_json["stats"]["duration_seconds"],
            azure_summary["meta"]["duration_seconds"]
        )
        
        # Verify word count is computed
        expected_word_count = len(azure_summary["transcript"].split())
        self.assertEqual(
            self.part_attempt.transcript_json["stats"]["word_count_total"],
            expected_word_count
        )
        
        # Verify WPM is computed
        duration = azure_summary["meta"]["duration_seconds"]
        expected_wpm = (expected_word_count / duration * 60.0) if duration > 0 else 0.0
        self.assertAlmostEqual(
            self.part_attempt.transcript_json["stats"]["words_per_minute"],
            expected_wpm,
            places=1
        )
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_handles_azure_failure(self, mock_assess, mock_presigned):
        """Test that Azure assessment failures are handled gracefully."""
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Mock Azure adapter to raise exception
        mock_assess.side_effect = Exception("Azure API error")
        
        # Execute task (should fail and mark as FAILED after retries)
        try:
            score_audio(str(self.part_attempt.id))
        except Exception:
            pass  # Expected to fail
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Should be marked as FAILED
        self.assertEqual(self.part_attempt.status, 'FAILED')
        
        # No EvaluationResult should be created
        self.assertFalse(EvaluationResult.objects.filter(part_attempt=self.part_attempt).exists())
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_handles_invalid_azure_summary(self, mock_assess, mock_presigned):
        """Test that invalid Azure summary is handled."""
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Mock Azure adapter to raise ValueError (validation error)
        # This simulates what would happen if assess_speaking_mock validates and finds invalid data
        mock_assess.side_effect = ValueError("Azure summary validation failed: missing 'overall_scores'")
        
        # Execute task (should fail validation)
        try:
            score_audio(str(self.part_attempt.id))
        except Exception:
            pass  # Expected to fail
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Should be marked as FAILED due to validation error
        self.assertEqual(self.part_attempt.status, 'FAILED')
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_updates_existing_evaluation_result(self, mock_assess, mock_presigned):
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
        
        # Create a valid Azure summary
        azure_summary = {
            "transcript": "I recently read The Great Gatsby.",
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
                "lexical_resource": 7.5,
                "grammatical_range_accuracy": 7.0,
                "pronunciation": 7.0,
                "overall": 7.0
            },
            "problem_words": [],
            "meta": {
                "question": "Describe a book you have read recently.",
                "duration_seconds": 45.0
            }
        }
        mock_assess.return_value = azure_summary
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Verify only one EvaluationResult exists
        results = EvaluationResult.objects.filter(part_attempt=self.part_attempt)
        self.assertEqual(results.count(), 1)
        
        # Verify it's the same one, updated
        existing_result.refresh_from_db()
        self.assertEqual(existing_result.overall, 7.0)
        self.assertEqual(existing_result.eval_json, azure_summary)
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_handles_missing_bank_item(self, mock_assess, mock_presigned):
        """Test that missing BankItem is handled gracefully."""
        # Delete the bank item
        self.bank_item.delete()
        
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Should be marked as FAILED
        self.assertEqual(self.part_attempt.status, 'FAILED')
        
        # Azure adapter should not be called
        mock_assess.assert_not_called()
    
    @patch('speaking.tasks.generate_presigned_get')
    @patch('speaking.tasks.assess_speaking')
    def test_scoring_pipeline_transcript_json_structure(self, mock_assess, mock_presigned):
        """Test that transcript_json has correct structure from Azure summary."""
        mock_presigned.return_value = 'https://s3.example.com/audio.wav'
        
        azure_summary = {
            "transcript": "This is a test transcript with multiple words.",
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
                "lexical_resource": 7.5,
                "grammatical_range_accuracy": 7.0,
                "pronunciation": 7.0,
                "overall": 7.0
            },
            "problem_words": [],
            "meta": {
                "question": "Describe a book you have read recently.",
                "duration_seconds": 90.0
            }
        }
        mock_assess.return_value = azure_summary
        
        # Execute task
        score_audio(str(self.part_attempt.id))
        
        # Refresh from DB
        self.part_attempt.refresh_from_db()
        
        # Verify transcript_json structure
        transcript_json = self.part_attempt.transcript_json
        self.assertIsNotNone(transcript_json)
        self.assertIn("segments", transcript_json)
        self.assertIn("full_transcript_raw", transcript_json)
        self.assertIn("stats", transcript_json)
        
        # Verify transcript
        self.assertEqual(transcript_json["full_transcript_raw"], azure_summary["transcript"])
        
        # Verify stats
        stats = transcript_json["stats"]
        self.assertEqual(stats["duration_seconds"], 90.0)
        
        # Verify word count
        expected_word_count = len(azure_summary["transcript"].split())
        self.assertEqual(stats["word_count_total"], expected_word_count)
        self.assertEqual(stats["word_count_proper"], expected_word_count)  # Azure doesn't distinguish
        
        # Verify WPM
        expected_wpm = (expected_word_count / 90.0 * 60.0)
        self.assertAlmostEqual(stats["words_per_minute"], expected_wpm, places=1)
        
        # Verify Azure-specific fields are set to defaults (not available from summary)
        self.assertEqual(stats["filler_count"], 0)
        self.assertEqual(stats["pause_longest_seconds"], 0.0)

