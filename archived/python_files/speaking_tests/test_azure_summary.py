"""
Tests for Azure summary schema and band mapping (Azure Phase AZ-1).

These tests cover:
- Azure summary validation (validate_azure_summary)
- Score to band mapping functions (0-100 → IELTS bands)
- Overall band computation
- build_azure_summary_from_mock helper

These tests do NOT call any external API - they are pure Python unit tests.
"""

from django.test import TestCase
from speaking.azure_summary import (
    validate_azure_summary,
    build_azure_summary_from_mock,
    AZURE_SUMMARY_EXAMPLE
)
from speaking.azure_band_mapping import (
    map_score_to_band_pronunciation,
    map_score_to_band_fluency,
    map_score_to_band_vocab,
    map_score_to_band_grammar,
    compute_overall_ielts_band,
    map_azure_scores_to_ielts_bands
)


class AzureSummaryValidationTests(TestCase):
    """Tests for validate_azure_summary function."""
    
    def test_validate_azure_summary_happy_path(self):
        """Test validation with a complete, valid summary."""
        summary = {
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
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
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
                "duration_seconds": 45.2
            }
        }
        
        # Should not raise
        result = validate_azure_summary(summary)
        self.assertEqual(result, summary)
    
    def test_validate_azure_summary_missing_transcript(self):
        """Test validation fails when transcript is missing."""
        summary = {
            "overall_scores": {},
            "ielts_bands": {},
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("transcript", str(cm.exception))
    
    def test_validate_azure_summary_empty_transcript(self):
        """Test validation fails when transcript is empty."""
        summary = {
            "transcript": "",
            "overall_scores": {},
            "ielts_bands": {},
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("non-empty string", str(cm.exception))
    
    def test_validate_azure_summary_invalid_scores(self):
        """Test validation fails when scores are out of range."""
        summary = {
            "transcript": "Test transcript",
            "overall_scores": {
                "pronunciation": 150,  # Invalid: > 100
                "accuracy": 80,
                "fluency": 70,
                "prosody": 72,
                "vocabulary": 78,
                "grammar": 75,
                "topic": 80
            },
            "ielts_bands": {
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("between 0 and 100", str(cm.exception))
    
    def test_validate_azure_summary_missing_score_key(self):
        """Test validation fails when a required score key is missing."""
        summary = {
            "transcript": "Test transcript",
            "overall_scores": {
                "pronunciation": 75,
                # Missing "accuracy"
                "fluency": 70,
                "prosody": 72,
                "vocabulary": 78,
                "grammar": 75,
                "topic": 80
            },
            "ielts_bands": {
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("accuracy", str(cm.exception))
    
    def test_validate_azure_summary_invalid_bands(self):
        """Test validation fails when bands are out of range."""
        summary = {
            "transcript": "Test transcript",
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
                "fluency_coherence": 10.0,  # Invalid: > 9.0
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("between 0.0 and 9.0", str(cm.exception))
    
    def test_validate_azure_summary_invalid_problem_word_issue(self):
        """Test validation fails when problem word has invalid issue type."""
        summary = {
            "transcript": "Test transcript",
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
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [
                {
                    "word": "test",
                    "issue": "invalid_issue_type",  # Invalid
                    "accuracy": 0.65
                }
            ],
            "meta": {"question": "Test", "duration_seconds": 10.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("issue", str(cm.exception))
    
    def test_validate_azure_summary_missing_meta(self):
        """Test validation fails when meta is missing."""
        summary = {
            "transcript": "Test transcript",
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
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [],
            # Missing "meta"
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn("meta", str(cm.exception))
    
    def test_validate_azure_summary_negative_duration(self):
        """Test validation fails when duration_seconds is negative."""
        summary = {
            "transcript": "Test transcript",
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
                "fluency_coherence": 6.0,
                "lexical_resource": 6.5,
                "grammatical_range_accuracy": 6.0,
                "pronunciation": 6.5,
                "overall": 6.0
            },
            "problem_words": [],
            "meta": {"question": "Test", "duration_seconds": -5.0}
        }
        
        with self.assertRaises(ValueError) as cm:
            validate_azure_summary(summary)
        self.assertIn(">= 0", str(cm.exception))
    
    def test_build_azure_summary_from_mock(self):
        """Test build_azure_summary_from_mock helper function."""
        transcript = "I read a book recently."
        overall_scores = {
            "pronunciation": 75,
            "accuracy": 80,
            "fluency": 70,
            "prosody": 72,
            "vocabulary": 78,
            "grammar": 75,
            "topic": 80
        }
        problem_words = [
            {
                "word": "book",
                "issue": "mispronunciation",
                "accuracy": 0.65,
                "confidence": 0.85
            }
        ]
        question = "Describe a book you have read recently."
        duration_seconds = 45.2
        
        # Test with auto-computed bands
        summary = build_azure_summary_from_mock(
            transcript=transcript,
            overall_scores=overall_scores,
            problem_words=problem_words,
            question=question,
            duration_seconds=duration_seconds
        )
        
        self.assertEqual(summary["transcript"], transcript)
        self.assertEqual(summary["overall_scores"], overall_scores)
        self.assertEqual(summary["problem_words"], problem_words)
        self.assertEqual(summary["meta"]["question"], question)
        self.assertEqual(summary["meta"]["duration_seconds"], duration_seconds)
        # Verify bands were computed
        self.assertIn("ielts_bands", summary)
        self.assertIn("overall", summary["ielts_bands"])
        
        # Test with pre-computed bands
        ielts_bands = {
            "fluency_coherence": 6.0,
            "lexical_resource": 6.5,
            "grammatical_range_accuracy": 6.0,
            "pronunciation": 6.5,
            "overall": 6.0
        }
        
        summary2 = build_azure_summary_from_mock(
            transcript=transcript,
            overall_scores=overall_scores,
            problem_words=problem_words,
            question=question,
            duration_seconds=duration_seconds,
            ielts_bands=ielts_bands
        )
        
        self.assertEqual(summary2["ielts_bands"], ielts_bands)


class AzureBandMappingTests(TestCase):
    """Tests for score to band mapping functions."""
    
    def test_map_score_to_band_pronunciation_range(self):
        """Test pronunciation mapping with edge values."""
        # Test edge cases
        # Note: 0-39 maps to 4.0 (minimum IELTS band, not 0.0)
        self.assertEqual(map_score_to_band_pronunciation(0), 4.0)
        self.assertEqual(map_score_to_band_pronunciation(39), 4.0)
        self.assertEqual(map_score_to_band_pronunciation(40), 5.0)
        self.assertEqual(map_score_to_band_pronunciation(49), 5.0)
        self.assertEqual(map_score_to_band_pronunciation(50), 5.5)
        self.assertEqual(map_score_to_band_pronunciation(59), 5.5)
        self.assertEqual(map_score_to_band_pronunciation(60), 6.0)
        self.assertEqual(map_score_to_band_pronunciation(69), 6.0)
        self.assertEqual(map_score_to_band_pronunciation(70), 7.0)
        self.assertEqual(map_score_to_band_pronunciation(79), 7.0)
        self.assertEqual(map_score_to_band_pronunciation(80), 7.5)
        self.assertEqual(map_score_to_band_pronunciation(89), 7.5)
        self.assertEqual(map_score_to_band_pronunciation(90), 8.5)
        self.assertEqual(map_score_to_band_pronunciation(94), 8.5)
        self.assertEqual(map_score_to_band_pronunciation(95), 9.0)
        self.assertEqual(map_score_to_band_pronunciation(100), 9.0)
        
        # Test negative (should clamp to 0.0)
        self.assertEqual(map_score_to_band_pronunciation(-10), 0.0)
    
    def test_map_score_to_band_fluency_range(self):
        """Test fluency mapping uses same logic as pronunciation."""
        self.assertEqual(map_score_to_band_fluency(39), 4.0)
        self.assertEqual(map_score_to_band_fluency(50), 5.5)
        self.assertEqual(map_score_to_band_fluency(70), 7.0)
        self.assertEqual(map_score_to_band_fluency(95), 9.0)
    
    def test_map_score_to_band_vocab_range(self):
        """Test vocabulary mapping uses same logic as pronunciation."""
        self.assertEqual(map_score_to_band_vocab(39), 4.0)
        self.assertEqual(map_score_to_band_vocab(50), 5.5)
        self.assertEqual(map_score_to_band_vocab(70), 7.0)
        self.assertEqual(map_score_to_band_vocab(95), 9.0)
    
    def test_map_score_to_band_grammar_range(self):
        """Test grammar mapping uses same logic as pronunciation."""
        self.assertEqual(map_score_to_band_grammar(39), 4.0)
        self.assertEqual(map_score_to_band_grammar(50), 5.5)
        self.assertEqual(map_score_to_band_grammar(70), 7.0)
        self.assertEqual(map_score_to_band_grammar(95), 9.0)
    
    def test_compute_overall_ielts_band_rounding(self):
        """Test overall band computation with rounding."""
        # [6.0, 6.5, 6.0, 6.0] → (6.0 + 6.5 + 6.0 + 6.0) / 4 = 6.125 → 6.0
        result = compute_overall_ielts_band(6.0, 6.5, 6.0, 6.0)
        self.assertEqual(result, 6.0)
        
        # [6.5, 6.5, 6.5, 6.5] → 6.5
        result = compute_overall_ielts_band(6.5, 6.5, 6.5, 6.5)
        self.assertEqual(result, 6.5)
        
        # [6.0, 6.5, 6.5, 6.0] → (6.0 + 6.5 + 6.5 + 6.0) / 4 = 6.25 → 6.0 (rounds down)
        result = compute_overall_ielts_band(6.0, 6.5, 6.5, 6.0)
        self.assertEqual(result, 6.0)
        
        # [7.0, 7.0, 6.5, 7.0] → 6.875 → 7.0
        result = compute_overall_ielts_band(7.0, 7.0, 6.5, 7.0)
        self.assertEqual(result, 7.0)
        
        # Edge case: all 9.0
        result = compute_overall_ielts_band(9.0, 9.0, 9.0, 9.0)
        self.assertEqual(result, 9.0)
        
        # Edge case: all 0.0
        result = compute_overall_ielts_band(0.0, 0.0, 0.0, 0.0)
        self.assertEqual(result, 0.0)
    
    def test_map_azure_scores_to_ielts_bands(self):
        """Test the convenience function that maps all scores."""
        overall_scores = {
            "pronunciation": 75,  # → 7.0 (70-79 range)
            "accuracy": 80,  # Not used in mapping
            "fluency": 70,  # → 7.0 (70-79 range)
            "prosody": 72,  # Not used in mapping
            "vocabulary": 78,  # → 7.0 (70-79 range, not 7.5)
            "grammar": 75,  # → 7.0 (70-79 range)
            "topic": 80  # Not used in mapping
        }
        
        bands = map_azure_scores_to_ielts_bands(overall_scores)
        
        self.assertEqual(bands["fluency_coherence"], 7.0)  # From fluency=70
        self.assertEqual(bands["lexical_resource"], 7.0)  # From vocabulary=78 (70-79 → 7.0)
        self.assertEqual(bands["grammatical_range_accuracy"], 7.0)  # From grammar=75
        self.assertEqual(bands["pronunciation"], 7.0)  # From pronunciation=75
        # Overall: (7.0 + 7.0 + 7.0 + 7.0) / 4 = 7.0
        self.assertEqual(bands["overall"], 7.0)
    
    def test_map_azure_scores_to_ielts_bands_missing_keys(self):
        """Test mapping handles missing score keys gracefully."""
        overall_scores = {
            "pronunciation": 75,
            "fluency": 70,
            # Missing vocabulary and grammar
        }
        
        bands = map_azure_scores_to_ielts_bands(overall_scores)
        
        # Missing keys should default to 0
        self.assertEqual(bands["lexical_resource"], 4.0)  # vocabulary=0 → 4.0
        self.assertEqual(bands["grammatical_range_accuracy"], 4.0)  # grammar=0 → 4.0

