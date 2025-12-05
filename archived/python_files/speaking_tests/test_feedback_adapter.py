"""
Tests for feedback adapter (GPT final feedback generation).

Run tests with:
    python manage.py test speaking.tests.test_feedback_adapter
    or
    pytest speaking/tests/test_feedback_adapter.py
"""

from django.test import TestCase
from decimal import Decimal
from speaking.models import User, Run, PartAttempt, EvaluationResult, Topic, BankItem, KBArticle
from speaking.feedback_adapter import (
    build_run_feedback_context,
    generate_final_feedback_for_run,
    FeedbackLLMClient,
)
from speaking.feedback_schema import validate_final_feedback_json


class FakeFeedbackClient:
    """Fake LLM client for testing."""
    
    def __init__(self, response: dict):
        self.response = response
        self.last_prompt = None
    
    def generate(self, prompt: str) -> dict:
        self.last_prompt = prompt
        return self.response


class FeedbackAdapterTests(TestCase):
    """Tests for feedback adapter functionality."""
    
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
                    "filler_count": 2,
                    "fillers_breakdown": {"um": 2},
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
                    "lexical_resource": 6.5,
                    "grammatical_range_accuracy": 6.0,
                    "pronunciation": 6.5,
                    "overall": 6.5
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
                    "duration_seconds": 2.5
                }
            }
        )
        
        # Create KB articles
        self.kb_fluency = KBArticle.objects.create(
            part='1',
            criterion='fluency',
            band_min=Decimal('5.0'),
            band_max=Decimal('7.0'),
            tags=['frequent_fillers'],
            title='Reducing Filler Words',
            body_markdown='Practice pausing instead of using filler words like "um" and "uh".'
        )
        
        self.kb_grammar = KBArticle.objects.create(
            part='1',
            criterion='grammar',
            band_min=Decimal('5.0'),
            band_max=Decimal('7.0'),
            tags=['tense_consistency'],
            title='Maintaining Tense Consistency',
            body_markdown='Keep verb tenses consistent when telling stories.'
        )
    
    def test_build_run_feedback_context(self):
        """Test that build_run_feedback_context builds correct context."""
        context = build_run_feedback_context(self.run)
        
        # Check structure
        self.assertIn("overallBand", context)
        self.assertIn("parts", context)
        self.assertEqual(len(context["parts"]), 1)
        
        # Check part data
        part_data = context["parts"][0]
        self.assertEqual(part_data["n"], 1)
        self.assertIn("bands", part_data)
        self.assertIn("scores", part_data)
        self.assertIn("problemWords", part_data)
        self.assertIn("stats", part_data)
        self.assertIn("kb", part_data)
        self.assertIn("question", part_data)
        self.assertIn("transcript", part_data)
        
        # Check bands (Azure structure)
        self.assertEqual(part_data["bands"]["fluency_coherence"], 7.0)
        self.assertEqual(part_data["bands"]["lexical_resource"], 6.5)
        self.assertEqual(part_data["bands"]["grammatical_range_accuracy"], 6.0)
        self.assertEqual(part_data["bands"]["pronunciation"], 6.5)
        self.assertEqual(part_data["bands"]["overall"], 6.5)
        
        # Check scores
        self.assertIn("scores", part_data)
        self.assertEqual(part_data["scores"]["pronunciation"], 75)
        
        # Check problem words
        self.assertIn("problemWords", part_data)
        self.assertEqual(len(part_data["problemWords"]), 1)
        self.assertEqual(part_data["problemWords"][0]["word"], "Gatsby")
        
        # Check question and transcript
        self.assertIn("question", part_data)
        self.assertIn("transcript", part_data)
        
        # Check stats
        self.assertEqual(part_data["stats"]["durationSeconds"], 2.5)
        self.assertEqual(part_data["stats"]["wordsPerMinute"], 144.0)
        self.assertEqual(part_data["stats"]["fillerCount"], 2)
        
        # Check KB snippets
        self.assertGreater(len(part_data["kb"]["fluency"]), 0)
        self.assertGreater(len(part_data["kb"]["grammar"]), 0)
        self.assertIn("title", part_data["kb"]["fluency"][0])
        self.assertIn("body", part_data["kb"]["fluency"][0])
    
    def test_generate_final_feedback_for_run_happy_path(self):
        """Test generate_final_feedback_for_run with valid response."""
        fake_response = {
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
        
        fake_client = FakeFeedbackClient(fake_response)
        
        result = generate_final_feedback_for_run(self.run, fake_client)
        
        # Assert returned dict matches (or is cleaned version)
        self.assertIn("perPart", result)
        self.assertIn("runFeedback", result)
        self.assertEqual(result["runFeedback"]["overallComment"], fake_response["runFeedback"]["overallComment"])
        self.assertIn("1", result["perPart"])
        self.assertIn("feedback", result["perPart"]["1"])
        
        # Assert prompt was built
        self.assertIsNotNone(fake_client.last_prompt)
        self.assertIn("Part 1", fake_client.last_prompt)
        self.assertIn("Azure", fake_client.last_prompt)  # Should mention Azure
        self.assertIn("Gatsby", fake_client.last_prompt)  # Should include problem word
    
    def test_generate_final_feedback_for_run_invalid_structure(self):
        """Test that invalid structure raises ValidationError."""
        # Missing runFeedback
        fake_response = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "Test",
                        "vocab": "Test",
                        "grammar": "Test",
                        "pronunciation": "Test"
                    }
                }
            }
        }
        
        fake_client = FakeFeedbackClient(fake_response)
        
        with self.assertRaises(Exception):  # ValidationError from validator
            generate_final_feedback_for_run(self.run, fake_client)
    
    def test_generate_final_feedback_for_run_missing_feedback_key(self):
        """Test that missing feedback key raises ValidationError."""
        fake_response = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "Test",
                        "vocab": "Test",
                        "grammar": "Test"
                        # Missing pronunciation
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Test comment"
            }
        }
        
        fake_client = FakeFeedbackClient(fake_response)
        
        with self.assertRaises(Exception):  # ValidationError from validator
            generate_final_feedback_for_run(self.run, fake_client)
    
    def test_build_run_feedback_context_with_multiple_parts(self):
        """Test context building with multiple parts."""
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
                    "duration_seconds": 10.0,
                    "word_count_total": 20,
                    "word_count_proper": 20,
                    "words_per_minute": 120.0,
                    "filler_count": 0,
                    "fillers_breakdown": {},
                    "pause_longest_seconds": 0.0,
                    "pause_over_threshold_count": 0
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
                    "duration_seconds": 10.0
                }
            }
        )
        
        context = build_run_feedback_context(self.run)
        
        # Should have 2 parts
        self.assertEqual(len(context["parts"]), 2)
        
        # Overall band should be average of 6.5 and 7.0 = 6.75
        self.assertAlmostEqual(context["overallBand"], 6.75, places=1)
        
        # Check both parts have Azure structure
        self.assertEqual(len(context["parts"]), 2)
        for part_data in context["parts"]:
            self.assertIn("bands", part_data)
            self.assertIn("scores", part_data)
            self.assertIn("problemWords", part_data)
            self.assertIn("question", part_data)
            self.assertIn("transcript", part_data)
    
    def test_build_run_feedback_context_no_results(self):
        """Test context building when no evaluation results exist."""
        empty_run = Run.objects.create(
            user=self.learner_user,
            status='PENDING'
        )
        
        context = build_run_feedback_context(empty_run)
        
        self.assertIsNone(context["overallBand"])
        self.assertEqual(len(context["parts"]), 0)
    
    def test_validate_final_feedback_json_valid(self):
        """Test validate_final_feedback_json with valid data."""
        valid_data = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "Good fluency overall.",
                        "vocab": "Appropriate vocabulary.",
                        "grammar": "Minor grammar issues.",
                        "pronunciation": "Pronunciation is clear."
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Overall good performance."
            }
        }
        
        result = validate_final_feedback_json(valid_data)
        
        self.assertIn("perPart", result)
        self.assertIn("runFeedback", result)
        self.assertEqual(result["runFeedback"]["overallComment"], "Overall good performance.")
    
    def test_validate_final_feedback_json_invalid(self):
        """Test validate_final_feedback_json with invalid data."""
        from speaking.feedback_schema import ValidationError
        
        # Missing runFeedback
        invalid_data = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "Test",
                        "vocab": "Test",
                        "grammar": "Test",
                        "pronunciation": "Test"
                    }
                }
            }
        }
        
        with self.assertRaises(ValidationError):
            validate_final_feedback_json(invalid_data)
    
    def test_validate_final_feedback_json_empty_strings(self):
        """Test that empty strings are rejected."""
        from speaking.feedback_schema import ValidationError
        
        invalid_data = {
            "perPart": {
                "1": {
                    "feedback": {
                        "fluency": "   ",  # Only whitespace
                        "vocab": "Test",
                        "grammar": "Test",
                        "pronunciation": "Test"
                    }
                }
            },
            "runFeedback": {
                "overallComment": "Test"
            }
        }
        
        with self.assertRaises(ValidationError):
            validate_final_feedback_json(invalid_data)

