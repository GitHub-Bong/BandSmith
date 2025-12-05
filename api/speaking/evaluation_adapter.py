"""
Evaluation adapter for GPT-based IELTS Speaking scoring.

This module provides the interface for scoring PartAttempts using LLM clients.
It constructs prompts, calls the LLM, and validates the response.
"""

import logging
from typing import Dict, Protocol, Optional

from .evaluation_schema import (
    validate_eval_json,
    FLUENCY_TAGS,
    GRAMMAR_TAGS,
    VOCAB_TAGS,
    PRONUNCIATION_TAGS,
)

logger = logging.getLogger(__name__)


class EvaluationLLMClient(Protocol):
    """
    Protocol/interface for LLM clients used in evaluation.
    
    Implementations should provide a score() method that takes a prompt
    and returns a parsed JSON dict matching the eval_json schema.
    """
    
    def score(self, prompt: str) -> Dict:
        """
        Given a prompt, return a parsed JSON dict with the expected scoring schema.
        
        Args:
            prompt: The evaluation prompt string
        
        Returns:
            Dictionary matching the eval_json schema
        """
        ...


def build_evaluation_prompt(
    question_text: str,
    transcript_json: Dict,
    band_examples: Optional[Dict] = None,
) -> str:
    """
    Build a detailed IELTS-style evaluation prompt for the LLM.
    
    Args:
        question_text: The IELTS question/cue card text
        transcript_json: Transcript data with full_transcript_raw and stats
        band_examples: Optional dict with band score examples
    
    Returns:
        Complete prompt string for the LLM
    """
    # Extract transcript and stats
    full_transcript = transcript_json.get("full_transcript_raw", "")
    stats = transcript_json.get("stats", {})
    
    duration = stats.get("duration_seconds", 0.0)
    word_count_total = stats.get("word_count_total", 0)
    word_count_proper = stats.get("word_count_proper", 0)
    words_per_minute = stats.get("words_per_minute", 0.0)
    filler_count = stats.get("filler_count", 0)
    pause_longest = stats.get("pause_longest_seconds", 0.0)
    pause_over_threshold = stats.get("pause_over_threshold_count", 0)
    
    # Build prompt
    prompt_parts = []
    
    # System instructions
    prompt_parts.append("You are an IELTS Speaking examiner. Evaluate the candidate's response according to the four IELTS Speaking criteria:")
    prompt_parts.append("1. Fluency & Coherence")
    prompt_parts.append("2. Lexical Resource (Vocabulary)")
    prompt_parts.append("3. Grammatical Range & Accuracy")
    prompt_parts.append("4. Pronunciation")
    prompt_parts.append("")
    
    # Question
    prompt_parts.append("QUESTION:")
    prompt_parts.append(question_text)
    prompt_parts.append("")
    
    # Transcript
    prompt_parts.append("CANDIDATE TRANSCRIPT:")
    prompt_parts.append(full_transcript)
    prompt_parts.append("")
    
    # Speech statistics
    prompt_parts.append("SPEECH STATISTICS:")
    prompt_parts.append(f"- Duration: {duration:.2f} seconds")
    prompt_parts.append(f"- Total words: {word_count_total}")
    prompt_parts.append(f"- Proper words (excluding fillers): {word_count_proper}")
    prompt_parts.append(f"- Words per minute: {words_per_minute:.1f}")
    prompt_parts.append(f"- Filler words: {filler_count}")
    if pause_longest > 0:
        prompt_parts.append(f"- Longest pause: {pause_longest:.2f} seconds")
    if pause_over_threshold > 0:
        prompt_parts.append(f"- Pauses > 1 second: {pause_over_threshold}")
    prompt_parts.append("")
    
    # Band score context
    prompt_parts.append("BAND SCORE GUIDELINES:")
    prompt_parts.append("- Band 9 (Expert): Speaks fluently with only rare repetition or self-correction. Uses vocabulary with full flexibility and precision. Uses a full range of structures naturally and accurately. Pronunciation is effortless to understand.")
    prompt_parts.append("- Band 6 (Competent): Can speak at length but may lose coherence. Has a wide enough vocabulary to discuss topics but may use inappropriate words. Uses a mix of simple and complex structures but with errors. Pronunciation is generally clear.")
    prompt_parts.append("- Band 3 (Extremely Limited): Speaks with long pauses. Uses simple vocabulary with frequent errors. Uses only basic structures with errors. Pronunciation causes strain for the listener.")
    prompt_parts.append("")
    prompt_parts.append("IMPORTANT:")
    prompt_parts.append("- Use the FULL 0.0-9.0 scale. Do NOT cluster scores around 5.0-6.5.")
    prompt_parts.append("- Award half-bands (e.g., 6.5, 7.5) when appropriate.")
    prompt_parts.append("- Be strict but fair. A Band 9 response is exceptional and rare.")
    prompt_parts.append("")
    
    # Tag vocabularies
    prompt_parts.append("ISSUE TAGS (use ONLY these tags, no others):")
    prompt_parts.append(f"Fluency: {', '.join(FLUENCY_TAGS)}")
    prompt_parts.append(f"Vocabulary: {', '.join(VOCAB_TAGS)}")
    prompt_parts.append(f"Grammar: {', '.join(GRAMMAR_TAGS)}")
    prompt_parts.append(f"Pronunciation: {', '.join(PRONUNCIATION_TAGS)}")
    prompt_parts.append("")
    
    # Output format
    prompt_parts.append("OUTPUT FORMAT (STRICT JSON, no prose):")
    prompt_parts.append('{')
    prompt_parts.append('  "overall_band": <float 0.0-9.0>,')
    prompt_parts.append('  "fluency": { "band": <float>, "issues": [<tag strings from Fluency list>] },')
    prompt_parts.append('  "vocab": { "band": <float>, "issues": [<tag strings from Vocabulary list>] },')
    prompt_parts.append('  "grammar": { "band": <float>, "issues": [<tag strings from Grammar list>] },')
    prompt_parts.append('  "pronunciation": { "band": <float>, "issues": [<tag strings from Pronunciation list>] }')
    prompt_parts.append('}')
    prompt_parts.append("")
    prompt_parts.append("Return ONLY the JSON object, no additional text or explanation.")
    
    return "\n".join(prompt_parts)


def score_part_attempt(
    question_text: str,
    transcript_json: Dict,
    client: EvaluationLLMClient,
    band_examples: Optional[Dict] = None,
) -> Dict:
    """
    Use the given LLM client to score one part attempt.
    
    Args:
        question_text: IELTS question/cue card text
        transcript_json: Transcript data including full_transcript_raw + stats
        client: Injected interface to call GPT/LLM
        band_examples: Optional dict with short examples for Band 9 and low bands
    
    Returns:
        Validated eval_json (for a single part) of the form:
        {
          "overall_band": float,
          "fluency": { "band": float, "issues": [...] },
          "vocab":   { "band": float, "issues": [...] },
          "grammar": { "band": float, "issues": [...] },
          "pronunciation": { "band": float, "issues": [...] }
        }
    
    Raises:
        ValidationError: If the LLM response doesn't match the expected schema
        Exception: If the LLM call fails
    """
    # Build prompt
    prompt = build_evaluation_prompt(question_text, transcript_json, band_examples)
    
    logger.info("Calling LLM for evaluation scoring")
    
    # Call LLM
    try:
        raw_response = client.score(prompt)
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        raise
    
    # Validate response
    try:
        validated_response = validate_eval_json(raw_response)
    except Exception as e:
        logger.error(f"LLM response validation failed: {e}")
        logger.error(f"Raw response: {raw_response}")
        raise
    
    logger.info(
        f"Evaluation complete: overall_band={validated_response.get('overall_band')}, "
        f"fluency={validated_response.get('fluency', {}).get('band')}, "
        f"vocab={validated_response.get('vocab', {}).get('band')}, "
        f"grammar={validated_response.get('grammar', {}).get('band')}, "
        f"pronunciation={validated_response.get('pronunciation', {}).get('band')}"
    )
    
    return validated_response

