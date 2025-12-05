"""
Evaluation schema and tag vocabularies for IELTS Speaking scoring.

This module defines:
- Tag vocabularies for each IELTS criterion
- Schema for eval_json structure
- Validation functions for eval_json
"""

from typing import Dict, List, Any
from dataclasses import dataclass


# Tag vocabularies for each IELTS Speaking criterion

FLUENCY_TAGS = [
    "short_answers",
    "long_pauses",
    "frequent_fillers",
    "repetition",
    "self_correction",
    "slow_rate",
    "uneven_rhythm",
]

GRAMMAR_TAGS = [
    "tense_consistency",
    "subject_verb_agreement",
    "article_usage",
    "preposition_errors",
    "sentence_fragments",
    "run_on_sentences",
]

VOCAB_TAGS = [
    "limited_range",
    "repetition_of_simple_words",
    "incorrect_word_choice",
    "weak_paraphrasing",
    "limited_linking_phrases",
    "topic_specific_vocab_missing",
]

PRONUNCIATION_TAGS = [
    "word_stress",
    "sentence_stress",
    "intonation",
    "consonant_sounds",
    "vowel_sounds",
    "connected_speech",
]

# Map criterion names to their tag vocabularies
TAG_VOCABULARIES = {
    "fluency": FLUENCY_TAGS,
    "vocab": VOCAB_TAGS,
    "grammar": GRAMMAR_TAGS,
    "pronunciation": PRONUNCIATION_TAGS,
}


class ValidationError(Exception):
    """Custom exception for eval_json validation errors."""
    pass


def validate_band(value: float, field_name: str = "band") -> None:
    """
    Validate that a band score is in the valid range (0.0-9.0).
    
    Args:
        value: Band score to validate
        field_name: Name of the field for error messages
    
    Raises:
        ValidationError: If value is outside 0.0-9.0 range
    """
    if not isinstance(value, (int, float)):
        raise ValidationError(f"{field_name} must be a number, got {type(value).__name__}")
    if value < 0.0 or value > 9.0:
        raise ValidationError(f"{field_name} must be between 0.0 and 9.0, got {value}")


def validate_tags(tags: List[str], criterion: str) -> None:
    """
    Validate that issue tags are from the allowed vocabulary.
    
    Args:
        tags: List of tag strings
        criterion: Criterion name (fluency, vocab, grammar, pronunciation)
    
    Raises:
        ValidationError: If any tag is not in the allowed vocabulary
    """
    if not isinstance(tags, list):
        raise ValidationError(f"issues must be a list, got {type(tags).__name__}")
    
    allowed_tags = TAG_VOCABULARIES.get(criterion, [])
    if not allowed_tags:
        raise ValidationError(f"Unknown criterion: {criterion}")
    
    for tag in tags:
        if not isinstance(tag, str):
            raise ValidationError(f"All tags must be strings, got {type(tag).__name__}: {tag}")
        if tag not in allowed_tags:
            raise ValidationError(
                f"Invalid tag '{tag}' for criterion '{criterion}'. "
                f"Allowed tags: {allowed_tags}"
            )


def validate_criterion_block(criterion_data: Dict[str, Any], criterion_name: str) -> None:
    """
    Validate a single criterion block (fluency, vocab, grammar, or pronunciation).
    
    Args:
        criterion_data: Dict with 'band' and 'issues' keys
        criterion_name: Name of the criterion
    
    Raises:
        ValidationError: If structure is invalid
    """
    if not isinstance(criterion_data, dict):
        raise ValidationError(f"{criterion_name} must be a dict, got {type(criterion_data).__name__}")
    
    if "band" not in criterion_data:
        raise ValidationError(f"{criterion_name} missing 'band' field")
    
    if "issues" not in criterion_data:
        raise ValidationError(f"{criterion_name} missing 'issues' field")
    
    validate_band(criterion_data["band"], f"{criterion_name}.band")
    validate_tags(criterion_data["issues"], criterion_name)


def validate_eval_json(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate that eval_json has the expected shape and that issue tags
    are from the allowed vocabularies.
    
    Expected structure for a single part:
    {
        "overall_band": float,
        "fluency": { "band": float, "issues": [str, ...] },
        "vocab":   { "band": float, "issues": [str, ...] },
        "grammar": { "band": float, "issues": [str, ...] },
        "pronunciation": { "band": float, "issues": [str, ...] }
    }
    
    Or for multiple parts:
    {
        "overall_band": float,
        "parts": {
            "1": { "fluency": {...}, "vocab": {...}, ... },
            "2": { ... },
            ...
        }
    }
    
    Args:
        data: Dictionary to validate
    
    Returns:
        The validated (and potentially cleaned) dict
    
    Raises:
        ValidationError: If validation fails
    """
    if not isinstance(data, dict):
        raise ValidationError(f"eval_json must be a dict, got {type(data).__name__}")
    
    # Validate overall_band
    if "overall_band" not in data:
        raise ValidationError("eval_json missing 'overall_band' field")
    validate_band(data["overall_band"], "overall_band")
    
    # Check if this is a single-part or multi-part structure
    if "parts" in data:
        # Multi-part structure
        if not isinstance(data["parts"], dict):
            raise ValidationError("'parts' must be a dict")
        
        for part_key, part_data in data["parts"].items():
            if not isinstance(part_data, dict):
                raise ValidationError(f"parts['{part_key}'] must be a dict")
            
            # Validate all 4 criteria for this part
            for criterion in ["fluency", "vocab", "grammar", "pronunciation"]:
                if criterion not in part_data:
                    raise ValidationError(f"parts['{part_key}'] missing '{criterion}' field")
                validate_criterion_block(part_data[criterion], f"parts['{part_key}'].{criterion}")
    else:
        # Single-part structure (for one PartAttempt)
        for criterion in ["fluency", "vocab", "grammar", "pronunciation"]:
            if criterion not in data:
                raise ValidationError(f"eval_json missing '{criterion}' field")
            validate_criterion_block(data[criterion], criterion)
    
    return data

