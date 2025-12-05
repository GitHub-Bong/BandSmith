# BandSmith Evaluation System Overview

This document explains how BandSmith evaluates IELTS speaking performance, from audio recording to detailed feedback.

## System Architecture

```
Audio Recording → Azure Pronunciation Assessment → IELTS Band Calculation → GPT Feedback Generation
```

1. **Audio Recording**: Student records their response to an IELTS question
2. **Azure Assessment**: Microsoft Azure Speech Service analyzes pronunciation, fluency, accuracy, and more
3. **Band Calculation**: Azure scores (0-100) are converted to IELTS bands (0.0-9.0) using weighted combinations
4. **Feedback Generation**: GPT analyzes the results and generates personalized, detailed feedback

---

## Evaluation Metrics

BandSmith uses **7 core metrics** from Azure Pronunciation Assessment, each scored 0-100:

### 1. Pronunciation Score (0-100)
- **What it measures**: Overall pronunciation quality and clarity
- **How it's used**: Primary metric for Pronunciation band (50% weight)
- **IELTS Band Mapping**:
  - 0-39 → 4.0
  - 40-49 → 5.0
  - 50-59 → 5.5
  - 60-69 → 6.0
  - 70-79 → 7.0
  - 80-89 → 7.5
  - 90-94 → 8.5
  - 95-100 → 9.0

### 2. Accuracy Score (0-100)
- **What it measures**: How accurately individual words are pronounced
- **How it's used**: 
  - Pronunciation band: 30% weight
  - Grammar band: 30% weight
- **Why**: Grammar errors often manifest as pronunciation issues (e.g., wrong word forms)

### 3. Fluency Score (0-100)
- **What it measures**: Smoothness, pace, hesitation, and natural flow
- **How it's used**: Primary metric for Fluency & Coherence band (70% weight)
- **IELTS Band Mapping**: Same as Pronunciation (see above)

### 4. Prosody Score (0-100)
- **What it measures**: Rhythm, stress patterns, and intonation
- **How it's used**: Pronunciation band: 20% weight
- **Why**: Natural prosody is essential for native-like pronunciation

### 5. Vocabulary Score (0-100)
- **What it measures**: Word range, appropriateness, and lexical diversity
- **How it's used**: Primary metric for Lexical Resource band (80% weight)
- **Note**: Azure often returns 0 for unscripted speech; BandSmith derives this from transcript analysis
- **IELTS Band Mapping**: Same as Pronunciation (see above)

### 6. Grammar Score (0-100)
- **What it measures**: Grammatical correctness and sentence structure
- **How it's used**: Primary metric for Grammatical Range & Accuracy band (70% weight)
- **Note**: Azure often returns 0 for unscripted speech; BandSmith derives this from transcript analysis
- **IELTS Band Mapping**: Same as Pronunciation (see above)

### 7. Topic Score (0-100)
- **What it measures**: Relevance and coherence to the given topic/question
- **How it's used**: 
  - Fluency & Coherence band: 30% weight
  - Lexical Resource band: 20% weight
- **Note**: Azure often returns 0 for unscripted speech; BandSmith uses accuracy_score as a proxy
- **Why**: Topic relevance affects coherence (part of Fluency & Coherence) and shows lexical resource (using topic-specific vocabulary)

---

## IELTS Band Score Calculation

BandSmith calculates **4 IELTS criteria bands** using **weighted combinations** of Azure metrics:

### 1. Pronunciation Band

**Formula:**
```
Pronunciation Band = 
  (pronunciation_score × 50%) + 
  (accuracy_score × 30%) + 
  (prosody_score × 20%)
```

**Breakdown:**
- **50%** from Pronunciation Score (primary metric)
- **30%** from Accuracy Score (word-level accuracy)
- **20%** from Prosody Score (rhythm, stress, intonation)

**Example:**
- Pronunciation: 80 → 7.5 band
- Accuracy: 75 → 7.0 band
- Prosody: 85 → 7.5 band
- **Result**: (7.5 × 0.5) + (7.0 × 0.3) + (7.5 × 0.2) = **7.5 band**

### 2. Grammatical Range & Accuracy Band

**Formula:**
```
Grammar Band = 
  (grammar_score × 70%) + 
  (accuracy_score × 30%)
```

**Breakdown:**
- **70%** from Grammar Score (primary metric)
- **30%** from Accuracy Score (grammar errors affect pronunciation accuracy)

**Example:**
- Grammar: 70 → 7.0 band
- Accuracy: 65 → 6.0 band
- **Result**: (7.0 × 0.7) + (6.0 × 0.3) = **6.7 → 7.0 band**

### 3. Fluency & Coherence Band

**Formula:**
```
Fluency Band = 
  (fluency_score × 70%) + 
  (topic_score × 30%)
```

**Breakdown:**
- **70%** from Fluency Score (smoothness, pace, hesitation)
- **30%** from Topic Score (coherence/relevance to topic)

**Example:**
- Fluency: 84 → 7.5 band
- Topic: 80 → 7.5 band
- **Result**: (7.5 × 0.7) + (7.5 × 0.3) = **7.5 band**

### 4. Lexical Resource (Vocabulary) Band

**Formula:**
```
Vocabulary Band = 
  (vocabulary_score × 80%) + 
  (topic_score × 20%)
```

**Breakdown:**
- **80%** from Vocabulary Score (word range, appropriateness)
- **20%** from Topic Score (topic-specific vocabulary usage)

**Example:**
- Vocabulary: 79.9 → 7.5 band
- Topic: 82 → 7.5 band
- **Result**: (7.5 × 0.8) + (7.5 × 0.2) = **7.5 band**

---

## Overall IELTS Band

**Formula:**
```
Overall Band = Average of 4 criteria bands, rounded to nearest 0.5
```

**Calculation:**
1. Sum all 4 bands: `Fluency & Coherence + Lexical Resource + Grammar + Pronunciation`
2. Divide by 4: `average = sum / 4.0`
3. Round to nearest 0.5
4. Clamp to valid range (0.0-9.0)

**Example:**
- Fluency & Coherence: 7.5
- Lexical Resource: 7.0
- Grammar: 7.0
- Pronunciation: 7.5
- **Result**: (7.5 + 7.0 + 7.0 + 7.5) / 4 = **7.25 → 7.5**

---

## Complete Weight Breakdown

### Pronunciation Band
| Metric | Weight | Contribution |
|--------|--------|--------------|
| Pronunciation Score | 50% | Primary metric |
| Accuracy Score | 30% | Word-level accuracy |
| Prosody Score | 20% | Rhythm, stress, intonation |

### Grammar Band
| Metric | Weight | Contribution |
|--------|--------|--------------|
| Grammar Score | 70% | Primary metric |
| Accuracy Score | 30% | Grammar errors affect accuracy |

### Fluency & Coherence Band
| Metric | Weight | Contribution |
|--------|--------|--------------|
| Fluency Score | 70% | Primary metric (smoothness, pace) |
| Topic Score | 30% | Coherence/relevance to topic |

### Lexical Resource Band
| Metric | Weight | Contribution |
|--------|--------|--------------|
| Vocabulary Score | 80% | Primary metric (word range) |
| Topic Score | 20% | Topic-specific vocabulary |

---

## Handling Missing Metrics

### When Azure Doesn't Provide Scores

For unscripted speech (IELTS speaking), Azure often doesn't provide:
- `vocabulary_score` (returns 0 or None)
- `grammar_score` (returns 0 or None)
- `topic_score` (returns 0 or None)

**BandSmith's Solution:**

1. **Vocabulary Score**: Derived from transcript analysis
   - Calculates lexical diversity (unique words / total words)
   - Analyzes average word length
   - Correlates with fluency score

2. **Grammar Score**: Derived from transcript analysis
   - Analyzes sentence structure and complexity
   - Correlates with accuracy score

3. **Topic Score**: Uses accuracy_score as proxy
   - Relevant responses tend to be more accurate
   - Note: This is a limitation - true topic relevance detection would require semantic analysis

### Fallback Behavior

- If optional metrics are missing, the system uses only the primary metric
- Example: If `prosody_score` is missing, Pronunciation band uses only `pronunciation_score` (70%) + `accuracy_score` (30%)

---

## Feedback Generation

After calculating bands, BandSmith uses **GPT (gpt-5-mini)** to generate detailed, personalized feedback.

### What GPT Receives

1. **IELTS Bands** (ground truth from Azure)
   - Fluency & Coherence
   - Lexical Resource
   - Grammatical Range & Accuracy
   - Pronunciation
   - Overall Band

2. **Azure Scores** (0-100)
   - All 7 metrics: pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic

3. **Transcript**
   - Full text of what the student said
   - Used to identify specific mistakes and provide examples

4. **Problem Words**
   - Words with low pronunciation accuracy (< 70%)
   - Includes accuracy score and issue type

5. **Speech Statistics**
   - Duration, words per minute, total words
   - Filler count, longest pause

6. **Question/Topic**
   - The IELTS question the student was answering

### Feedback Requirements

GPT is instructed to:
- ✅ **Always identify ALL mistakes** in the transcript
- ✅ **Quote specific examples** from the transcript (use quotation marks)
- ✅ **Explain what's wrong** with each quoted example
- ✅ **Provide actionable suggestions** with concrete examples
- ✅ **Be detailed and specific**, regardless of band score
- ✅ **Never change the IELTS bands** (they are ground truth from Azure)

### Feedback Structure

For each part attempt, GPT provides feedback on:
- **Fluency & Coherence**: 3-4 sentences with specific examples
- **Lexical Resource**: 3-4 sentences with specific examples
- **Grammatical Range & Accuracy**: 3-4 sentences with specific examples
- **Pronunciation**: 3-4 sentences with specific examples

Plus an overall comment summarizing the performance.

---

## Why Multi-Metric Approach?

### Benefits

1. **More Accurate**: Uses all available information from Azure, not just single scores
2. **More Nuanced**: Accounts for relationships between metrics (e.g., grammar affects accuracy)
3. **More Reliable**: Reduces impact of single metric anomalies
4. **Better Reflects IELTS**: IELTS criteria often overlap (e.g., coherence affects fluency)

### Example Scenario

**Student A**: Perfect pronunciation but poor grammar
- Pronunciation: 95 → 9.0 band
- Grammar: 50 → 5.5 band
- **Result**: Grammar band is 5.5 (not inflated by pronunciation)

**Student B**: Good grammar but poor pronunciation
- Pronunciation: 55 → 5.5 band
- Grammar: 85 → 7.5 band
- **Result**: Pronunciation band is 5.5 (not inflated by grammar)

The multi-metric approach ensures each criterion is evaluated independently while still considering related factors.

---

## System Modes

BandSmith supports two operational modes:

### MOCK Mode (Development/Testing)
- Uses simulated Azure scores
- No API calls to Azure or GPT
- Fast, predictable results
- Useful for development and testing

### LIVE Mode (Production)
- Real Azure Pronunciation Assessment
- Real GPT feedback generation
- Requires API keys:
  - `AZURE_SPEECH_KEY`
  - `AZURE_SPEECH_REGION`
  - `OPENAI_API_KEY`
- Set via environment variable: `BANDSMITH_SPEECH_MODE=LIVE`

---

## Technical Details

### Score-to-Band Mapping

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

### Rounding Rules

- All bands are rounded to the nearest 0.5
- Example: 7.25 → 7.5, 7.15 → 7.0
- Overall band is calculated after rounding individual bands

### Band Clamping

- All bands are clamped to valid IELTS range: 0.0 - 9.0
- Negative scores → 0.0
- Scores > 9.0 → 9.0

---

## References

- **Band Score Calculation Rules**: See `docs/BAND_SCORE_CALCULATION.md` for detailed formulas
- **Azure Speech SDK**: [Microsoft Documentation](https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/pronunciation-assessment)
- **IELTS Speaking Band Descriptors**: [Official IELTS Website](https://www.ielts.org/about-ielts/ielts-scoring-in-detail)

---

## Summary

BandSmith evaluates IELTS speaking using:

1. **7 Azure Metrics** (0-100 scores)
2. **Weighted Combinations** to calculate 4 IELTS bands
3. **Multi-Metric Approach** for accuracy and nuance
4. **GPT Feedback** for detailed, personalized guidance

The system ensures that:
- ✅ Each IELTS criterion is evaluated independently
- ✅ Related metrics are considered (e.g., grammar affects accuracy)
- ✅ Missing metrics are derived or handled gracefully
- ✅ Feedback is specific, actionable, and includes examples

This approach provides students with accurate band scores and detailed feedback to help them improve their IELTS speaking performance.



