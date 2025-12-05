"""
IELTS Band Descriptor-based transcript analysis.

This module analyzes transcripts to detect features mentioned in the official IELTS
speaking band descriptors, allowing us to refine band scores to better match the rubrics.

Key features analyzed:
- Fluency & Coherence: repetition, self-correction, linking words, pauses
- Lexical Resource: idiomatic expressions, less common words, paraphrasing, word choice
- Grammatical Range & Accuracy: sentence complexity, error patterns
- Pronunciation: (handled by Azure, but we can add transcript-based checks)
"""

import re
from typing import Dict, List, Tuple, Optional
from collections import Counter


# Linking words and discourse markers (IELTS Fluency & Coherence criteria)
LINKING_WORDS = [
    # Addition: and, also, furthermore, moreover, in addition
    "and", "also", "furthermore", "moreover", "in addition", "besides", "additionally",
    # Contrast: but, however, although, though, on the other hand, whereas
    "but", "however", "although", "though", "on the other hand", "whereas", "while", "despite", "in spite of",
    # Cause/Effect: because, so, therefore, as a result, consequently
    "because", "so", "therefore", "as a result", "consequently", "thus", "hence", "due to",
    # Time: first, then, next, finally, meanwhile, after, before
    "first", "then", "next", "finally", "meanwhile", "after", "before", "during", "while", "when",
    # Example: for example, for instance, such as, like
    "for example", "for instance", "such as", "like", "namely",
    # Conclusion: in conclusion, to sum up, overall, in summary
    "in conclusion", "to sum up", "overall", "in summary", "to conclude",
    # Opinion: I think, I believe, in my opinion, from my perspective
    "i think", "i believe", "in my opinion", "from my perspective", "personally",
]

# Common idiomatic expressions (IELTS Lexical Resource criteria)
# This is a sample list - can be expanded
IDIOMATIC_EXPRESSIONS = [
    "piece of cake", "break the ice", "hit the nail on the head", "once in a blue moon",
    "the ball is in your court", "barking up the wrong tree", "cost an arm and a leg",
    "let the cat out of the bag", "on cloud nine", "under the weather", "spill the beans",
    "a blessing in disguise", "beat around the bush", "call it a day", "cut corners",
    "get out of hand", "go the extra mile", "hang in there", "it's not rocket science",
    "make a long story short", "on the same page", "pull someone's leg", "speak of the devil",
    "the best of both worlds", "through thick and thin", "time flies", "when pigs fly",
]

# Less common/advanced vocabulary indicators (longer, more complex words)
# Words with 8+ characters are often less common
ADVANCED_VOCAB_THRESHOLD = 8  # characters


def detect_repetition(transcript: str) -> Tuple[int, List[str]]:
    """
    Detect word repetition in transcript (IELTS Fluency & Coherence indicator).
    
    Repetition is a negative indicator for fluency (Band 5-6: "may rely on repetition").
    Band 7-8: "only occasional repetition"
    Band 9: "almost no repetition"
    
    Args:
        transcript: The transcript text
    
    Returns:
        Tuple of (repetition_count, repeated_words_list)
        - repetition_count: Number of excessive repetitions (same word 3+ times in short span)
        - repeated_words: List of words that are excessively repeated
    """
    if not transcript:
        return 0, []
    
    words = re.findall(r'\b[a-zA-Z]+\b', transcript.lower())
    if len(words) < 3:
        return 0, []
    
    # Count word frequencies
    word_counts = Counter(words)
    
    # Find words that appear 3+ times (excessive repetition)
    # Exclude very common words (articles, pronouns, etc.)
    common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
                    'i', 'you', 'he', 'she', 'it', 'we', 'they', 'is', 'are', 'was', 'were', 'be', 'been',
                    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'can', 'could', 'should'}
    
    repeated_words = []
    repetition_count = 0
    
    # Check for words repeated 3+ times
    for word, count in word_counts.items():
        if word not in common_words and count >= 3:
            repeated_words.append(word)
            # Count excessive repetitions (beyond 2 occurrences)
            repetition_count += (count - 2)
    
    return repetition_count, repeated_words


def detect_self_correction(transcript: str) -> int:
    """
    Detect self-correction patterns in transcript (IELTS Fluency & Coherence indicator).
    
    Self-correction patterns include:
    - "I mean..." (self-correction marker)
    - "Actually..." (correction)
    - "Sorry, I meant..." (explicit correction)
    - Repeated phrases with corrections: "I went... I go... I went to..."
    
    Band 5-6: "may rely on... self-correction"
    Band 7: "may... self-correct"
    Band 8-9: "only occasional" or "almost no" self-correction
    
    Args:
        transcript: The transcript text
    
    Returns:
        Number of self-correction instances detected
    """
    if not transcript:
        return 0
    
    transcript_lower = transcript.lower()
    
    # Explicit self-correction markers
    correction_markers = [
        r'\bi\s+mean\b',
        r'\bactually\b',
        r'\bsorry\s*,?\s*i\s+meant\b',
        r'\bor\s+rather\b',
        r'\bwhat\s+i\s+mean\s+is\b',
    ]
    
    correction_count = 0
    for pattern in correction_markers:
        matches = re.findall(pattern, transcript_lower)
        correction_count += len(matches)
    
    # Detect repeated phrases with variations (potential self-correction)
    # This is a simplified heuristic - could be improved with NLP
    words = re.findall(r'\b[a-zA-Z]+\b', transcript_lower)
    if len(words) >= 6:
        # Look for 3-word phrases that appear twice with slight variations
        for i in range(len(words) - 5):
            phrase1 = ' '.join(words[i:i+3])
            # Check if similar phrase appears later
            for j in range(i+3, min(i+10, len(words)-2)):
                phrase2 = ' '.join(words[j:j+3])
                # If phrases are similar (at least 2 words match), might be self-correction
                words1 = set(phrase1.split())
                words2 = set(phrase2.split())
                if len(words1 & words2) >= 2 and phrase1 != phrase2:
                    correction_count += 1
                    break
    
    return correction_count


def analyze_linking_words(transcript: str) -> Tuple[int, List[str]]:
    """
    Analyze use of linking words and discourse markers (IELTS Fluency & Coherence indicator).
    
    Band 4: "heavily relies on simple connectors"
    Band 5: "may overuse simple linking words"
    Band 6: "uses linking words, though not always appropriately"
    Band 7: "uses linking words and discourse markers with some flexibility"
    Band 8-9: Uses linking words naturally and flexibly
    
    Args:
        transcript: The transcript text
    
    Returns:
        Tuple of (linking_word_count, linking_words_used)
    """
    if not transcript:
        return 0, []
    
    transcript_lower = transcript.lower()
    linking_words_found = []
    
    for linking_word in LINKING_WORDS:
        # Use word boundary to match whole words only
        pattern = r'\b' + re.escape(linking_word) + r'\b'
        matches = re.findall(pattern, transcript_lower)
        if matches:
            linking_words_found.extend(matches)
    
    return len(linking_words_found), list(set(linking_words_found))


def analyze_vocabulary_sophistication(transcript: str) -> Tuple[int, int, List[str]]:
    """
    Analyze vocabulary sophistication (IELTS Lexical Resource indicator).
    
    Looks for:
    - Less common words (8+ characters)
    - Idiomatic expressions
    - Advanced vocabulary indicators
    
    Band 4-5: "limited vocabulary", "basic level"
    Band 6: "wide enough vocabulary"
    Band 7: "good range", "some less common and idiomatic words"
    Band 8: "wide and flexible vocabulary", "less common and idiomatic words"
    Band 9: "extremely wide range", "idiomatic expressions sound natural"
    
    Args:
        transcript: The transcript text
    
    Returns:
        Tuple of (less_common_word_count, idiomatic_count, idiomatic_expressions_found)
    """
    if not transcript:
        return 0, 0, []
    
    words = re.findall(r'\b[a-zA-Z]+\b', transcript)
    transcript_lower = transcript.lower()
    
    # Count less common words (8+ characters)
    less_common_words = [w for w in words if len(w) >= ADVANCED_VOCAB_THRESHOLD]
    
    # Detect idiomatic expressions
    idiomatic_found = []
    for idiom in IDIOMATIC_EXPRESSIONS:
        if idiom in transcript_lower:
            idiomatic_found.append(idiom)
    
    return len(less_common_words), len(idiomatic_found), idiomatic_found


def analyze_sentence_complexity(transcript: str) -> Tuple[int, int, float]:
    """
    Analyze sentence complexity (IELTS Grammatical Range & Accuracy indicator).
    
    Detects:
    - Simple sentences (subject-verb-object, no subordination)
    - Complex sentences (with subordination: because, although, which, that, etc.)
    - Compound sentences (with coordination: and, but, or)
    
    Band 4: "basic sentence types", "more complex structures are rare"
    Band 5: "basic sentence forms", "some more complex structures but often contain errors"
    Band 6: "mix of simple and complex", "limited flexibility"
    Band 7: "range of complex structures with some flexibility"
    Band 8: "many complex structures flexibly"
    Band 9: "full variety of structures naturally"
    
    Args:
        transcript: The transcript text
    
    Returns:
        Tuple of (simple_count, complex_count, complexity_ratio)
        - simple_count: Number of simple sentences
        - complex_count: Number of complex/compound sentences
        - complexity_ratio: complex_count / total_sentences
    """
    if not transcript:
        return 0, 0, 0.0
    
    # Split into sentences
    sentences = re.split(r'[.!?]+', transcript)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return 0, 0, 0.0
    
    simple_count = 0
    complex_count = 0
    
    # Subordination markers (complex sentences)
    subordination_markers = [
        r'\b(because|since|as|although|though|while|whereas|if|unless|when|where|which|that|who|whom|whose)\b',
        r'\b(so\s+that|in\s+order\s+to|despite|in\s+spite\s+of)\b',
    ]
    
    # Coordination markers (compound sentences)
    coordination_markers = [r'\b(and|but|or|nor|yet|so)\b']
    
    for sentence in sentences:
        sentence_lower = sentence.lower()
        
        # Check for subordination (complex sentence)
        has_subordination = any(re.search(pattern, sentence_lower) for pattern in subordination_markers)
        
        # Check for coordination (compound sentence)
        # Count coordinating conjunctions (but exclude simple "and" in lists)
        coord_matches = sum(len(re.findall(pattern, sentence_lower)) for pattern in coordination_markers)
        has_coordination = coord_matches >= 2  # Multiple coordinations suggest compound structure
        
        # Check for relative clauses (which, that, who)
        has_relative = bool(re.search(r'\b(which|that|who|whom|whose)\b', sentence_lower))
        
        if has_subordination or has_coordination or has_relative:
            complex_count += 1
        else:
            simple_count += 1
    
    total_sentences = len(sentences)
    complexity_ratio = complex_count / total_sentences if total_sentences > 0 else 0.0
    
    return simple_count, complex_count, complexity_ratio


def analyze_ielts_features(transcript: str) -> Dict[str, any]:
    """
    Comprehensive analysis of transcript features relevant to IELTS band descriptors.
    
    Args:
        transcript: The transcript text
    
    Returns:
        Dictionary with all analyzed features:
        {
            "fluency": {
                "repetition_count": int,
                "repeated_words": List[str],
                "self_correction_count": int,
                "linking_word_count": int,
                "linking_words_used": List[str],
            },
            "vocabulary": {
                "less_common_word_count": int,
                "idiomatic_count": int,
                "idiomatic_expressions": List[str],
            },
            "grammar": {
                "simple_sentence_count": int,
                "complex_sentence_count": int,
                "complexity_ratio": float,
            }
        }
    """
    if not transcript:
        return {
            "fluency": {
                "repetition_count": 0,
                "repeated_words": [],
                "self_correction_count": 0,
                "linking_word_count": 0,
                "linking_words_used": [],
            },
            "vocabulary": {
                "less_common_word_count": 0,
                "idiomatic_count": 0,
                "idiomatic_expressions": [],
            },
            "grammar": {
                "simple_sentence_count": 0,
                "complex_sentence_count": 0,
                "complexity_ratio": 0.0,
            }
        }
    
    repetition_count, repeated_words = detect_repetition(transcript)
    self_correction_count = detect_self_correction(transcript)
    linking_word_count, linking_words_used = analyze_linking_words(transcript)
    less_common_count, idiomatic_count, idiomatic_expressions = analyze_vocabulary_sophistication(transcript)
    simple_count, complex_count, complexity_ratio = analyze_sentence_complexity(transcript)
    
    return {
        "fluency": {
            "repetition_count": repetition_count,
            "repeated_words": repeated_words,
            "self_correction_count": self_correction_count,
            "linking_word_count": linking_word_count,
            "linking_words_used": linking_words_used,
        },
        "vocabulary": {
            "less_common_word_count": less_common_count,
            "idiomatic_count": idiomatic_count,
            "idiomatic_expressions": idiomatic_expressions,
        },
        "grammar": {
            "simple_sentence_count": simple_count,
            "complex_sentence_count": complex_count,
            "complexity_ratio": complexity_ratio,
        }
    }


def apply_rubric_adjustments(
    bands: Dict[str, float],
    transcript: str,
    word_count: int
) -> Dict[str, float]:
    """
    Apply IELTS rubric-based adjustments to band scores based on transcript analysis.
    
    This function analyzes the transcript and adjusts bands to better align with
    official IELTS band descriptors.
    
    Args:
        bands: Dictionary with current band scores:
            {
                "fluency_coherence": float,
                "lexical_resource": float,
                "grammatical_range_accuracy": float,
                "pronunciation": float,
            }
        transcript: The transcript text
        word_count: Total word count in transcript
    
    Returns:
        Dictionary with adjusted band scores (same structure as input)
    """
    if not transcript or word_count < 10:
        # Too short for meaningful analysis
        return bands
    
    features = analyze_ielts_features(transcript)
    adjusted_bands = bands.copy()
    
    # Calculate adjustment factors (0.0 to 1.0, where 1.0 = no adjustment)
    # Negative indicators reduce bands, positive indicators increase them
    
    # === Fluency & Coherence Adjustments ===
    fluency_adj = 1.0
    
    # Repetition penalty (Band 5-6: "may rely on repetition")
    repetition_ratio = features["fluency"]["repetition_count"] / max(word_count, 1)
    if repetition_ratio > 0.1:  # More than 10% repetition
        fluency_adj *= 0.85  # Reduce by 15%
    elif repetition_ratio > 0.05:  # 5-10% repetition
        fluency_adj *= 0.92  # Reduce by 8%
    
    # Self-correction penalty (Band 5-6: "may rely on self-correction")
    correction_ratio = features["fluency"]["self_correction_count"] / max(word_count / 50, 1)
    if correction_ratio > 2.0:  # Very frequent self-correction
        fluency_adj *= 0.88  # Reduce by 12%
    elif correction_ratio > 1.0:  # Frequent self-correction
        fluency_adj *= 0.94  # Reduce by 6%
    
    # Linking words bonus (Band 7+: "uses linking words with flexibility")
    linking_ratio = features["fluency"]["linking_word_count"] / max(word_count / 20, 1)
    if linking_ratio >= 1.0:  # Good use of linking words
        fluency_adj *= 1.05  # Increase by 5% (cap at 9.0)
    elif linking_ratio >= 0.5:  # Moderate use
        fluency_adj *= 1.02  # Increase by 2%
    
    adjusted_bands["fluency_coherence"] = min(9.0, adjusted_bands["fluency_coherence"] * fluency_adj)
    
    # === Lexical Resource Adjustments ===
    vocab_adj = 1.0
    
    # Less common words bonus (Band 7-9: "less common words")
    less_common_ratio = features["vocabulary"]["less_common_word_count"] / max(word_count, 1)
    if less_common_ratio > 0.15:  # 15%+ less common words
        vocab_adj *= 1.08  # Increase by 8%
    elif less_common_ratio > 0.10:  # 10-15%
        vocab_adj *= 1.04  # Increase by 4%
    
    # Idiomatic expressions bonus (Band 7-9: "idiomatic expressions")
    if features["vocabulary"]["idiomatic_count"] >= 2:  # 2+ idioms
        vocab_adj *= 1.06  # Increase by 6%
    elif features["vocabulary"]["idiomatic_count"] >= 1:  # 1 idiom
        vocab_adj *= 1.03  # Increase by 3%
    
    adjusted_bands["lexical_resource"] = min(9.0, adjusted_bands["lexical_resource"] * vocab_adj)
    
    # === Grammatical Range & Accuracy Adjustments ===
    grammar_adj = 1.0
    
    # Sentence complexity bonus (Band 7-9: "complex structures")
    complexity_ratio = features["grammar"]["complexity_ratio"]
    if complexity_ratio >= 0.5:  # 50%+ complex sentences
        grammar_adj *= 1.06  # Increase by 6%
    elif complexity_ratio >= 0.3:  # 30-50%
        grammar_adj *= 1.03  # Increase by 3%
    elif complexity_ratio < 0.1:  # Less than 10% complex (Band 4: "rare")
        grammar_adj *= 0.92  # Reduce by 8%
    
    adjusted_bands["grammatical_range_accuracy"] = min(9.0, adjusted_bands["grammatical_range_accuracy"] * grammar_adj)
    
    # Round all bands to nearest 0.5
    for key in adjusted_bands:
        adjusted_bands[key] = round(adjusted_bands[key] * 2) / 2.0
    
    return adjusted_bands

