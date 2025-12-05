"""
Azure Pronunciation Assessment summary schema and validation.

This module defines the structure for storing Azure Pronunciation Assessment results
in EvaluationResult.eval_json (replacing the old GPT-based scoring structure).

For Azure-based scoring, eval_json stores:
- transcript: The transcribed text from Azure
- overall_scores: 0-100 scores for pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic
- ielts_bands: Mapped IELTS band scores (0.0-9.0) for the 4 criteria + overall
- problem_words: List of words with pronunciation/accuracy issues
- meta: Metadata including question text, duration, and question_index (0-based, for Part 1 and 3 with multiple questions)

This is a PER-PART summary (one per PartAttempt).
"""

from typing import Dict, List, Any, Optional


# Example Azure summary structure
AZURE_SUMMARY_EXAMPLE = {
    "transcript": "I recently read The Great Gatsby. It was a very interesting book.",
    "overall_scores": {
        "pronunciation": 75,   # 0-100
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
        },
        {
            "word": "interesting",
            "issue": "unexpected_break_before",
            "accuracy": 0.70,
            "confidence": 0.90
        }
    ],
    "meta": {
        "question": "Describe a book you have read recently.",
        "duration_seconds": 45.2,
        "question_index": 0  # Index of the question within the part (0-based, for Part 1 and 3 with multiple questions)
    }
}


def validate_azure_summary(data: dict) -> dict:
    """
    Validate that `data` has the expected Azure summary shape.

    Checks:
    - transcript: non-empty string.
    - overall_scores: all keys present, 0-100 numbers.
    - ielts_bands: all 4 criteria + overall, values between 0.0 and 9.0.
    - problem_words: list of dicts with required keys; fields optional but well-typed.
    - meta: contains question (string) and duration_seconds (number >= 0).

    Args:
        data: Dictionary to validate

    Returns:
        Cleaned/validated dict

    Raises:
        ValueError: If validation fails
    """
    if not isinstance(data, dict):
        raise ValueError("Azure summary must be a dictionary")
    
    # Validate transcript
    # Allow empty transcript for "no speech" scenarios (will result in 0.0 bands)
    if "transcript" not in data:
        raise ValueError("Azure summary missing 'transcript' field")
    if not isinstance(data["transcript"], str):
        raise ValueError("Azure summary 'transcript' must be a string")
    # Empty transcript is allowed (indicates no speech detected)
    
    # Validate overall_scores
    if "overall_scores" not in data:
        raise ValueError("Azure summary missing 'overall_scores' field")
    
    scores = data["overall_scores"]
    if not isinstance(scores, dict):
        raise ValueError("Azure summary 'overall_scores' must be a dictionary")
    
    required_score_keys = ["pronunciation", "accuracy", "fluency", "prosody", "vocabulary", "grammar", "topic"]
    for key in required_score_keys:
        if key not in scores:
            raise ValueError(f"Azure summary 'overall_scores' missing required key: {key}")
        value = scores[key]
        if not isinstance(value, (int, float)):
            raise ValueError(f"Azure summary 'overall_scores.{key}' must be a number")
        if not (0 <= value <= 100):
            raise ValueError(f"Azure summary 'overall_scores.{key}' must be between 0 and 100, got {value}")
    
    # Validate ielts_bands
    if "ielts_bands" not in data:
        raise ValueError("Azure summary missing 'ielts_bands' field")
    
    bands = data["ielts_bands"]
    if not isinstance(bands, dict):
        raise ValueError("Azure summary 'ielts_bands' must be a dictionary")
    
    required_band_keys = [
        "fluency_coherence",
        "lexical_resource",
        "grammatical_range_accuracy",
        "pronunciation",
        "overall"
    ]
    for key in required_band_keys:
        if key not in bands:
            raise ValueError(f"Azure summary 'ielts_bands' missing required key: {key}")
        value = bands[key]
        if not isinstance(value, (int, float)):
            raise ValueError(f"Azure summary 'ielts_bands.{key}' must be a number")
        if not (0.0 <= value <= 9.0):
            raise ValueError(f"Azure summary 'ielts_bands.{key}' must be between 0.0 and 9.0, got {value}")
    
    # Validate problem_words
    if "problem_words" not in data:
        raise ValueError("Azure summary missing 'problem_words' field")
    
    problem_words = data["problem_words"]
    if not isinstance(problem_words, list):
        raise ValueError("Azure summary 'problem_words' must be a list")
    
    valid_issues = ["mispronunciation", "unexpected_break_before", "missing_break_before", "monotone", "other"]
    for i, word_entry in enumerate(problem_words):
        if not isinstance(word_entry, dict):
            raise ValueError(f"Azure summary 'problem_words[{i}]' must be a dictionary")
        
        if "word" not in word_entry:
            raise ValueError(f"Azure summary 'problem_words[{i}]' missing required key: 'word'")
        if not isinstance(word_entry["word"], str):
            raise ValueError(f"Azure summary 'problem_words[{i}].word' must be a string")
        
        if "issue" in word_entry:
            if word_entry["issue"] not in valid_issues:
                raise ValueError(
                    f"Azure summary 'problem_words[{i}].issue' must be one of {valid_issues}, "
                    f"got '{word_entry['issue']}'"
                )
        
        if "accuracy" in word_entry:
            acc = word_entry["accuracy"]
            if not isinstance(acc, (int, float)):
                raise ValueError(f"Azure summary 'problem_words[{i}].accuracy' must be a number")
            if not (0.0 <= acc <= 1.0):
                raise ValueError(f"Azure summary 'problem_words[{i}].accuracy' must be between 0.0 and 1.0")
        
        if "confidence" in word_entry:
            conf = word_entry["confidence"]
            if not isinstance(conf, (int, float)):
                raise ValueError(f"Azure summary 'problem_words[{i}].confidence' must be a number")
            if not (0.0 <= conf <= 1.0):
                raise ValueError(f"Azure summary 'problem_words[{i}].confidence' must be between 0.0 and 1.0")
    
    # Validate meta
    if "meta" not in data:
        raise ValueError("Azure summary missing 'meta' field")
    
    meta = data["meta"]
    if not isinstance(meta, dict):
        raise ValueError("Azure summary 'meta' must be a dictionary")
    
    if "question" not in meta:
        raise ValueError("Azure summary 'meta' missing required key: 'question'")
    if not isinstance(meta["question"], str):
        raise ValueError("Azure summary 'meta.question' must be a string")
    
    if "duration_seconds" not in meta:
        raise ValueError("Azure summary 'meta' missing required key: 'duration_seconds'")
    duration = meta["duration_seconds"]
    if not isinstance(duration, (int, float)):
        raise ValueError("Azure summary 'meta.duration_seconds' must be a number")
    if duration < 0:
        raise ValueError(f"Azure summary 'meta.duration_seconds' must be >= 0, got {duration}")
    
    # Return validated dict (no changes needed, just validated)
    return data


def build_azure_summary_from_mock(
    transcript: str,
    overall_scores: dict,
    problem_words: list,
    question: str,
    duration_seconds: float,
    ielts_bands: dict | None = None,
    part_number: int = 1,
    question_index: int | None = None
) -> dict:
    """
    Convenience function to build and validate the summary dict.

    This will be used in tests and later by the real Azure adapter.

    Args:
        transcript: The transcribed text
        overall_scores: Dict with pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic (0-100)
        problem_words: List of dicts with word, issue, accuracy, confidence
        question: The IELTS question/cue card text
        duration_seconds: Duration of the audio in seconds
        ielts_bands: Optional pre-computed IELTS bands. If None, will be computed from overall_scores
                     using the mapping functions.
        part_number: Part number (1, 2, or 3)
        question_index: Index of the question within the part (0-based, for Part 1 and 3 with multiple questions)

    Returns:
        Validated Azure summary dict

    Raises:
        ValueError: If validation fails
    """
    # If ielts_bands not provided, compute them from overall_scores
    # Pass transcript and duration for length-based penalties
    if ielts_bands is None:
        from .azure_band_mapping import map_azure_scores_to_ielts_bands
        ielts_bands = map_azure_scores_to_ielts_bands(
            overall_scores,
            transcript=transcript,
            duration_seconds=duration_seconds,
            part_number=part_number
        )
    
    meta = {
        "question": question,
        "duration_seconds": duration_seconds
    }
    
    # Add question_index to meta if provided (for alignment with PartAttempt.question_index)
    if question_index is not None:
        meta["question_index"] = question_index
    
    summary = {
        "transcript": transcript,
        "overall_scores": overall_scores,
        "ielts_bands": ielts_bands,
        "problem_words": problem_words,
        "meta": meta
    }
    
    return validate_azure_summary(summary)


def build_azure_summary_from_scores(
    transcript: str,
    scores: dict,
    question: str,
    duration_seconds: Optional[float],
    problem_words: list,
    part_number: int = 1,
    question_index: int | None = None,
) -> dict:
    """
    Build Azure summary from scores (for LIVE mode).
    
    This is a convenience wrapper around build_azure_summary_from_mock
    that ensures all required fields are present and handles None values.
    
    Args:
        transcript: The transcribed text
        scores: Dict with pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic (0-100 or None)
        question: The IELTS question/cue card text
        duration_seconds: Duration of the audio in seconds (or None)
        problem_words: List of dicts with word, issue, accuracy, confidence
        part_number: Part number (1, 2, or 3)
        question_index: Index of the question within the part (0-based, for Part 1 and 3 with multiple questions)
    
    Returns:
        Validated Azure summary dict
    
    Raises:
        ValueError: If validation fails
    """
    # Ensure all required score keys are present, defaulting None to 0
    required_keys = ["pronunciation", "accuracy", "fluency", "prosody", "vocabulary", "grammar", "topic"]
    overall_scores = {}
    for key in required_keys:
        value = scores.get(key)
        # If None, use 0 as a fallback (will be mapped to lowest band)
        overall_scores[key] = value if value is not None else 0
    
    # Use duration_seconds or default to 0
    duration = duration_seconds if duration_seconds is not None else 0.0
    
    # Build summary using existing helper
    return build_azure_summary_from_mock(
        transcript=transcript,
        overall_scores=overall_scores,
        problem_words=problem_words,
        question=question,
        duration_seconds=duration,
        ielts_bands=None,  # Will be computed from scores
        part_number=part_number,
        question_index=question_index
    )

