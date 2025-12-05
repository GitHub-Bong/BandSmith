"""
Feedback adapter for GPT-based final feedback generation.

This module provides the interface for generating run-level final feedback
using LLM clients, evaluation results, transcript statistics, and KB articles.
"""

import logging
from typing import Dict, List, Protocol, Optional
from decimal import Decimal

from .models import Run, PartAttempt, EvaluationResult, KBArticle
from .kb_retrieval import get_kb_articles_for_issues
from .feedback_schema import validate_final_feedback_json

logger = logging.getLogger(__name__)


class FeedbackLLMClient(Protocol):
    """
    Protocol/interface for LLM clients used in feedback generation.
    
    Implementations should provide a generate() method that takes a prompt
    and returns a parsed JSON dict matching the final_feedback_json schema.
    """
    
    def generate(self, prompt: str) -> Dict:
        """
        Given a prompt, return a parsed JSON dict with the final feedback schema.
        
        Args:
            prompt: The feedback generation prompt string
        
        Returns:
            Dictionary matching the final_feedback_json schema
        """
        ...


def build_run_feedback_context(run: Run) -> Dict:
    """
    Build a structured context dict for a Run based on Azure summaries.
    
    Uses:
    - EvaluationResult.eval_json (Azure summary per part) with:
        - ielts_bands: {fluency_coherence, lexical_resource, grammatical_range_accuracy, pronunciation, overall}
        - overall_scores: {pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic}
        - problem_words: List of words with issues
        - transcript: The transcribed text
        - meta: {question, duration_seconds}
    - PartAttempt.transcript_json["stats"] (duration, wpm, etc.)
    - KBArticle via get_kb_articles_for_issues, using derived tags from bands and problem_words
    
    Args:
        run: Run instance to build context for
    
    Returns:
        Dictionary with overallBand, parts array containing bands, scores, problemWords, stats, kb, question, transcript
    """
    # Step 1: Load all PartAttempt objects for the run, with related EvaluationResult
    part_attempts = PartAttempt.objects.filter(
        run=run,
        evaluation_result__isnull=False
    ).select_related('evaluation_result').order_by('part_number', 'question_index')
    
    if not part_attempts.exists():
        logger.warning(f"No PartAttempts with EvaluationResult found for Run {run.id}")
        return {
            "overallBand": None,
            "parts": []
        }
    
    # Log all PartAttempts found for verification
    part_counts = {}
    for pa in part_attempts:
        part_num = pa.part_number
        part_counts[part_num] = part_counts.get(part_num, 0) + 1
        logger.info(
            f"Found PartAttempt: Run {run.id}, Part {part_num}, "
            f"Question Index {pa.question_index}, Status {pa.status}, "
            f"Has eval_json: {bool(pa.evaluation_result and pa.evaluation_result.eval_json)}"
        )
    
    logger.info(
        f"Total PartAttempts found for Run {run.id}: "
        f"Part 1: {part_counts.get(1, 0)}, "
        f"Part 2: {part_counts.get(2, 0)}, "
        f"Part 3: {part_counts.get(3, 0)}"
    )
    
    # Step 2: Group PartAttempts by part_number to aggregate all questions in a part
    from collections import defaultdict
    parts_dict = defaultdict(list)
    
    skipped_count = 0
    for part_attempt in part_attempts:
        eval_result = part_attempt.evaluation_result
        azure_summary = eval_result.eval_json or {}
        
        # Skip if eval_json is empty or doesn't have Azure structure
        if not azure_summary or "ielts_bands" not in azure_summary:
            logger.warning(
                f"PartAttempt {part_attempt.id} (Part {part_attempt.part_number}, "
                f"Question Index {part_attempt.question_index}) has no Azure summary in eval_json. Skipping."
            )
            skipped_count += 1
            continue
        
        parts_dict[part_attempt.part_number].append({
            'part_attempt': part_attempt,
            'azure_summary': azure_summary
        })
    
    if skipped_count > 0:
        logger.warning(f"Skipped {skipped_count} PartAttempt(s) due to missing Azure summary")
    
    # Verify expected question counts
    expected_counts = {1: 10, 2: 1, 3: 5}
    for part_num in sorted(parts_dict.keys()):
        actual_count = len(parts_dict[part_num])
        expected_count = expected_counts.get(part_num, 0)
        if expected_count > 0 and actual_count != expected_count:
            logger.warning(
                f"Part {part_num}: Expected {expected_count} questions, but found {actual_count}. "
                f"This may affect feedback quality."
            )
        else:
            logger.info(
                f"Part {part_num}: Found {actual_count} question(s) (expected {expected_count if expected_count > 0 else 'variable'})"
            )
    
    parts_data = []
    overall_bands = []
    
    # Step 3: For each part, aggregate all questions
    for part_number in sorted(parts_dict.keys()):
        part_attempts_list = parts_dict[part_number]
        
        # Log how many questions we're processing for this part
        logger.info(
            f"Processing Part {part_number}: {len(part_attempts_list)} question(s) to aggregate"
        )
        
        # Verify question indices are sequential (0, 1, 2, ...)
        question_indices = sorted([item['part_attempt'].question_index for item in part_attempts_list])
        expected_indices = list(range(len(part_attempts_list)))
        if question_indices != expected_indices:
            logger.warning(
                f"Part {part_number}: Question indices are not sequential! "
                f"Found: {question_indices}, Expected: {expected_indices}"
            )
        else:
            logger.info(
                f"Part {part_number}: Question indices are sequential: {question_indices}"
            )
        
        # Aggregate data from all questions in this part
        all_transcripts = []
        all_problem_words = []
        all_questions = []
        aggregated_stats = {
            "durationSeconds": 0.0,
            "wordCountTotal": 0,
            "wordCountProper": 0,
            "wordsPerMinute": 0.0,
            "fillerCount": 0,
            "longestPauseSeconds": 0.0
        }
        bands_list = []
        scores_list = []
        
        # Map IELTS criterion names to feedback criterion names
        criterion_mapping = {
            "fluency": "fluency_coherence",
            "vocab": "lexical_resource",
            "grammar": "grammatical_range_accuracy",
            "pronunciation": "pronunciation"
        }
        
        for item in part_attempts_list:
            part_attempt = item['part_attempt']
            azure_summary = item['azure_summary']
            
            # Extract IELTS bands from Azure summary
            ielts_bands = azure_summary.get("ielts_bands", {})
            bands = {
                "fluency_coherence": ielts_bands.get("fluency_coherence", 0.0),
                "lexical_resource": ielts_bands.get("lexical_resource", 0.0),
                "grammatical_range_accuracy": ielts_bands.get("grammatical_range_accuracy", 0.0),
                "pronunciation": ielts_bands.get("pronunciation", 0.0),
                "overall": ielts_bands.get("overall", 0.0)
            }
            bands_list.append(bands)
            
            # Extract overall scores (0-100) from Azure summary
            overall_scores = azure_summary.get("overall_scores", {})
            scores = {
                "pronunciation": overall_scores.get("pronunciation", 0),
                "accuracy": overall_scores.get("accuracy", 0),
                "fluency": overall_scores.get("fluency", 0),
                "prosody": overall_scores.get("prosody", 0),
                "vocabulary": overall_scores.get("vocabulary", 0),
                "grammar": overall_scores.get("grammar", 0),
                "topic": overall_scores.get("topic", 0)
            }
            scores_list.append(scores)
            
            # Extract and collect problem words
            problem_words = azure_summary.get("problem_words", [])
            all_problem_words.extend(problem_words)
            
            # Extract transcript and meta
            transcript = azure_summary.get("transcript", "")
            meta = azure_summary.get("meta", {})
            question = meta.get("question", "")
            
            # Collect transcripts and questions with labels
            # Use question_index + 1 for 1-based numbering (matches UI display)
            if transcript:
                question_index = part_attempt.question_index
                question_num = question_index + 1  # Convert 0-based to 1-based for display
                transcript_entry = f"Question {question_num}: {question}\nTranscript: {transcript}"
                all_transcripts.append(transcript_entry)
                all_questions.append(question)
                logger.info(
                    f"Part {part_number}: Added Question {question_num} (index {question_index}) "
                    f"transcript (length: {len(transcript)} chars, question: '{question[:50]}...')"
                )
            else:
                logger.warning(
                    f"Part {part_number}, Question Index {part_attempt.question_index}: "
                    f"No transcript found in Azure summary"
                )
            
            # Aggregate stats from part_attempt.transcript_json["stats"]
            transcript_json = part_attempt.transcript_json or {}
            transcript_stats = transcript_json.get("stats", {})
            
            aggregated_stats["durationSeconds"] += transcript_stats.get("duration_seconds", 0.0)
            aggregated_stats["wordCountTotal"] += transcript_stats.get("word_count_total", 0)
            aggregated_stats["wordCountProper"] += transcript_stats.get("word_count_proper", 0)
            aggregated_stats["fillerCount"] += transcript_stats.get("filler_count", 0)
            aggregated_stats["longestPauseSeconds"] = max(
                aggregated_stats["longestPauseSeconds"],
                transcript_stats.get("pause_longest_seconds", 0.0)
            )
        
        # Calculate average bands and scores across all questions
        num_questions = len(bands_list)
        if num_questions == 0:
            continue
        
        avg_bands = {
            "fluency_coherence": sum(b["fluency_coherence"] for b in bands_list) / num_questions,
            "lexical_resource": sum(b["lexical_resource"] for b in bands_list) / num_questions,
            "grammatical_range_accuracy": sum(b["grammatical_range_accuracy"] for b in bands_list) / num_questions,
            "pronunciation": sum(b["pronunciation"] for b in bands_list) / num_questions,
            "overall": sum(b["overall"] for b in bands_list) / num_questions
        }
        
        avg_scores = {
            "pronunciation": sum(s["pronunciation"] for s in scores_list) / num_questions,
            "accuracy": sum(s["accuracy"] for s in scores_list) / num_questions,
            "fluency": sum(s["fluency"] for s in scores_list) / num_questions,
            "prosody": sum(s["prosody"] for s in scores_list) / num_questions,
            "vocabulary": sum(s["vocabulary"] for s in scores_list) / num_questions,
            "grammar": sum(s["grammar"] for s in scores_list) / num_questions,
            "topic": sum(s["topic"] for s in scores_list) / num_questions
        }
        
        # Calculate average words per minute (weighted by duration)
        total_duration = aggregated_stats["durationSeconds"]
        if total_duration > 0:
            total_words = aggregated_stats["wordCountTotal"]
            aggregated_stats["wordsPerMinute"] = (total_words / total_duration) * 60.0
        else:
            aggregated_stats["wordsPerMinute"] = sum(
                (s["wordCountTotal"] / max(s["durationSeconds"], 0.1)) * 60.0 
                for s in [transcript_json.get("stats", {}) for transcript_json in [
                    pa['part_attempt'].transcript_json or {} for pa in part_attempts_list
                ]]
            ) / num_questions if num_questions > 0 else 0.0
        
        # Derive tags based on average bands and all problem_words
        derived_tags = {
            "fluency": [],
            "vocab": [],
            "grammar": [],
            "pronunciation": []
        }
        
        # Rule: If average band < 6.0, include a low-band tag
        if avg_bands["fluency_coherence"] < 6.0:
            derived_tags["fluency"].append("fluency_low")
        if avg_bands["lexical_resource"] < 6.0:
            derived_tags["vocab"].append("vocab_low")
        if avg_bands["grammatical_range_accuracy"] < 6.0:
            derived_tags["grammar"].append("grammar_low")
        if avg_bands["pronunciation"] < 6.0:
            derived_tags["pronunciation"].append("pronunciation_low")
        
        # Rule: Analyze all problem_words for specific issues
        mispronunciation_count = sum(1 for pw in all_problem_words if pw.get("issue") == "mispronunciation")
        monotone_count = sum(1 for pw in all_problem_words if pw.get("issue") == "monotone")
        
        if mispronunciation_count > 0:
            derived_tags["pronunciation"].append("mispronunciation")
        if monotone_count > 0:
            derived_tags["pronunciation"].append("monotone")
        
        # Step 4: For each criterion, call get_kb_articles_for_issues using average bands
        kb_snippets = {
            "fluency": [],
            "vocab": [],
            "grammar": [],
            "pronunciation": []
        }
        
        part_str = str(part_number)
        
        for criterion in ["fluency", "vocab", "grammar", "pronunciation"]:
            # Map to IELTS band key
            ielts_key = criterion_mapping[criterion]
            criterion_band = avg_bands[ielts_key]
            criterion_tags = derived_tags[criterion]
            
            # Get KB articles for this part/criterion/band/issues
            kb_articles = get_kb_articles_for_issues(
                part=part_str,
                criterion=criterion,
                band=criterion_band if criterion_band > 0 else None,
                issues=criterion_tags,
                limit=2  # Get up to 2 KB snippets per criterion
            )
            
            # Collect KB snippets: [{"title": a.title, "body": a.body_markdown}, ...]
            kb_snippets[criterion] = [
                {
                    "title": article.title,
                    "body": article.body_markdown
                }
                for article in kb_articles
            ]
        
        # Collect overall band for averaging
        overall_band = avg_bands["overall"]
        if overall_band > 0:
            overall_bands.append(overall_band)
        
        # Combine all transcripts into one
        combined_transcript = "\n\n".join(all_transcripts)
        combined_questions = " | ".join(all_questions)
        
        # Log for debugging
        logger.info(
            f"Part {part_number}: Aggregated {len(all_transcripts)} question(s). "
            f"Combined transcript length: {len(combined_transcript)} chars. "
            f"Total problem words: {len(all_problem_words)}"
        )
        
        parts_data.append({
            "n": part_number,
            "bands": avg_bands,
            "scores": avg_scores,
            "problemWords": all_problem_words,
            "stats": aggregated_stats,
            "kb": kb_snippets,
            "question": combined_questions,
            "transcript": combined_transcript
        })
    
    # Step 5: Compute overall band (average of per-part overall bands)
    overall_band = sum(overall_bands) / len(overall_bands) if overall_bands else None
    
    # Step 6: Return context dict
    return {
        "overallBand": round(overall_band, 1) if overall_band is not None else None,
        "parts": parts_data
    }


def generate_final_feedback_for_run(run: Run, client: FeedbackLLMClient) -> Dict:
    """
    Use GPT to generate final feedback for the given Run based on Azure summaries.
    
    Steps:
    1) Build context via build_run_feedback_context(run) using Azure summaries.
    2) Build a prompt string that:
       - Explains Azure is the primary scoring engine
       - Treats IELTS bands as ground truth (do not change them)
       - Uses problem_words, overall_scores, and stats to give concrete tips
    3) Call client.generate(prompt) -> raw dict.
    4) Validate raw dict with validate_final_feedback_json.
    5) Return the validated dict.
    
    Args:
        run: Run instance to generate feedback for
        client: FeedbackLLMClient implementation
    
    Returns:
        Validated final_feedback_json dict
    
    Raises:
        ValidationError: If LLM response doesn't match expected schema
        Exception: If LLM call fails
    """
    # Step 1: Build context from Azure summaries
    context = build_run_feedback_context(run)
    
    if not context.get("parts"):
        raise ValueError(f"No parts with evaluation results found for Run {run.id}")
    
    # Step 2: Build prompt string
    prompt_parts = []
    
    # System-style instructions
    prompt_parts.append("""You are an IELTS Speaking tutor. Azure Pronunciation Assessment is the primary scoring engine that has already evaluated the student's performance.

IMPORTANT RULES:
- The IELTS band scores provided are GROUND TRUTH from Azure. Do NOT change or question them.
- Your job is to EXPLAIN these fixed bands and give personalized, actionable tips.
- CRITICAL: ALWAYS analyze the transcript carefully and identify ALL mistakes, errors, awkward phrases, and areas for improvement.
- CRITICAL: ALWAYS provide concrete examples from the transcript - quote specific phrases, words, or sentences where mistakes occurred.
- Be detailed and specific in your feedback, regardless of whether the band is high or low.
- For HIGH bands (7.0+): Still identify specific areas for improvement and provide detailed suggestions with examples.
- For LOW bands (below 6.0): Provide detailed, constructive feedback with specific examples of ALL errors found.
- Use the problem_words, overall_scores (0-100), and stats to provide concrete, specific feedback.
- Report the given band scores per criterion and explain what they mean.
- Give 4-6 sentences of detailed explanation per criterion per part, including specific examples from ALL transcripts in that part.
- MENTION ALL MISTAKES: List ALL grammatical errors, awkward word choices, pronunciation issues, and fluency problems you find in ALL transcripts for each part.
- For parts with multiple questions (Part 1 and Part 3), you MUST analyze ALL transcripts from ALL questions and identify EVERY mistake from ALL questions.
- For each mistake, quote the exact phrase or sentence from the transcript where it occurred (specify which question if multiple).
- Provide 3-5 actionable suggestions overall with concrete examples.
- Keep tone supportive and encouraging, but always be specific and detailed.
- Use KB snippets as inspiration but do NOT copy text verbatim.
- Focus on what the student can improve next time, with specific examples from their transcript.

CRITICAL: For the "overallComment" field, you MUST provide COMPREHENSIVE, DETAILED feedback that a student can read and learn from WITHOUT needing to read per-part feedback. The overallComment MUST be 150-300 words and include:

1. An encouraging opening (1-2 sentences) that acknowledges the student's strengths based on their band scores across all parts
2. A clear heading EXACTLY like this: "Top 4 actionable suggestions:" or "Top 5 actionable suggestions:" (choose 4-5 most important mistakes found across ALL parts)
3. Numbered, specific suggestions (4-5 items) that:
   - MUST quote specific phrases or sentences from the transcripts where mistakes occurred (use quotation marks)
   - MUST show the correction using the format: "original phrase" → "corrected phrase"
   - MUST be concrete and actionable (not generic advice)
   - MUST cover the most important areas for improvement found across ALL parts
   - Each suggestion should be 1-2 sentences with a quoted example and correction
4. A closing encouraging sentence (1 sentence)

MANDATORY FORMAT EXAMPLE (you MUST follow this structure):
"Good work — you produced many ideas and your grammar strengths (high grammar scores) are a solid foundation. Top 4 actionable suggestions:

1. Fix common collocations and articles — practice corrections such as changing \"just a paper\" → \"a piece of paper\" and \"one of the book\" → \"one of the books\";
2. Improve sentence structure and completeness — rewrite fragments like \"I feel like is not\" to \"I feel like it's not important\" before speaking;
3. Plan short answer outlines (topic + 2 details) to avoid abrupt, disjointed replies like \"They decided to do something\";
4. Practice pronunciation and sentence stress with recordings, focusing on linking and stressing content words in corrected sentences (e.g. \"In the end, a degree is just a piece of paper\").

Keep practicing with these specific sentence corrections and you will see clearer, more confident answers next time."

IMPORTANT: The overallComment should be DETAILED enough that students can learn from it independently. DO NOT write brief summaries like "Overall, your Azure-assigned IELTS band is 5.0. You show some good vocabulary..." - that is TOO SHORT. You MUST write the detailed format shown above with numbered suggestions, quoted examples, and corrections.

Output format (STRICT JSON only, no extra prose):
{
  "perPart": {
    "1": {
      "feedback": {
        "fluency": "Your detailed feedback here (4-6 sentences). MUST analyze ALL transcripts from ALL questions in this part and include specific examples from ANY of the transcripts, quoting exact phrases where mistakes occurred. Example: 'In the phrase \"...\", you...'",
        "vocab": "Your detailed feedback here (4-6 sentences). MUST analyze ALL transcripts from ALL questions in this part and include specific examples from ANY of the transcripts, quoting exact phrases where mistakes occurred. Example: 'The phrase \"...\" is awkward because...'",
        "grammar": "Your detailed feedback here (4-6 sentences). MUST analyze ALL transcripts from ALL questions in this part and include specific examples from ANY of the transcripts, quoting exact phrases where mistakes occurred. Example: 'In \"...\", the error is...'",
        "pronunciation": "Your detailed feedback here (4-6 sentences). MUST analyze ALL transcripts from ALL questions in this part and include specific examples from ANY of the transcripts, quoting exact phrases where mistakes occurred. Example: 'The word \"...\" was mispronounced as...'"
      }
    },
    "2": { "feedback": { ... } },
    "3": { "feedback": { ... } },
    ...
  },
  "runFeedback": {
    "overallComment": "COMPREHENSIVE overall feedback (150-300 words) that MUST follow this EXACT format:\n1. Encouraging opening (1-2 sentences) acknowledging strengths\n2. 'Top 4 actionable suggestions:' or 'Top 5 actionable suggestions:' heading\n3. Numbered list (4-5 items) with:\n   - Quoted phrases from transcripts (in quotation marks)\n   - Corrections showing 'wrong' → 'right' format\n   - Concrete, actionable advice\n4. Closing encouraging sentence\nDO NOT write brief summaries - write detailed feedback with specific examples from ALL parts' transcripts!"
  }
}

IMPORTANT: Use simple part keys ("1", "2", "3") for feedback storage.
- For Part 1 and Part 3 with multiple questions, your feedback must cover ALL mistakes from ALL questions in that part.
- You MUST analyze ALL transcripts provided for each part and identify EVERY mistake.
- Do NOT skip any mistakes - list ALL errors, awkward phrases, and areas for improvement from ALL questions.

CRITICAL REMINDER: In your feedback, you MUST:
- Quote specific phrases, words, or sentences from the transcript where mistakes occurred
- List ALL mistakes you find in the transcript (grammar errors, awkward word choices, pronunciation issues, fluency problems)
- Be specific about what is wrong and where it appears in the transcript
- Provide concrete examples for every point you make
- Use quotation marks to show exactly what the student said
""")
    
    # Add overall band
    overall_band = context.get("overallBand")
    if overall_band is not None:
        prompt_parts.append(f"\nOverall IELTS Band Score: {overall_band}")
    else:
        prompt_parts.append("\nOverall IELTS Band Score: Not available")
    
    # Add per-part information
    for part_data in context["parts"]:
        part_num = part_data["n"]
        bands = part_data["bands"]
        scores = part_data["scores"]
        problem_words = part_data["problemWords"]
        stats = part_data["stats"]
        kb = part_data["kb"]
        question = part_data.get("question", "")
        transcript = part_data.get("transcript", "")
        
        # Show all questions and transcripts for this part
        prompt_parts.append(f"\n--- Part {part_num} ---")
        
        # Count how many questions are actually in the combined transcript
        num_questions_in_transcript = len([t for t in transcript.split('\n\n') if t.strip().startswith('Question')]) if transcript else 0
        if num_questions_in_transcript == 0:
            num_questions_in_transcript = 1  # Fallback if format is different
        
        # Show question list if multiple questions
        if " | " in question:
            # Multiple questions (Part 1 or 3)
            questions_list = question.split(" | ")
            prompt_parts.append(f"Questions ({len(questions_list)} total):")
            for idx, q in enumerate(questions_list, 1):
                prompt_parts.append(f"  {idx}. {q}")
        else:
            # Single question (Part 2)
            prompt_parts.append(f"Question: {question}")
        
        # Count actual questions in transcript using regex for accuracy
        import re
        question_matches = re.findall(r'Question\s+(\d+):', transcript) if transcript else []
        actual_question_numbers = sorted([int(q) for q in set(question_matches)]) if question_matches else []
        
        # Show ALL transcripts from all questions in this part
        prompt_parts.append(f"\n>>> CRITICAL: This part contains {num_questions_in_transcript} question(s). You MUST analyze ALL transcripts below and identify EVERY mistake from ALL questions.")
        
        if actual_question_numbers:
            prompt_parts.append(
                f">>> VERIFICATION: I can see the following question numbers in the transcripts: {actual_question_numbers}. "
                f"You MUST analyze mistakes from ALL of these questions."
            )
        
        prompt_parts.append(f"\nAll Transcripts from Part {part_num} (analyze ALL of them for mistakes):")
        prompt_parts.append(f"{transcript}")
        
        # Add explicit question list if multiple questions
        if num_questions_in_transcript > 1:
            if actual_question_numbers:
                prompt_parts.append(
                    f"\n>>> EXPLICIT QUESTION LIST: This part has {num_questions_in_transcript} questions numbered: {actual_question_numbers}. "
                    f"You MUST analyze mistakes from Questions {', '.join(map(str, actual_question_numbers))}. "
                    f"DO NOT skip any question! Your feedback MUST reference mistakes from at least {min(5, num_questions_in_transcript)} different questions, preferably all {num_questions_in_transcript}."
                )
            else:
                prompt_parts.append(
                    f"\n>>> EXPLICIT QUESTION LIST: This part has {num_questions_in_transcript} questions. "
                    f"You MUST analyze mistakes from ALL {num_questions_in_transcript} questions. "
                    f"DO NOT skip any question!"
                )
        
        prompt_parts.append(f"\n>>> REMINDER: You MUST identify and quote EVERY mistake, error, awkward phrase, and area for improvement from ALL the transcripts above.")
        prompt_parts.append(f">>> If you see multiple 'Question X:' sections above, you MUST analyze mistakes from EACH question, not just the first one or two.")
        prompt_parts.append(f">>> Do NOT skip any mistakes from any question!")
        
        if part_num == 1:
            prompt_parts.append(f">>> FOR PART 1: You MUST analyze mistakes from ALL 10 questions (Questions 1, 2, 3, 4, 5, 6, 7, 8, 9, and 10).")
            prompt_parts.append(f">>> Count the 'Question X:' sections above - there should be exactly 10. Analyze EVERY ONE.")
            prompt_parts.append(f">>> Your feedback MUST reference mistakes from at least Questions 1-7, preferably all 10 questions. DO NOT only mention Questions 1 and 2!")
        elif part_num == 3:
            prompt_parts.append(f">>> FOR PART 3: You MUST analyze mistakes from ALL 5 questions (Questions 1, 2, 3, 4, and 5).")
            prompt_parts.append(f">>> Count the 'Question X:' sections above - there should be exactly 5. Analyze EVERY ONE.")
            prompt_parts.append(f">>> Your feedback MUST reference mistakes from at least Questions 1-4, preferably all 5 questions. DO NOT only mention Questions 1 and 2!")
        
        prompt_parts.append(f">>> When providing feedback, mention which question number each mistake came from (e.g., 'In Question 3, you said...' or 'Question 7 contains...').")
        prompt_parts.append(f">>> IMPORTANT: Your feedback should show variety - reference mistakes from different questions throughout your feedback, not just the first few.")
        
        # CRITICAL: Emphasize transcript analysis right after showing transcript
        prompt_parts.append(f"\n>>> CRITICAL INSTRUCTION FOR THIS PART:")
        prompt_parts.append(f"  You MUST analyze ALL transcripts above (from ALL questions in this part) and:")
        prompt_parts.append(f"  1. Identify EVERY mistake, error, awkward phrase, and area for improvement from ALL transcripts")
        prompt_parts.append(f"  2. For EACH mistake, quote the exact phrase or sentence from the transcript where it occurred")
        if num_questions_in_transcript > 1:
            prompt_parts.append(f"  3. Since there are {num_questions_in_transcript} questions, you MUST analyze mistakes from Question 1, Question 2, AND Question {num_questions_in_transcript}")
            prompt_parts.append(f"  4. For each mistake, clearly indicate which question it came from (e.g., 'In Question 1, you said...' or 'In Question 2, the phrase...')")
            prompt_parts.append(f"  5. DO NOT only analyze Question 1 - you MUST find mistakes in ALL questions")
            prompt_parts.append(f"  6. Explain what is wrong with each quoted example")
            prompt_parts.append(f"  7. Provide specific suggestions for improvement based on ALL the actual mistakes found from ALL questions")
        else:
            prompt_parts.append(f"  3. Explain what is wrong with each quoted example")
            prompt_parts.append(f"  4. Provide specific suggestions for improvement based on ALL the actual mistakes found")
        prompt_parts.append(f"  DO NOT skip any mistakes - you MUST identify and quote EVERY error from ALL transcripts above.")
        prompt_parts.append(f"  DO NOT give generic feedback - you MUST quote specific examples from the transcripts above.")
        
        # Add IELTS bands (ground truth)
        prompt_parts.append(f"\nIELTS Bands (from Azure - DO NOT CHANGE):")
        prompt_parts.append(f"  Fluency & Coherence: {bands['fluency_coherence']}")
        prompt_parts.append(f"  Lexical Resource: {bands['lexical_resource']}")
        prompt_parts.append(f"  Grammatical Range & Accuracy: {bands['grammatical_range_accuracy']}")
        prompt_parts.append(f"  Pronunciation: {bands['pronunciation']}")
        prompt_parts.append(f"  Overall: {bands['overall']}")
        
        # Add overall scores (0-100)
        prompt_parts.append(f"\nAzure Scores (0-100):")
        prompt_parts.append(f"  Pronunciation: {scores['pronunciation']}")
        prompt_parts.append(f"  Accuracy: {scores['accuracy']}")
        prompt_parts.append(f"  Fluency: {scores['fluency']}")
        prompt_parts.append(f"  Prosody: {scores['prosody']}")
        prompt_parts.append(f"  Vocabulary: {scores['vocabulary']}")
        prompt_parts.append(f"  Grammar: {scores['grammar']}")
        prompt_parts.append(f"  Topic: {scores['topic']}")
        
        # Add problem words
        if problem_words:
            prompt_parts.append(f"\nProblem Words:")
            for pw in problem_words[:5]:  # Limit to first 5
                prompt_parts.append(f"  - '{pw.get('word', '')}': {pw.get('issue', '')} (accuracy: {pw.get('accuracy', 0):.2f})")
        else:
            prompt_parts.append(f"\nProblem Words: None")
        
        # Add stats
        prompt_parts.append(f"\nSpeech Statistics:")
        prompt_parts.append(f"  Duration: {stats['durationSeconds']:.1f} seconds")
        prompt_parts.append(f"  Words per minute: {stats['wordsPerMinute']:.1f}")
        prompt_parts.append(f"  Total words: {stats['wordCountTotal']}")
        prompt_parts.append(f"  Fillers: {stats['fillerCount']}")
        prompt_parts.append(f"  Longest pause: {stats['longestPauseSeconds']:.1f} seconds")
        
        # Add KB snippets
        has_kb = any(kb.get(criterion, []) for criterion in ["fluency", "vocab", "grammar", "pronunciation"])
        if has_kb:
            prompt_parts.append(f"\nKnowledge Base Tips (use as inspiration, do not copy verbatim):")
            for criterion in ["fluency", "vocab", "grammar", "pronunciation"]:
                kb_items = kb.get(criterion, [])
                if kb_items:
                    prompt_parts.append(f"  {criterion.capitalize()}:")
                    for kb_item in kb_items:
                        prompt_parts.append(f"    - {kb_item['title']}: {kb_item['body'][:150]}...")
    
    # Add explicit instruction about which parts to include (using simple part keys)
    parts_in_context = [str(p["n"]) for p in context["parts"]]
    prompt_parts.append(f"\n>>> CRITICAL: You MUST provide feedback for ALL of these parts: {', '.join(parts_in_context)}")
    prompt_parts.append(f">>> Do NOT skip any parts. Each part listed above must have feedback in your 'perPart' response.")
    prompt_parts.append(f">>> IMPORTANT: For parts with multiple questions (Part 1 and 3), your feedback must cover ALL mistakes from ALL questions in that part.")
    
    # CRITICAL SECTION: Instructions for overallComment
    prompt_parts.append(f"\n{'='*80}")
    prompt_parts.append(f">>> CRITICAL INSTRUCTIONS FOR overallComment (runFeedback.overallComment):")
    prompt_parts.append(f"{'='*80}")
    prompt_parts.append(f">>> You have now seen ALL parts ({', '.join(parts_in_context)}) with their transcripts, band scores, and problem words.")
    prompt_parts.append(f">>> Your task is to create COMPREHENSIVE overall feedback that:")
    prompt_parts.append(f">>> 1. Analyzes mistakes found across ALL parts' transcripts")
    prompt_parts.append(f">>> 2. Identifies the 4-5 most important patterns of errors (grammar, vocabulary, fluency, pronunciation)")
    prompt_parts.append(f">>> 3. Quotes specific examples from the transcripts (use quotation marks)")
    prompt_parts.append(f">>> 4. Shows corrections using 'wrong' → 'right' format")
    prompt_parts.append(f">>>")
    prompt_parts.append(f">>> The overallComment MUST be 150-300 words and follow this EXACT structure:")
    prompt_parts.append(f">>>")
    prompt_parts.append(f">>> [Encouraging opening 1-2 sentences acknowledging strengths]")
    prompt_parts.append(f">>> Top 4 actionable suggestions:")
    prompt_parts.append(f">>>")
    prompt_parts.append(f">>> 1. [Suggestion with quoted example and correction, e.g., 'Fix common collocations — practice changing \"just a paper\" → \"a piece of paper\"']")
    prompt_parts.append(f">>> 2. [Suggestion with quoted example and correction]")
    prompt_parts.append(f">>> 3. [Suggestion with quoted example and correction]")
    prompt_parts.append(f">>> 4. [Suggestion with quoted example and correction]")
    prompt_parts.append(f">>>")
    prompt_parts.append(f">>> [Closing encouraging sentence]")
    prompt_parts.append(f">>>")
    prompt_parts.append(f">>> DO NOT write brief summaries like 'Overall, your Azure-assigned IELTS band is X. You show...'")
    prompt_parts.append(f">>> DO NOT write generic advice without quoted examples")
    prompt_parts.append(f">>> YOU MUST write detailed, actionable feedback with specific quoted examples from the transcripts!")
    prompt_parts.append(f"{'='*80}")
    
    prompt = "\n".join(prompt_parts)
    
    logger.info(f"Generating feedback for Run {run.id} with {len(context['parts'])} parts: {parts_in_context}")
    
    # Step 3: Call LLM
    try:
        raw_response = client.generate(prompt)
    except Exception as e:
        logger.error(f"LLM call failed for Run {run.id}: {e}")
        raise
    
    # Step 4: Validate response
    try:
        validated_response = validate_final_feedback_json(raw_response)
    except Exception as e:
        logger.error(f"Feedback validation failed for Run {run.id}: {e}")
        logger.error(f"Raw response: {raw_response}")
        raise
    
    # Step 5: Verify all parts in context have feedback
    feedback_parts = set(validated_response.get("perPart", {}).keys())
    context_parts_set = set(parts_in_context)
    missing_parts = context_parts_set - feedback_parts
    
    if missing_parts:
        logger.warning(
            f"Run {run.id}: GPT response missing feedback for parts {missing_parts}. "
            f"Context had parts {parts_in_context}, but feedback only has {list(feedback_parts)}"
        )
        # This is a warning, not an error - we'll still return what we got
        # The regeneration logic should catch this and retry
    
    logger.info(
        f"Feedback generated successfully for Run {run.id}. "
        f"Parts in context: {parts_in_context}, Parts in feedback: {list(feedback_parts)}"
    )
    
    return validated_response

