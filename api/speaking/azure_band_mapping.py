"""
Azure Pronunciation Assessment score to IELTS band mapping.

This module provides functions to map Azure's 0-100 scores to IELTS band scores (0.0-9.0).

The mapping ranges are based on the new scoring specification (section 5.3).
All mappings use consistent logic with clear thresholds.
"""

from typing import Optional


def map_score_to_band_pronunciation(score: float) -> float:
    """
    Map Azure pronunciation score (0-100) to IELTS pronunciation band (0.0-9.0).

    Mapping aligned with IELTS band descriptors:
    - 0      → 0.0 (No attempt / no speech detected)
    - 1-9    → 1.0 (Essentially no communication possible)
    - 10-19  → 2.0 (Only isolated words or memorized utterances)
    - 20-29  → 3.0 (Extremely limited communication)
    - 30-39  → 4.0 (Basic communication with frequent breakdowns)
    - 40-49  → 5.0
    - 50-59  → 5.5
    - 60-69  → 6.0
    - 70-79  → 7.0
    - 80-89  → 7.5
    - 90-94  → 8.5
    - 95-100 → 9.0

    Args:
        score: Azure pronunciation score (0-100)

    Returns:
        IELTS pronunciation band (0.0-9.0), rounded to nearest 0.5
    """
    if score < 0:
        return 0.0
    if score == 0:
        return 0.0  # No speech detected
    if score < 10:
        return 1.0  # Essentially no communication
    if score < 20:
        return 2.0  # Only isolated words
    if score < 30:
        return 3.0  # Extremely limited
    if score < 40:
        return 4.0  # Basic communication
    if score < 50:
        return 5.0
    if score < 60:
        return 5.5
    if score < 70:
        return 6.0
    if score < 80:
        return 7.0
    if score < 90:
        return 7.5
    if score < 95:
        return 8.5
    return 9.0


def map_score_to_band_fluency(score: float) -> float:
    """
    Map Azure fluency score (0-100) to IELTS fluency & coherence band (0.0-9.0).

    Uses the same mapping as pronunciation for consistency, aligned with IELTS descriptors.

    Args:
        score: Azure fluency score (0-100)

    Returns:
        IELTS fluency & coherence band (0.0-9.0)
    """
    if score < 0:
        return 0.0
    if score == 0:
        return 0.0  # No speech detected
    if score < 10:
        return 1.0  # Essentially no communication
    if score < 20:
        return 2.0  # Only isolated words
    if score < 30:
        return 3.0  # Extremely limited
    if score < 40:
        return 4.0  # Basic communication
    if score < 50:
        return 5.0
    if score < 60:
        return 5.5
    if score < 70:
        return 6.0
    if score < 80:
        return 7.0
    if score < 90:
        return 7.5
    if score < 95:
        return 8.5
    return 9.0


def map_score_to_band_vocab(score: float) -> float:
    """
    Map Azure vocabulary score (0-100) to IELTS lexical resource band (0.0-9.0).

    Uses the same mapping as pronunciation for consistency, aligned with IELTS descriptors.

    Args:
        score: Azure vocabulary score (0-100)

    Returns:
        IELTS lexical resource band (0.0-9.0)
    """
    if score < 0:
        return 0.0
    if score == 0:
        return 0.0  # No speech detected
    if score < 10:
        return 1.0  # Essentially no communication
    if score < 20:
        return 2.0  # Only isolated words
    if score < 30:
        return 3.0  # Extremely limited
    if score < 40:
        return 4.0  # Basic communication
    if score < 50:
        return 5.0
    if score < 60:
        return 5.5
    if score < 70:
        return 6.0
    if score < 80:
        return 7.0
    if score < 90:
        return 7.5
    if score < 95:
        return 8.5
    return 9.0


def map_score_to_band_grammar(score: float) -> float:
    """
    Map Azure grammar score (0-100) to IELTS grammatical range & accuracy band (0.0-9.0).

    Uses the same mapping as pronunciation for consistency, aligned with IELTS descriptors.

    Args:
        score: Azure grammar score (0-100)

    Returns:
        IELTS grammatical range & accuracy band (0.0-9.0)
    """
    if score < 0:
        return 0.0
    if score == 0:
        return 0.0  # No speech detected
    if score < 10:
        return 1.0  # Essentially no communication
    if score < 20:
        return 2.0  # Only isolated words
    if score < 30:
        return 3.0  # Extremely limited
    if score < 40:
        return 4.0  # Basic communication
    if score < 50:
        return 5.0
    if score < 60:
        return 5.5
    if score < 70:
        return 6.0
    if score < 80:
        return 7.0
    if score < 90:
        return 7.5
    if score < 95:
        return 8.5
    return 9.0


def compute_overall_ielts_band(
    fluency_coherence: float,
    lexical_resource: float,
    grammatical_range_accuracy: float,
    pronunciation: float
) -> float:
    """
    Compute overall IELTS band from the four criteria bands.

    Uses simple average rounded to the nearest 0.5.

    Examples:
        [6.0, 6.5, 6.0, 6.0] → (6.0 + 6.5 + 6.0 + 6.0) / 4 = 6.125 → 6.0
        [6.5, 6.5, 6.5, 6.5] → 6.5
        [6.0, 6.5, 6.5, 6.0] → 6.25 → 6.5

    Args:
        fluency_coherence: IELTS fluency & coherence band (0.0-9.0)
        lexical_resource: IELTS lexical resource band (0.0-9.0)
        grammatical_range_accuracy: IELTS grammatical range & accuracy band (0.0-9.0)
        pronunciation: IELTS pronunciation band (0.0-9.0)

    Returns:
        Overall IELTS band (0.0-9.0), rounded to nearest 0.5
    """
    average = (fluency_coherence + lexical_resource + grammatical_range_accuracy + pronunciation) / 4.0
    
    # Round to nearest 0.5
    # Multiply by 2, round, then divide by 2
    rounded = round(average * 2) / 2.0
    
    # Clamp to valid IELTS range
    return max(0.0, min(9.0, rounded))


def compute_pronunciation_band_with_metrics(
    pronunciation_score: float,
    accuracy_score: float | None,
    prosody_score: float | None
) -> float:
    """
    Compute pronunciation band using multiple Azure metrics.
    
    Uses weighted combination:
    - pronunciation_score: 70% weight (primary metric)
    - accuracy_score: 20% weight (pronunciation accuracy affects intelligibility)
    - prosody_score: 10% weight (rhythm, stress, intonation - naturalness)
    
    Args:
        pronunciation_score: Primary pronunciation score (0-100)
        accuracy_score: Optional accuracy score (0-100)
        prosody_score: Optional prosody score (0-100)
    
    Returns:
        IELTS pronunciation band (0.0-9.0), rounded to nearest 0.5
    """
    # Base pronunciation band
    base_band = map_score_to_band_pronunciation(pronunciation_score)
    
    # If we have additional metrics, refine the band
    if accuracy_score is not None and prosody_score is not None:
        accuracy_band = map_score_to_band_pronunciation(accuracy_score)
        prosody_band = map_score_to_band_pronunciation(prosody_score)
        
        # Weighted combination
        refined_band = (base_band * 0.7) + (accuracy_band * 0.2) + (prosody_band * 0.1)
        return round(refined_band * 2) / 2.0  # Round to nearest 0.5
    elif accuracy_score is not None:
        accuracy_band = map_score_to_band_pronunciation(accuracy_score)
        refined_band = (base_band * 0.8) + (accuracy_band * 0.2)
        return round(refined_band * 2) / 2.0
    else:
        return base_band


def compute_grammar_band_with_metrics(
    grammar_score: float,
    accuracy_score: float | None
) -> float:
    """
    Compute grammar band using grammar and accuracy scores.
    
    Uses weighted combination:
    - grammar_score: 80% weight (primary metric)
    - accuracy_score: 20% weight (grammar errors directly affect accuracy)
    
    Args:
        grammar_score: Primary grammar score (0-100)
        accuracy_score: Optional accuracy score (0-100)
    
    Returns:
        IELTS grammatical range & accuracy band (0.0-9.0), rounded to nearest 0.5
    """
    base_band = map_score_to_band_grammar(grammar_score)
    
    if accuracy_score is not None:
        accuracy_band = map_score_to_band_grammar(accuracy_score)
        refined_band = (base_band * 0.8) + (accuracy_band * 0.2)
        return round(refined_band * 2) / 2.0
    else:
        return base_band


def compute_fluency_band_with_metrics(
    fluency_score: float,
    topic_score: float | None
) -> float:
    """
    Compute fluency & coherence band using fluency and topic scores.
    
    Uses weighted combination:
    - fluency_score: 80% weight (primary metric - smoothness, pace, hesitation)
    - topic_score: 20% weight (coherence/relevance to topic affects coherence)
    
    Args:
        fluency_score: Primary fluency score (0-100)
        topic_score: Optional topic relevance score (0-100)
    
    Returns:
        IELTS fluency & coherence band (0.0-9.0), rounded to nearest 0.5
    """
    base_band = map_score_to_band_fluency(fluency_score)
    
    if topic_score is not None and topic_score > 0:
        topic_band = map_score_to_band_fluency(topic_score)
        refined_band = (base_band * 0.8) + (topic_band * 0.2)
        return round(refined_band * 2) / 2.0
    else:
        return base_band


def compute_vocab_band_with_metrics(
    vocabulary_score: float,
    topic_score: float | None
) -> float:
    """
    Compute lexical resource band using vocabulary and topic scores.
    
    Uses weighted combination:
    - vocabulary_score: 85% weight (primary metric - word range, appropriateness)
    - topic_score: 15% weight (topic-specific vocabulary usage shows lexical resource)
    
    Args:
        vocabulary_score: Primary vocabulary score (0-100)
        topic_score: Optional topic relevance score (0-100)
    
    Returns:
        IELTS lexical resource band (0.0-9.0), rounded to nearest 0.5
    """
    base_band = map_score_to_band_vocab(vocabulary_score)
    
    if topic_score is not None and topic_score > 0:
        topic_band = map_score_to_band_vocab(topic_score)
        refined_band = (base_band * 0.85) + (topic_band * 0.15)
        return round(refined_band * 2) / 2.0
    else:
        return base_band


def _detect_no_speech(transcript: str, duration_seconds: float, word_count: int) -> bool:
    """
    Detect if there's essentially no speech in the response.
    
    Criteria for "no speech":
    - Empty or near-empty transcript (0-2 words)
    - Very short duration (< 3 seconds)
    - Both conditions suggest no meaningful speech was produced
    
    Args:
        transcript: Transcript text
        duration_seconds: Duration in seconds
        word_count: Number of words in transcript
    
    Returns:
        True if no speech detected, False otherwise
    """
    # No speech if transcript is empty or has 2 or fewer words
    if word_count <= 2:
        return True
    
    # No speech if duration is less than 3 seconds (too short for meaningful response)
    if duration_seconds < 3.0:
        return True
    
    return False


def map_azure_scores_to_ielts_bands(
    overall_scores: dict,
    transcript: str = "",
    duration_seconds: float = 0.0,
    part_number: int = 1
) -> dict:
    """
    Map all Azure overall_scores to IELTS bands using complex multi-metric calculations.
    
    Uses weighted combinations of related metrics for more accurate band scores.
    Applies length-based penalties for insufficient response length.
    Handles "no speech" scenarios with severe penalties (0.0-1.0 bands).
    See docs/BAND_SCORE_CALCULATION.md for detailed rules.
    
    Args:
        overall_scores: Dict with pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic (0-100)
        transcript: Optional transcript text for length checking (default: empty string, no penalty)
        duration_seconds: Optional duration in seconds for length checking (default: 0.0, no penalty)
        part_number: Part number (1, 2, or 3) for minimum length requirements (default: 1)

    Returns:
        Dict with IELTS bands:
        {
            "fluency_coherence": float,
            "lexical_resource": float,
            "grammatical_range_accuracy": float,
            "pronunciation": float,
            "overall": float
        }
    """
    # Extract scores with defaults
    pronunciation_score = overall_scores.get("pronunciation", 0)
    accuracy_score = overall_scores.get("accuracy")
    fluency_score = overall_scores.get("fluency", 0)
    prosody_score = overall_scores.get("prosody")
    vocabulary_score = overall_scores.get("vocabulary", 0)
    grammar_score = overall_scores.get("grammar", 0)
    topic_score = overall_scores.get("topic")
    
    # Calculate word count
    word_count = len(transcript.split()) if transcript else 0
    
    # Check for "no speech" scenario first
    # If no speech detected, return minimal bands (0.0-1.0) regardless of Azure scores
    if _detect_no_speech(transcript, duration_seconds, word_count):
        # No speech: return minimal bands aligned with IELTS descriptors
        # Band 0.0 = No attempt, Band 1.0 = Essentially no communication
        return {
            "fluency_coherence": 0.0,
            "lexical_resource": 0.0,
            "grammatical_range_accuracy": 0.0,
            "pronunciation": 0.0,
            "overall": 0.0
        }
    
    # Compute bands using multi-metric approach
    pronunciation_band = compute_pronunciation_band_with_metrics(
        pronunciation_score, accuracy_score, prosody_score
    )
    
    grammar_band = compute_grammar_band_with_metrics(
        grammar_score, accuracy_score
    )
    
    fluency_band = compute_fluency_band_with_metrics(
        fluency_score, topic_score
    )
    
    vocab_band = compute_vocab_band_with_metrics(
        vocabulary_score, topic_score
    )
    
    # Apply length-based penalties if transcript/duration provided
    # Minimum requirements by part:
    # Part 1: 30 words or 20 seconds
    # Part 2: 150 words or 90 seconds (1.5 minutes)
    # Part 3: 100 words or 60 seconds (1 minute)
    min_words = {1: 30, 2: 150, 3: 100}.get(part_number, 30)
    min_duration = {1: 20.0, 2: 90.0, 3: 60.0}.get(part_number, 20.0)
    
    # Calculate length penalty factor (0.0 to 1.0)
    # If below minimum, apply penalty. If at or above minimum, no penalty.
    word_ratio = min(1.0, word_count / min_words) if min_words > 0 else 1.0
    duration_ratio = min(1.0, duration_seconds / min_duration) if min_duration > 0 else 1.0
    length_ratio = min(word_ratio, duration_ratio)  # Use the more restrictive one
    
    # Enhanced penalty system for insufficient responses (reduced penalties for Part 2 and 3)
    # Aligned with IELTS band descriptors for limited responses
    # Penalties are less severe for Part 2 and 3 to be more lenient
    is_part2_or_3 = part_number in [2, 3]
    
    if length_ratio == 0:
        # No response at all (should be caught by no_speech check, but handle as fallback)
        length_penalty_fluency = 0.0
        length_penalty_vocab = 0.0
        length_penalty_grammar = 0.0
        length_penalty_pronunciation = 0.0
    elif length_ratio < 0.2:
        # Extremely limited (less than 20% of minimum): Band 1.0-2.0 range
        # Cap all bands at 2.0 maximum (only for Part 1, more lenient for Part 2/3)
        if not is_part2_or_3:
            pronunciation_band = min(pronunciation_band, 2.0)
            grammar_band = min(grammar_band, 2.0)
            fluency_band = min(fluency_band, 2.0)
            vocab_band = min(vocab_band, 2.0)
        length_penalty_fluency = 0.5 if is_part2_or_3 else 0.3  # Reduced penalty for Part 2/3
        length_penalty_vocab = 0.5 if is_part2_or_3 else 0.3
        length_penalty_grammar = 0.5 if is_part2_or_3 else 0.3
        length_penalty_pronunciation = 0.7 if is_part2_or_3 else 0.5
    elif length_ratio < 0.4:
        # Very limited (20-40% of minimum): Band 2.0-3.0 range
        if not is_part2_or_3:
            pronunciation_band = min(pronunciation_band, 3.0)
            grammar_band = min(grammar_band, 3.0)
            fluency_band = min(fluency_band, 3.0)
            vocab_band = min(vocab_band, 3.0)
        length_penalty_fluency = 0.7 if is_part2_or_3 else 0.5  # Reduced penalty for Part 2/3
        length_penalty_vocab = 0.7 if is_part2_or_3 else 0.5
        length_penalty_grammar = 0.7 if is_part2_or_3 else 0.5
        length_penalty_pronunciation = 0.85 if is_part2_or_3 else 0.7
    elif length_ratio < 0.5:
        # Limited (40-50% of minimum): Band 3.0-4.0 range
        if not is_part2_or_3:
            pronunciation_band = min(pronunciation_band, 4.0)
            grammar_band = min(grammar_band, 4.0)
            fluency_band = min(fluency_band, 4.0)
            vocab_band = min(vocab_band, 4.0)
        length_penalty_fluency = 0.8 if is_part2_or_3 else 0.6  # Reduced penalty for Part 2/3
        length_penalty_vocab = 0.8 if is_part2_or_3 else 0.6
        length_penalty_grammar = 0.8 if is_part2_or_3 else 0.6
        length_penalty_pronunciation = 0.9 if is_part2_or_3 else 0.8
    elif length_ratio < 0.8:
        # Moderately short (50-80% of minimum): Moderate penalty
        length_penalty_fluency = 0.85 if is_part2_or_3 else 0.75  # Reduced penalty for Part 2/3
        length_penalty_vocab = 0.85 if is_part2_or_3 else 0.75
        length_penalty_grammar = 0.85 if is_part2_or_3 else 0.75
        length_penalty_pronunciation = 0.95 if is_part2_or_3 else 0.9
    else:
        # Adequate length (80%+ of minimum): no penalty
        length_penalty_fluency = 1.0
        length_penalty_vocab = 1.0
        length_penalty_grammar = 1.0
        length_penalty_pronunciation = 1.0
    
    # Apply penalties (clamp to valid range)
    pronunciation_band = max(0.0, min(9.0, pronunciation_band * length_penalty_pronunciation))
    grammar_band = max(0.0, min(9.0, grammar_band * length_penalty_grammar))
    fluency_band = max(0.0, min(9.0, fluency_band * length_penalty_fluency))
    vocab_band = max(0.0, min(9.0, vocab_band * length_penalty_vocab))
    
    # Apply IELTS rubric-based adjustments based on transcript analysis
    # This refines bands to better match official IELTS band descriptors
    if transcript and word_count >= 10:
        try:
            from .ielts_rubric_analysis import apply_rubric_adjustments
            
            initial_bands = {
                "fluency_coherence": fluency_band,
                "lexical_resource": vocab_band,
                "grammatical_range_accuracy": grammar_band,
                "pronunciation": pronunciation_band,
            }
            
            adjusted_bands = apply_rubric_adjustments(
                initial_bands,
                transcript,
                word_count
            )
            
            fluency_band = adjusted_bands["fluency_coherence"]
            vocab_band = adjusted_bands["lexical_resource"]
            grammar_band = adjusted_bands["grammatical_range_accuracy"]
            pronunciation_band = adjusted_bands["pronunciation"]
        except Exception as e:
            # If rubric analysis fails, continue with original bands
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Rubric analysis failed, using original bands: {e}")
    
    # Compute overall band
    overall_band = compute_overall_ielts_band(
        fluency_band,
        vocab_band,
        grammar_band,
        pronunciation_band
    )
    
    return {
        "fluency_coherence": round(fluency_band * 2) / 2.0,
        "lexical_resource": round(vocab_band * 2) / 2.0,
        "grammatical_range_accuracy": round(grammar_band * 2) / 2.0,
        "pronunciation": round(pronunciation_band * 2) / 2.0,
        "overall": overall_band
    }

