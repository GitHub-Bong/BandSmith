"""
Responses API adapter for scoring audio.
For UF-8, this is a deterministic stub implementation.
Later, this will call the real external model API.
"""
import hashlib
import logging

logger = logging.getLogger(__name__)


def score(audio_url: str) -> dict:
    """
    Score audio using a deterministic stub implementation.
    
    Args:
        audio_url: URL to the audio file (for now, used to generate deterministic scores)
    
    Returns:
        dict with keys:
            - fluency_coherence: float (5.0-8.5)
            - lexical_resource: float (5.0-8.5)
            - grammatical_range_accuracy: float (5.0-8.5)
            - pronunciation: float (5.0-8.5)
            - overall: float (5.0-8.5)
            - tips: list of strings
    """
    # Generate deterministic scores based on audio_url hash
    hash_obj = hashlib.md5(audio_url.encode())
    hash_int = int(hash_obj.hexdigest()[:8], 16)
    
    # Map hash to scores between 5.0 and 8.5 (IELTS band range)
    # Use different parts of the hash for different scores
    base_score = 5.0 + (hash_int % 35) / 10.0  # 5.0 to 8.5 in 0.1 increments
    
    # Generate variations for each sub-score
    fc = round(base_score + ((hash_int * 1) % 10 - 5) / 20.0, 1)
    lr = round(base_score + ((hash_int * 2) % 10 - 5) / 20.0, 1)
    gra = round(base_score + ((hash_int * 3) % 10 - 5) / 20.0, 1)
    prn = round(base_score + ((hash_int * 4) % 10 - 5) / 20.0, 1)
    
    # Clamp to valid range
    fc = max(5.0, min(8.5, fc))
    lr = max(5.0, min(8.5, lr))
    gra = max(5.0, min(8.5, gra))
    prn = max(5.0, min(8.5, prn))
    
    # Calculate overall (average, rounded to 0.5)
    overall = round((fc + lr + gra + prn) / 4.0 * 2) / 2.0
    overall = max(5.0, min(8.5, overall))
    
    # Generate tips based on scores
    tips = []
    if fc < 6.0:
        tips.append("Work on speaking more fluently without long pauses.")
    if lr < 6.0:
        tips.append("Try to use more varied vocabulary and expressions.")
    if gra < 6.0:
        tips.append("Focus on using a wider range of grammatical structures.")
    if prn < 6.0:
        tips.append("Practice pronunciation clarity and word stress.")
    if overall >= 7.0:
        tips.append("Great work! Continue practicing to maintain this level.")
    if not tips:
        tips.append("Keep practicing to improve your speaking skills.")
    
    logger.info(f"Scored audio: fc={fc}, lr={lr}, gra={gra}, prn={prn}, overall={overall}")
    
    return {
        'fluency_coherence': fc,
        'lexical_resource': lr,
        'grammatical_range_accuracy': gra,
        'pronunciation': prn,
        'overall': overall,
        'tips': tips,
    }

