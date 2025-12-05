"""
Tests for GET /runs/{id}/result using Azure-based EvaluationResult.eval_json
and Run.final_feedback_json, while preserving the v2.0 public API shape.

AZ-4: Updated to read from Azure summary structure (ielts_bands, overall_scores, problem_words)
instead of old GPT-based eval_json.

Run tests with:
    python manage.py test speaking.tests.test_run_result_api
    or
    pytest speaking/tests/test_run_result_api.py
"""

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from decimal import Decimal
from speaking.models import User, Run, PartAttempt, EvaluationResult, Topic, BankItem


class RunResultAPITests(TestCase):
    """Tests for GET /runs/{id}/result endpoint (v2.0)."""
    
    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        # Create learner user
        self.learner_user = User.objects.create_user(
            username='test_learner',
            password='test123',
            role='LEARNER'
        )
        
        # Create another learner user (for forbidden test)
        self.other_learner = User.objects.create_user(
            username='other_learner',
            password='test123',
            role='LEARNER'
        )
        
        # Create admin user
        self.admin_user = User.objects.create_user(
            username='admin',
            password='admin123',
            role='ADMIN',
            is_staff=True
        )
        
        # Create run for learner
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
                    "duration_seconds": 92.5,
                    "word_count_total": 210,
                    "word_count_proper": 192,
                    "words_per_minute": 137.0,
                    "filler_count": 18,
                    "fillers_breakdown": {"um": 12, "uh": 6},
                    "pause_longest_seconds": 2.3,
                    "pause_over_threshold_count": 2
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
                "transcript": "today was a burst of adventures...",
                "overall_scores": {
                    "pronunciation": 73,
                    "accuracy": 78,
                    "fluency": 61,
                    "prosody": 55,
                    "vocabulary": 65,
                    "grammar": 52,
                    "topic": 80,
                },
                "ielts_bands": {
                    "fluency_coherence": 7.0,
                    "lexical_resource": 6.5,
                    "grammatical_range_accuracy": 6.0,
                    "pronunciation": 6.5,
                    "overall": 6.5,
                },
                "problem_words": [],
                "meta": {
                    "question": "Describe a fun day you recently had.",
                    "duration_seconds": 58.0,
                },
                # Tags for issues (optional, can be derived from bands if missing)
                "tags": {
                    "fluency": ["frequent_fillers", "short_answers"],
                    "vocab": ["limited_range"],
                    "grammar": ["tense_consistency"],
                    "pronunciation": []
                }
            }
        )
        
        # Create final_feedback_json
        self.run.final_feedback_json = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "In Part 1, you used some filler words. Try to pause instead of saying 'um'.",
                        "vocab": "Your vocabulary was appropriate for the topic.",
                        "grammar": "Watch your tense consistency when telling stories.",
                        "pronunciation": "Pronunciation is estimated from text only (approximate)."
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Good overall performance. Focus on reducing fillers and maintaining tense consistency."
            }
        }
        self.run.save()
    
    def test_get_result_happy_path(self):
        """Test GET /runs/{id}/result with complete data (happy path)."""
        self.client.force_authenticate(user=self.learner_user)
        
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        # Check top-level keys
        self.assertIn('overallBand', data)
        self.assertIn('parts', data)
        self.assertIn('runFeedback', data)
        self.assertIn('updatedAt', data)
        
        # Check overallBand
        self.assertEqual(data['overallBand'], 6.5)
        
        # Check parts array
        self.assertEqual(len(data['parts']), 1)
        part = data['parts'][0]
        
        # Check part structure
        self.assertEqual(part['n'], 1)
        self.assertIn('bands', part)
        self.assertIn('issues', part)
        self.assertIn('stats', part)
        self.assertIn('feedback', part)
        
        # Check bands (mapped from Azure ielts_bands)
        bands = part['bands']
        self.assertEqual(bands['fluency'], 7.0)  # from fluency_coherence
        self.assertEqual(bands['vocab'], 6.5)  # from lexical_resource
        self.assertEqual(bands['grammar'], 6.0)  # from grammatical_range_accuracy
        self.assertEqual(bands['pronunciation'], 6.5)  # from pronunciation
        self.assertEqual(bands['overall'], 6.5)  # from overall
        
        # Check issues (from tags if present, otherwise derived from bands)
        issues = part['issues']
        self.assertEqual(issues['fluency'], ['frequent_fillers', 'short_answers'])
        self.assertEqual(issues['vocab'], ['limited_range'])
        self.assertEqual(issues['grammar'], ['tense_consistency'])
        self.assertEqual(issues['pronunciation'], [])
        
        # Check stats
        stats = part['stats']
        self.assertEqual(stats['durationSeconds'], 92.5)
        self.assertEqual(stats['wordCountTotal'], 210)
        self.assertEqual(stats['wordCountProper'], 192)
        self.assertEqual(stats['wordsPerMinute'], 137.0)
        self.assertEqual(stats['fillerCount'], 18)
        self.assertEqual(stats['longestPauseSeconds'], 2.3)
        
        # Check feedback
        feedback = part['feedback']
        self.assertIn('fluency', feedback)
        self.assertIn('vocab', feedback)
        self.assertIn('grammar', feedback)
        self.assertIn('pronunciation', feedback)
        self.assertGreater(len(feedback['fluency']), 0)
        
        # Check runFeedback
        self.assertIn('overallComment', data['runFeedback'])
        self.assertIsNotNone(data['runFeedback']['overallComment'])
    
    def test_get_result_forbidden_for_other_learner(self):
        """Test that another learner cannot access the run."""
        self.client.force_authenticate(user=self.other_learner)
        
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('detail', response.json() or {})
    
    def test_get_result_admin_override(self):
        """Test that admin can access any run."""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIn('overallBand', data)
        self.assertIn('parts', data)
    
    def test_get_result_requires_authentication(self):
        """Test that unauthenticated requests are rejected."""
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_get_result_nonexistent_run(self):
        """Test that nonexistent run returns 404."""
        import uuid
        nonexistent_id = uuid.uuid4()
        
        self.client.force_authenticate(user=self.learner_user)
        response = self.client.get(f'/runs/{nonexistent_id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_get_result_with_multiple_parts(self):
        """Test result with multiple parts."""
        # Create second part
        part_attempt_2 = PartAttempt.objects.create(
            run=self.run,
            part_number=2,
            object_key='test/audio2.wav',
            status='DONE',
            transcript_json={
                "segments": [],
                "full_transcript_raw": "Test transcript",
                "stats": {
                    "duration_seconds": 120.0,
                    "word_count_total": 250,
                    "word_count_proper": 240,
                    "words_per_minute": 120.0,
                    "filler_count": 5,
                    "fillers_breakdown": {},
                    "pause_longest_seconds": 1.5,
                    "pause_over_threshold_count": 1
                }
            }
        )
        
        EvaluationResult.objects.create(
            part_attempt=part_attempt_2,
            fc=7.5,
            lr=7.0,
            gra=7.0,
            prn=7.0,
            overall=7.0,
            tips=[],
            eval_json={
                "transcript": "Test transcript for part 2",
                "overall_scores": {
                    "pronunciation": 80,
                    "accuracy": 85,
                    "fluency": 75,
                    "prosody": 78,
                    "vocabulary": 82,
                    "grammar": 80,
                    "topic": 85
                },
                "ielts_bands": {
                    "fluency_coherence": 7.5,
                    "lexical_resource": 7.0,
                    "grammatical_range_accuracy": 7.0,
                    "pronunciation": 7.0,
                    "overall": 7.0
                },
                "problem_words": [],
                "meta": {
                    "question": "Part 2 question",
                    "duration_seconds": 120.0
                }
            }
        )
        
        # Update feedback to include part 2
        self.run.final_feedback_json["perPart"]["2"] = {
            "feedback": {
                "fluency": "Part 2 feedback",
                "vocab": "Part 2 vocab feedback",
                "grammar": "Part 2 grammar feedback",
                "pronunciation": "Part 2 pronunciation feedback"
            }
        }
        self.run.save()
        
        self.client.force_authenticate(user=self.learner_user)
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        # Should have 2 parts
        self.assertEqual(len(data['parts']), 2)
        
        # Overall band should be average of 6.5 and 7.0 = 6.75, rounded to nearest 0.5
        # 6.75 rounds to 7.0 (round(6.75 * 2) / 2.0 = 7.0)
        self.assertEqual(data['overallBand'], 7.0)
        
        # Parts should be sorted by n
        self.assertEqual(data['parts'][0]['n'], 1)
        self.assertEqual(data['parts'][1]['n'], 2)
    
    def test_get_result_without_feedback(self):
        """Test result when final_feedback_json is missing."""
        self.run.final_feedback_json = None
        self.run.save()
        
        self.client.force_authenticate(user=self.learner_user)
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        # Feedback should be None when missing
        part = data['parts'][0]
        self.assertIsNone(part['feedback']['fluency'])
        self.assertIsNone(part['feedback']['vocab'])
        
        # runFeedback.overallComment should be null
        self.assertIsNone(data['runFeedback']['overallComment'])
    
    def test_get_result_without_stats(self):
        """Test result when transcript_json.stats is missing."""
        self.part_attempt.transcript_json = {
            "segments": [],
            "full_transcript_raw": "Test"
        }
        self.part_attempt.save()
        
        self.client.force_authenticate(user=self.learner_user)
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        # Stats should default to None (not 0) when missing
        part = data['parts'][0]
        self.assertIsNone(part['stats']['durationSeconds'])
        self.assertIsNone(part['stats']['wordCountTotal'])
        self.assertIsNone(part['stats']['wordsPerMinute'])
    
    def test_get_result_no_evaluated_parts(self):
        """Test result when no parts have been evaluated yet."""
        # Delete evaluation result
        self.eval_result.delete()
        
        self.client.force_authenticate(user=self.learner_user)
        response = self.client.get(f'/runs/{self.run.id}/result')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        # overallBand should be null
        self.assertIsNone(data['overallBand'])
        
        # parts should be empty
        self.assertEqual(len(data['parts']), 0)


