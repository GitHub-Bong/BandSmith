# IELTS Band Score Calculation Rules

This document describes how Azure Pronunciation Assessment scores (0-100) are mapped to IELTS band scores (0.0-9.0) using a multi-metric approach.

## Overview

Instead of using simple 1:1 mappings, we use **weighted combinations** of related Azure metrics to calculate more accurate IELTS band scores. This approach leverages all available Azure metrics to provide a more nuanced assessment.

## Available Azure Metrics

Azure Pronunciation Assessment provides the following scores (0-100):

1. **pronunciation_score** - Overall pronunciation quality
2. **accuracy_score** - How accurately words are pronounced
3. **fluency_score** - Smoothness, pace, and hesitation
4. **prosody_score** - Rhythm, stress, and intonation patterns
5. **vocabulary_score** - Word range and appropriateness (often 0 for unscripted speech)
6. **grammar_score** - Grammatical correctness (often 0 for unscripted speech)
7. **topic_score** - Relevance to the given topic (often 0 for unscripted speech)

## Base Score-to-Band Mapping

All individual scores use the same mapping thresholds:

| Azure Score Range | IELTS Band |
|------------------|------------|
| 0-39             | 4.0        |
| 40-49            | 5.0        |
| 50-59            | 5.5        |
| 60-69            | 6.0        |
| 70-79            | 7.0        |
| 80-89            | 7.5        |
| 90-94            | 8.5        |
| 95-100           | 9.0        |

## Multi-Metric Band Calculations

### 1. Pronunciation Band

**Formula:**
```
Pronunciation Band = weighted combination of:
  - pronunciation_score (50% weight)
  - accuracy_score (30% weight)
  - prosody_score (20% weight)
```

**Rationale:**
- `pronunciation_score` is the primary metric for overall pronunciation quality
- `accuracy_score` reflects how accurately individual words are pronounced (affects intelligibility)
- `prosody_score` measures rhythm, stress, and intonation (affects naturalness)

**Fallback:**
- If only `pronunciation_score` is available: use it directly
- If `pronunciation_score` + `accuracy_score` available: 70% pronunciation, 30% accuracy

**Example:**
- pronunciation_score: 80 → 7.5 band
- accuracy_score: 75 → 7.0 band
- prosody_score: 85 → 7.5 band
- **Result:** (7.5 × 0.5) + (7.0 × 0.3) + (7.5 × 0.2) = 7.35 → **7.5 band**

### 2. Grammatical Range & Accuracy Band

**Formula:**
```
Grammar Band = weighted combination of:
  - grammar_score (70% weight)
  - accuracy_score (30% weight)
```

**Rationale:**
- `grammar_score` directly measures grammatical correctness
- `accuracy_score` is included because grammar errors (e.g., wrong word forms, tense errors) affect pronunciation accuracy
- Grammar errors often manifest as pronunciation issues (e.g., "he go" vs "he goes")

**Fallback:**
- If only `grammar_score` is available: use it directly
- If `grammar_score` is 0 (not provided by Azure): derive from transcript analysis

**Example:**
- grammar_score: 70 → 7.0 band
- accuracy_score: 65 → 6.0 band
- **Result:** (7.0 × 0.7) + (6.0 × 0.3) = 6.7 → **7.0 band**

### 3. Fluency & Coherence Band

**Formula:**
```
Fluency Band = weighted combination of:
  - fluency_score (70% weight)
  - topic_score (30% weight)
```

**Rationale:**
- `fluency_score` measures smoothness, pace, hesitation (core fluency)
- `topic_score` measures relevance and coherence to the topic (coherence aspect)
- IELTS "Fluency & Coherence" includes both smoothness AND logical flow

**Fallback:**
- If only `fluency_score` is available: use it directly
- If `topic_score` is 0 or None: use only `fluency_score`

**Example:**
- fluency_score: 84 → 7.5 band
- topic_score: 80 → 7.5 band
- **Result:** (7.5 × 0.7) + (7.5 × 0.3) = 7.5 → **7.5 band**

### 4. Lexical Resource (Vocabulary) Band

**Formula:**
```
Vocabulary Band = weighted combination of:
  - vocabulary_score (80% weight)
  - topic_score (20% weight)
```

**Rationale:**
- `vocabulary_score` directly measures word range and appropriateness
- `topic_score` reflects use of topic-specific vocabulary (shows lexical resource)
- Using appropriate topic-specific vocabulary demonstrates lexical range

**Fallback:**
- If only `vocabulary_score` is available: use it directly
- If `vocabulary_score` is 0 (not provided by Azure): derive from transcript analysis
- If `topic_score` is 0 or None: use only `vocabulary_score`

**Example:**
- vocabulary_score: 79.9 → 7.5 band
- topic_score: 82 → 7.5 band
- **Result:** (7.5 × 0.8) + (7.5 × 0.2) = 7.5 → **7.5 band**

## Overall Band Calculation

**Formula:**
```
Overall Band = Average of 4 criteria bands, rounded to nearest 0.5
```

**Calculation:**
1. Sum all 4 bands: `fluency_coherence + lexical_resource + grammatical_range_accuracy + pronunciation`
2. Divide by 4: `average = sum / 4.0`
3. Round to nearest 0.5: `rounded = round(average * 2) / 2.0`
4. Clamp to valid range: `max(0.0, min(9.0, rounded))`

**Examples:**
- [7.5, 7.0, 7.0, 7.5] → (7.5 + 7.0 + 7.0 + 7.5) / 4 = 7.25 → **7.5**
- [6.0, 6.5, 6.0, 6.0] → (6.0 + 6.5 + 6.0 + 6.0) / 4 = 6.125 → **6.0**
- [7.0, 7.0, 6.5, 7.0] → (7.0 + 7.0 + 6.5 + 7.0) / 4 = 6.875 → **7.0**

## Handling Missing Metrics

### When Azure Doesn't Provide Scores

For unscripted speech (empty reference text), Azure often returns:
- `vocabulary_score = 0` or `None`
- `grammar_score = 0` or `None`
- `topic_score = 0` or `None`

**Solution:**
1. **Vocabulary**: Derive from transcript analysis (lexical diversity, word length, complexity)
2. **Grammar**: Derive from transcript analysis (sentence structure, accuracy correlation)
3. **Topic**: Use `accuracy_score` as proxy (relevant responses tend to be more accurate)

See `api/speaking/azure_adapter.py` functions:
- `_derive_vocabulary_score_from_transcript()`
- `_derive_grammar_score_from_transcript()`

### When Optional Metrics Are Missing

- **accuracy_score**: If missing, use only primary metric (pronunciation_score, grammar_score)
- **prosody_score**: If missing, use only pronunciation_score and accuracy_score
- **topic_score**: If missing or 0, use only primary metric (fluency_score, vocabulary_score)

## Implementation Details

### Code Location

- **Band mapping functions**: `api/speaking/azure_band_mapping.py`
- **Score derivation**: `api/speaking/azure_adapter.py`
- **Usage**: Called from `api/speaking/azure_summary.py` → `build_azure_summary_from_scores()`

### Key Functions

1. `compute_pronunciation_band_with_metrics()` - Multi-metric pronunciation calculation
2. `compute_grammar_band_with_metrics()` - Multi-metric grammar calculation
3. `compute_fluency_band_with_metrics()` - Multi-metric fluency calculation
4. `compute_vocab_band_with_metrics()` - Multi-metric vocabulary calculation
5. `map_azure_scores_to_ielts_bands()` - Main function that orchestrates all calculations
6. `compute_overall_ielts_band()` - Calculates overall band from 4 criteria

## Benefits of Multi-Metric Approach

1. **More Accurate**: Uses all available information from Azure
2. **More Nuanced**: Accounts for relationships between metrics
3. **More Reliable**: Reduces impact of single metric anomalies
4. **Better Reflects IELTS Criteria**: IELTS criteria often overlap (e.g., coherence affects fluency)

## Example Calculation

Given Azure scores:
```json
{
  "pronunciation": 80,
  "accuracy": 75,
  "fluency": 84,
  "prosody": 77.9,
  "vocabulary": 79.9,
  "grammar": 80.2,
  "topic": 82
}
```

**Step 1: Calculate individual bands**

1. **Pronunciation**: 
   - pronunciation: 80 → 7.5
   - accuracy: 75 → 7.0
   - prosody: 77.9 → 7.0
   - Result: (7.5 × 0.5) + (7.0 × 0.3) + (7.0 × 0.2) = 7.25 → **7.5**

2. **Grammar**:
   - grammar: 80.2 → 7.5
   - accuracy: 75 → 7.0
   - Result: (7.5 × 0.7) + (7.0 × 0.3) = 7.35 → **7.5**

3. **Fluency**:
   - fluency: 84 → 7.5
   - topic: 82 → 7.5
   - Result: (7.5 × 0.7) + (7.5 × 0.3) = **7.5**

4. **Vocabulary**:
   - vocabulary: 79.9 → 7.5
   - topic: 82 → 7.5
   - Result: (7.5 × 0.8) + (7.5 × 0.2) = **7.5**

**Step 2: Calculate overall band**
- Average: (7.5 + 7.5 + 7.5 + 7.5) / 4 = **7.5**

## Weight Rationale

The weights were chosen based on:

1. **Primary metric dominance**: Primary metrics (pronunciation, grammar, fluency, vocabulary) get 50-80% weight
2. **IELTS criteria alignment**: Metrics that directly relate to IELTS criteria get higher weight
3. **Empirical testing**: Weights can be adjusted based on real-world performance data
4. **Fallback safety**: System works even if secondary metrics are missing

## Future Improvements

Potential enhancements:
1. **Dynamic weights**: Adjust weights based on score ranges (e.g., different weights for high vs low scores)
2. **Error pattern analysis**: Use problem_words to refine bands
3. **Variance consideration**: Penalize overall band if one criterion is significantly lower
4. **Machine learning**: Train weights on expert-annotated IELTS scores

## References

- Azure Speech SDK Documentation: https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/pronunciation-assessment
- IELTS Speaking Band Descriptors: https://www.ielts.org/about-ielts/ielts-scoring-in-detail



