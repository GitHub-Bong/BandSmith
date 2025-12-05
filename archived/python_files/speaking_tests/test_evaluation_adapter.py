"""
Tests for evaluation adapter (GPT scoring).

Tests the evaluation adapter functionality including:
- Prompt construction
- LLM client integration
- Validation of eval_json responses
"""

from django.test import TestCase
from speaking.evaluation_adapter import (
    score_part_attempt,
    build_evaluation_prompt,
)
from speaking.evaluation_schema import (
    validate_eval_json,
    ValidationError,
    FLUENCY_TAGS,
    VOCAB_TAGS,
    GRAMMAR_TAGS,
    PRONUNCIATION_TAGS,
)
from speaking.llm_clients import MockEvaluationClient


class EvaluationAdapterTests(TestCase):
    """Tests for evaluation adapter."""
    
    def setUp(self):
        """Set up test data."""
        self.question_text = "Describe a book you have read recently."
        
        self.transcript_json = {
            "segments": [
                {
                    "index": 1,
                    "start": 0.0,
                    "end": 2.5,
                    "text": "Um, I recently read a book called, you know, The Great Gatsby."
                },
                {
                    "index": 2,
                    "start": 2.5,
                    "end": 5.0,
                    "text": "It was, like, really interesting and, um, well-written."
                }
            ],
            "full_transcript_raw": "Um, I recently read a book called, you know, The Great Gatsby. It was, like, really interesting and, um, well-written.",
            "stats": {
                "duration_seconds": 5.0,
                "word_count_total": 18,
                "word_count_proper": 14,
                "words_per_minute": 168.0,
                "filler_count": 4,
                "fillers_breakdown": {
                    "um": 2,
                    "you know": 1,
                    "like": 1
                },
                "pause_longest_seconds": 0.5,
                "pause_over_threshold_count": 0
            }
        }
    
    def test_build_evaluation_prompt(self):
        """Test that evaluation prompt is constructed correctly."""
        prompt = build_evaluation_prompt(
            self.question_text,
            self.transcript_json
        )
        
        # Check prompt contains key elements
        self.assertIn("IELTS Speaking examiner", prompt)
        self.assertIn(self.question_text, prompt)
        self.assertIn(self.transcript_json["full_transcript_raw"], prompt)
        self.assertIn("Duration:", prompt)
        self.assertIn("Words per minute:", prompt)
        self.assertIn("Filler words:", prompt)
        self.assertIn("overall_band", prompt)
        self.assertIn("fluency", prompt)
        self.assertIn("vocab", prompt)
        self.assertIn("grammar", prompt)
        self.assertIn("pronunciation", prompt)
        
        # Check tag vocabularies are included
        for tag in FLUENCY_TAGS[:3]:  # Check first few
            self.assertIn(tag, prompt)
    
    def test_score_part_attempt_happy_path(self):
        """Test score_part_attempt with valid response."""
        # Create a valid mock response
        fake_response = {
            "overall_band": 6.5,
            "fluency": {
                "band": 6.0,
                "issues": ["frequent_fillers", "uneven_rhythm"]
            },
            "vocab": {
                "band": 7.0,
                "issues": []
            },
            "grammar": {
                "band": 6.5,
                "issues": ["tense_consistency"]
            },
            "pronunciation": {
                "band": 6.5,
                "issues": ["word_stress"]
            }
        }
        
        client = MockEvaluationClient(fake_response)
        
        result = score_part_attempt(
            question_text=self.question_text,
            transcript_json=self.transcript_json,
            client=client,
        )
        
        # Verify result matches expected structure
        self.assertEqual(result["overall_band"], 6.5)
        self.assertEqual(result["fluency"]["band"], 6.0)
        self.assertIn("frequent_fillers", result["fluency"]["issues"])
        self.assertEqual(result["vocab"]["band"], 7.0)
        self.assertEqual(len(result["vocab"]["issues"]), 0)
        
        # Verify prompt was stored
        self.assertIsNotNone(client.last_prompt)
        self.assertIn(self.question_text, client.last_prompt)
    
    def test_score_part_attempt_invalid_tags_raises(self):
        """Test that invalid tags raise ValidationError."""
        # Create response with invalid tag
        fake_response = {
            "overall_band": 6.5,
            "fluency": {
                "band": 6.0,
                "issues": ["made_up_tag", "frequent_fillers"]  # Invalid tag
            },
            "vocab": {
                "band": 7.0,
                "issues": []
            },
            "grammar": {
                "band": 6.5,
                "issues": []
            },
            "pronunciation": {
                "band": 6.5,
                "issues": []
            }
        }
        
        client = MockEvaluationClient(fake_response)
        
        with self.assertRaises(ValidationError) as cm:
            score_part_attempt(
                question_text=self.question_text,
                transcript_json=self.transcript_json,
                client=client,
            )
        
        self.assertIn("Invalid tag", str(cm.exception))
        self.assertIn("made_up_tag", str(cm.exception))
    
    def test_score_part_attempt_invalid_band_range(self):
        """Test that band scores outside 0-9 range raise ValidationError."""
        fake_response = {
            "overall_band": 10.0,  # Invalid
            "fluency": {
                "band": 6.0,
                "issues": []
            },
            "vocab": {
                "band": 7.0,
                "issues": []
            },
            "grammar": {
                "band": 6.5,
                "issues": []
            },
            "pronunciation": {
                "band": 6.5,
                "issues": []
            }
        }
        
        client = MockEvaluationClient(fake_response)
        
        with self.assertRaises(ValidationError) as cm:
            score_part_attempt(
                question_text=self.question_text,
                transcript_json=self.transcript_json,
                client=client,
            )
        
        self.assertIn("must be between 0.0 and 9.0", str(cm.exception))
    
    def test_score_part_attempt_missing_criterion(self):
        """Test that missing criteria raise ValidationError."""
        fake_response = {
            "overall_band": 6.5,
            "fluency": {
                "band": 6.0,
                "issues": []
            },
            # Missing vocab, grammar, pronunciation
        }
        
        client = MockEvaluationClient(fake_response)
        
        with self.assertRaises(ValidationError) as cm:
            score_part_attempt(
                question_text=self.question_text,
                transcript_json=self.transcript_json,
                client=client,
            )
        
        self.assertIn("missing", str(cm.exception).lower())
    
    def test_validate_eval_json_valid(self):
        """Test validate_eval_json with valid data."""
        valid_data = {
            "overall_band": 7.5,
            "fluency": {
                "band": 7.0,
                "issues": ["frequent_fillers"]
            },
            "vocab": {
                "band": 8.0,
                "issues": []
            },
            "grammar": {
                "band": 7.5,
                "issues": ["tense_consistency"]
            },
            "pronunciation": {
                "band": 7.0,
                "issues": ["word_stress", "intonation"]
            }
        }
        
        result = validate_eval_json(valid_data)
        self.assertEqual(result, valid_data)
    
    def test_validate_eval_json_invalid_tags(self):
        """Test validate_eval_json rejects invalid tags."""
        invalid_data = {
            "overall_band": 6.5,
            "fluency": {
                "band": 6.0,
                "issues": ["invalid_tag"]
            },
            "vocab": {
                "band": 7.0,
                "issues": []
            },
            "grammar": {
                "band": 6.5,
                "issues": []
            },
            "pronunciation": {
                "band": 6.5,
                "issues": []
            }
        }
        
        with self.assertRaises(ValidationError):
            validate_eval_json(invalid_data)

