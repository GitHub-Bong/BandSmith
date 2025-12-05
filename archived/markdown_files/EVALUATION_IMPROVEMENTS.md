# Evaluation System Improvements - No Speech Detection

## Problem

Previously, students who didn't speak at all (or spoke very minimally) were receiving band scores of 4.0-4.5, which is too high according to IELTS band descriptors. According to IELTS standards:
- **Band 0.0**: No attempt / no speech detected
- **Band 1.0**: Essentially no communication possible
- **Band 2.0**: Only isolated words or memorized utterances
- **Band 3.0**: Extremely limited communication
- **Band 4.0**: Basic communication with frequent breakdowns

## Solution

We've implemented comprehensive improvements to align the evaluation system with IELTS band descriptors:

### 1. Updated Band Mapping Functions

All base mapping functions (`map_score_to_band_pronunciation`, `map_score_to_band_fluency`, `map_score_to_band_vocab`, `map_score_to_band_grammar`) now handle low scores correctly:

- **0 score** → **0.0 band** (No speech detected)
- **1-9 scores** → **1.0 band** (Essentially no communication)
- **10-19 scores** → **2.0 band** (Only isolated words)
- **20-29 scores** → **3.0 band** (Extremely limited)
- **30-39 scores** → **4.0 band** (Basic communication)
- **40+ scores** → Continue with existing mapping (5.0, 5.5, 6.0, etc.)

### 2. No Speech Detection

Added `_detect_no_speech()` function that identifies "no speech" scenarios based on:
- **Word count**: 0-2 words (essentially no meaningful speech)
- **Duration**: Less than 3 seconds (too short for meaningful response)

When no speech is detected, the system returns **0.0 bands** for all criteria, regardless of Azure scores.

### 3. Enhanced Length Penalty System

The length penalty logic has been significantly enhanced to apply severe penalties for insufficient responses:

#### Length Ratio Categories:

- **0% of minimum** (no response): All bands capped at **0.0**
- **< 20% of minimum**: Bands capped at **2.0 maximum**, with severe penalties (30-50% reduction)
- **20-40% of minimum**: Bands capped at **3.0 maximum**, with heavy penalties (50-70% reduction)
- **40-50% of minimum**: Bands capped at **4.0 maximum**, with significant penalties (40% reduction)
- **50-80% of minimum**: Moderate penalties (25% reduction)
- **80%+ of minimum**: No penalty

#### Minimum Requirements by Part:

- **Part 1**: 30 words OR 20 seconds
- **Part 2**: 200 words OR 120 seconds (2 minutes)
- **Part 3**: 100 words OR 60 seconds (1 minute)

The system uses the **more restrictive** requirement (word count OR duration) to determine penalties.

### 4. Updated Validation

The Azure summary validation now allows empty transcripts (for "no speech" scenarios), which will result in 0.0 bands.

## Impact

### Before:
- Student with no speech: **4.0-4.5 band** ❌
- Student with minimal speech (5 words): **4.0-4.5 band** ❌

### After:
- Student with no speech: **0.0 band** ✅
- Student with minimal speech (5 words): **1.0-2.0 band** ✅
- Student with very limited speech (20% of minimum): **2.0-3.0 band** ✅
- Student with adequate speech: **Normal band calculation** ✅

## Technical Details

### Files Modified:

1. **`api/speaking/azure_band_mapping.py`**:
   - Updated all base mapping functions to handle 0-30 scores correctly
   - Added `_detect_no_speech()` function
   - Enhanced `map_azure_scores_to_ielts_bands()` with improved length penalty logic

2. **`api/speaking/azure_summary.py`**:
   - Updated validation to allow empty transcripts (for no-speech scenarios)

### How It Works:

1. **Azure Assessment**: Azure returns scores (0-100) and transcript
2. **No Speech Check**: System checks if transcript is empty/minimal (< 3 words, < 3 seconds)
3. **If No Speech**: Return 0.0 bands for all criteria
4. **If Speech Detected**: 
   - Map Azure scores to bands using updated mapping
   - Apply length-based penalties based on word count and duration
   - Cap bands at appropriate maximums based on response length
5. **Overall Band**: Average of 4 criteria bands, respecting all caps and penalties

## Testing Recommendations

To verify the improvements work correctly:

1. **Test No Speech Scenario**:
   - Submit empty audio or audio with no speech
   - Expected: 0.0 band for all criteria

2. **Test Minimal Speech**:
   - Submit audio with 1-2 words
   - Expected: 0.0-1.0 bands

3. **Test Very Short Response**:
   - Submit audio with 10 words (Part 1 minimum is 30)
   - Expected: 1.0-2.0 bands (capped at 2.0)

4. **Test Adequate Response**:
   - Submit audio meeting minimum requirements
   - Expected: Normal band calculation without penalties

## Alignment with IELTS Band Descriptors

These improvements ensure the evaluation system aligns with official IELTS band descriptors:

- **Band 0.0**: No attempt / no speech detected ✅
- **Band 1.0**: Essentially no communication possible ✅
- **Band 2.0**: Only isolated words or memorized utterances ✅
- **Band 3.0**: Extremely limited communication ✅
- **Band 4.0**: Basic communication with frequent breakdowns ✅

The system now properly penalizes insufficient responses and accurately reflects the student's actual speaking ability.

---

## Additional Improvements: IELTS Rubric-Based Analysis

### Overview

We've added comprehensive transcript analysis that detects features mentioned in the official IELTS speaking band descriptors, allowing us to refine band scores to better match the rubrics.

### Features Analyzed

#### 1. Fluency & Coherence

**Repetition Detection**:
- Detects excessive word repetition (same word 3+ times)
- Band 5-6: "may rely on repetition" → Penalty applied
- Band 7-8: "only occasional repetition" → Minor penalty
- Band 9: "almost no repetition" → No penalty

**Self-Correction Detection**:
- Detects self-correction markers ("I mean", "actually", "sorry, I meant")
- Identifies repeated phrases with variations (potential self-corrections)
- Band 5-6: "may rely on self-correction" → Penalty applied
- Band 7: "may self-correct" → Minor penalty
- Band 8-9: "only occasional" or "almost no" → No penalty

**Linking Words Analysis**:
- Detects use of linking words and discourse markers
- Analyzes variety and appropriateness
- Band 4: "heavily relies on simple connectors" → Penalty
- Band 5: "may overuse simple linking words" → Minor penalty
- Band 7+: "uses linking words with flexibility" → Bonus applied

#### 2. Lexical Resource

**Less Common Words**:
- Detects words with 8+ characters (often less common/advanced)
- Calculates ratio of less common words to total words
- Band 7-9: "less common words" → Bonus applied

**Idiomatic Expressions**:
- Detects common idiomatic expressions (e.g., "piece of cake", "break the ice")
- Band 7-9: "idiomatic expressions" → Bonus applied
- Band 9: "idiomatic expressions sound natural" → Higher bonus

**Vocabulary Range**:
- Analyzes lexical diversity (already implemented)
- Combined with less common words and idioms for comprehensive assessment

#### 3. Grammatical Range & Accuracy

**Sentence Complexity Analysis**:
- Distinguishes simple sentences from complex/compound sentences
- Detects subordination (because, although, which, that, etc.)
- Detects coordination (and, but, or in compound structures)
- Calculates complexity ratio (complex sentences / total sentences)

**Band Alignment**:
- Band 4: "more complex structures are rare" → Penalty if < 10% complex
- Band 5: "some more complex structures but often contain errors" → Neutral
- Band 6: "mix of simple and complex" → Neutral
- Band 7: "range of complex structures with some flexibility" → Bonus if 30%+ complex
- Band 8-9: "many complex structures flexibly" → Higher bonus if 50%+ complex

### Adjustment Logic

The rubric analysis applies adjustments to band scores:

1. **Negative Indicators** (reduce bands):
   - Excessive repetition (> 10% of words) → -15% to fluency
   - Frequent self-correction → -12% to fluency
   - Very few complex sentences (< 10%) → -8% to grammar

2. **Positive Indicators** (increase bands):
   - Good use of linking words → +5% to fluency
   - Less common words (15%+) → +8% to vocabulary
   - Idiomatic expressions (2+) → +6% to vocabulary
   - Complex sentences (50%+) → +6% to grammar

3. **Moderate Indicators** (minor adjustments):
   - Moderate repetition (5-10%) → -8% to fluency
   - Some linking words → +2% to fluency
   - Some less common words (10-15%) → +4% to vocabulary
   - Moderate complexity (30-50%) → +3% to grammar

### Integration

The rubric analysis is automatically applied in `map_azure_scores_to_ielts_bands()`:
1. Initial bands are computed from Azure scores
2. Length-based penalties are applied
3. **Rubric-based adjustments are applied** (new!)
4. Final bands are rounded and returned

### Benefits

1. **More Accurate**: Scores now reflect actual IELTS criteria, not just Azure metrics
2. **Better Alignment**: Bands match official IELTS descriptors more closely
3. **Comprehensive**: Analyzes multiple aspects of each criterion
4. **Automatic**: No manual configuration needed - works automatically for all assessments

### Example

**Before Rubric Analysis**:
- Transcript: "I think, um, I think that, I mean, the book was, um, interesting because, you know, it had good characters."
- Fluency Band: 6.0 (based on Azure fluency score)
- Issues: High repetition ("I think" x2), fillers ("um" x2, "you know"), self-correction ("I mean")

**After Rubric Analysis**:
- Detected: 2 repetitions, 1 self-correction, minimal linking words
- Adjustment: -8% for repetition, -6% for self-correction
- Adjusted Fluency Band: 5.5 (more accurate to IELTS descriptors)

### Technical Details

**Module**: `api/speaking/ielts_rubric_analysis.py`

**Key Functions**:
- `detect_repetition()` - Finds excessive word repetition
- `detect_self_correction()` - Identifies self-correction patterns
- `analyze_linking_words()` - Detects linking words and discourse markers
- `analyze_vocabulary_sophistication()` - Finds less common words and idioms
- `analyze_sentence_complexity()` - Distinguishes simple vs complex sentences
- `apply_rubric_adjustments()` - Applies adjustments to band scores

**Performance**: Analysis is fast (O(n) complexity) and runs automatically for all assessments with transcripts ≥ 10 words.

