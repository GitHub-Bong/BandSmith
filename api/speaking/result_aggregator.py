"""
Result aggregator for building /runs/{id}/result payload (v2.0 shape).

This module aggregates data from:
- PartAttempt.transcript_json["stats"] (speech statistics)
- EvaluationResult.eval_json (Azure summary with ielts_bands, overall_scores, problem_words)
- Run.final_feedback_json (GPT feedback per part + overall comment)

to build the v2.0 JSON response shape (docs/API.md v2.0).

AZ-4: Updated to read from Azure summary structure instead of old GPT-based eval_json.
"""

from typing import Any, Dict, List, Optional
import logging
from django.utils.timezone import localtime

from .models import Run, PartAttempt, EvaluationResult

logger = logging.getLogger(__name__)


def build_run_result_payload(run: Run) -> Dict[str, Any]:
    """
    Build the JSON payload for GET /runs/{id}/result, conforming to docs/API.md (v2.0).

    Uses:
    - EvaluationResult.eval_json (Azure summary per part):
        {
          "transcript": str,
          "overall_scores": { ... },  # 0-100 scores
          "ielts_bands": { ... },     # 0-9 bands
          "problem_words": [ ... ],
          "meta": { "question": str, "duration_seconds": number }
        }
    - Run.final_feedback_json (GPT explanation per part + overall comment)
    - PartAttempt.transcript_json["stats"] (duration, WPM, etc.)

    Returns:
    {
      "overallBand": float | null,
      "parts": [ ... ],
      "runFeedback": { "overallComment": str | null },
      "updatedAt": "ISO8601"
    }

    Notes:
    - Azure summary is the source for bands (ielts_bands).
    - Issues are derived from band magnitudes or tags (if present in Azure summary).
    - Stats are from transcript_json.stats.
    - Feedback is from Run.final_feedback_json (GPT explanation).
    - If eval_json is missing or doesn't have Azure structure, part is skipped.
    """
    # Query all PartAttempts with EvaluationResult for this Run
    # Use filter to ensure we only get parts that have been evaluated
    part_attempts = (
        run.part_attempts
        .filter(evaluation_result__isnull=False)
        .select_related('evaluation_result')
        .order_by('part_number', 'question_index')
    )
    
    parts_list: List[Dict[str, Any]] = []
    overall_bands: List[float] = []
    latest_update = run.updated_at or run.created_at
    
    # Load run-level feedback (may be None)
    final_feedback = run.final_feedback_json or {}
    per_part_feedback = final_feedback.get("perPart") or {}
    run_feedback_obj = final_feedback.get("runFeedback") or {}
    run_overall_comment = run_feedback_obj.get("overallComment")
    
    # Group PartAttempts by part_number to aggregate multiple questions per part
    from collections import defaultdict
    parts_dict = defaultdict(list)
    
    for part_attempt in part_attempts:
        eval_result = part_attempt.evaluation_result
        if not eval_result or not eval_result.eval_json:
            continue
        
        azure = eval_result.eval_json or {}
        if "ielts_bands" not in azure:
            logger.warning(
                f"PartAttempt {part_attempt.id} (Part {part_attempt.part_number}) has EvaluationResult "
                f"but eval_json missing 'ielts_bands' key. Keys: {list(azure.keys())}"
            )
            continue
        
        parts_dict[part_attempt.part_number].append({
            'part_attempt': part_attempt,
            'eval_result': eval_result,
            'azure': azure
        })
    
    # Process each part, aggregating all questions
    for part_number in sorted(parts_dict.keys()):
        part_attempts_list = parts_dict[part_number]
        
        # Aggregate data from all questions in this part
        bands_list = []
        scores_list = []
        issues_list = []
        stats_list = []
        
        def derive_issues_for_criterion(key: str, band: Optional[float], tags_src: Dict) -> List[str]:
            """Derive issues list for a criterion based on tags or band value."""
            # Check if tags exist for this criterion
            if key in tags_src:
                return tags_src.get(key) or []
            
            # Fallback: derive from band value
            if band is None:
                return []
            
            issues = []
            if band < 6.0:
                issues.append("needs_improvement")
            elif band >= 7.0:
                issues.append("strength")
            
            return issues
        
        for item in part_attempts_list:
            part_attempt = item['part_attempt']
            azure = item['azure']
            eval_result = item['eval_result']
            
            # Ensure the question and question_index in eval_json match the PartAttempt
            # This fixes the issue where questions might be out of order
            needs_update = False
            if "meta" not in azure:
                azure["meta"] = {}
            
            if part_attempt.bank_item:
                correct_question = part_attempt.bank_item.text
                # Update the meta.question in eval_json if it doesn't match
                if azure["meta"].get("question") != correct_question:
                    logger.info(
                        f"PartAttempt {part_attempt.id}: Updating question in eval_json from "
                        f"'{azure.get('meta', {}).get('question', '')[:50]}...' to "
                        f"'{correct_question[:50]}...'"
                    )
                    azure["meta"]["question"] = correct_question
                    needs_update = True
            
            # Ensure question_index is set in meta (for alignment with PartAttempt.question_index)
            if azure["meta"].get("question_index") != part_attempt.question_index:
                azure["meta"]["question_index"] = part_attempt.question_index
                needs_update = True
            
            if needs_update:
                # Save the updated eval_json back to the database
                eval_result.eval_json = azure
                eval_result.save(update_fields=['eval_json'])
            
            bands_src = azure.get("ielts_bands", {}) or {}
            
            # Extract bands
            bands = {
                "fluency": bands_src.get("fluency_coherence"),
                "vocab": bands_src.get("lexical_resource"),
                "grammar": bands_src.get("grammatical_range_accuracy"),
                "pronunciation": bands_src.get("pronunciation"),
                "overall": bands_src.get("overall"),
            }
            bands_list.append(bands)
            
            # Extract issues
            tags_src = azure.get("tags") or {}
            issues = {
                "fluency": derive_issues_for_criterion("fluency", bands["fluency"], tags_src),
                "vocab": derive_issues_for_criterion("vocab", bands["vocab"], tags_src),
                "grammar": derive_issues_for_criterion("grammar", bands["grammar"], tags_src),
                "pronunciation": derive_issues_for_criterion("pronunciation", bands["pronunciation"], tags_src),
            }
            issues_list.append(issues)
            
            # Extract stats
            stats_src = (part_attempt.transcript_json or {}).get("stats", {}) or {}
            stats = {
                "durationSeconds": stats_src.get("duration_seconds"),
                "wordCountTotal": stats_src.get("word_count_total"),
                "wordCountProper": stats_src.get("word_count_proper"),
                "wordsPerMinute": stats_src.get("words_per_minute"),
                "fillerCount": stats_src.get("filler_count"),
                "longestPauseSeconds": stats_src.get("pause_longest_seconds"),
            }
            stats_list.append(stats)
            
            # Update latest_update if this result is newer
            if eval_result.created_at and eval_result.created_at > latest_update:
                latest_update = eval_result.created_at
        
        # Calculate averages for bands
        num_questions = len(bands_list)
        if num_questions == 0:
            continue
        
        avg_bands = {
            "fluency": sum(b["fluency"] for b in bands_list if b["fluency"] is not None) / num_questions if any(b["fluency"] is not None for b in bands_list) else None,
            "vocab": sum(b["vocab"] for b in bands_list if b["vocab"] is not None) / num_questions if any(b["vocab"] is not None for b in bands_list) else None,
            "grammar": sum(b["grammar"] for b in bands_list if b["grammar"] is not None) / num_questions if any(b["grammar"] is not None for b in bands_list) else None,
            "pronunciation": sum(b["pronunciation"] for b in bands_list if b["pronunciation"] is not None) / num_questions if any(b["pronunciation"] is not None for b in bands_list) else None,
            "overall": sum(b["overall"] for b in bands_list if b["overall"] is not None) / num_questions if any(b["overall"] is not None for b in bands_list) else None,
        }
        
        # Round bands to nearest 0.5
        for key in avg_bands:
            if avg_bands[key] is not None:
                avg_bands[key] = round(avg_bands[key] * 2) / 2.0
        
        # Collect overall band for run-level averaging
        if avg_bands["overall"] is not None:
            overall_bands.append(avg_bands["overall"])
        
        # Combine issues from all questions (union of all issues)
        combined_issues = {
            "fluency": list(set(issue for issues_dict in issues_list for issue in issues_dict["fluency"])),
            "vocab": list(set(issue for issues_dict in issues_list for issue in issues_dict["vocab"])),
            "grammar": list(set(issue for issues_dict in issues_list for issue in issues_dict["grammar"])),
            "pronunciation": list(set(issue for issues_dict in issues_list for issue in issues_dict["pronunciation"])),
        }
        
        # Aggregate stats: sum for totals, average for rates, max for longest pause
        aggregated_stats = {
            "durationSeconds": sum(s["durationSeconds"] or 0 for s in stats_list),
            "wordCountTotal": sum(s["wordCountTotal"] or 0 for s in stats_list),
            "wordCountProper": sum(s["wordCountProper"] or 0 for s in stats_list),
            "fillerCount": sum(s["fillerCount"] or 0 for s in stats_list),
            "longestPauseSeconds": max((s["longestPauseSeconds"] or 0 for s in stats_list), default=0),
        }
        
        # Calculate average words per minute (weighted by duration)
        total_duration = aggregated_stats["durationSeconds"]
        if total_duration > 0:
            total_words = aggregated_stats["wordCountTotal"]
            aggregated_stats["wordsPerMinute"] = (total_words / total_duration) * 60.0
        else:
            # Fallback: average of individual WPM values
            wpm_values = [s["wordsPerMinute"] or 0 for s in stats_list if s["wordsPerMinute"] is not None]
            aggregated_stats["wordsPerMinute"] = sum(wpm_values) / len(wpm_values) if wpm_values else None
        
        # Get feedback (same for all questions in this part)
        part_key = str(part_number)
        per_part = per_part_feedback.get(part_key) or {}
        
        # Support both shapes: perPart["1"]["feedback"] or perPart["1"] directly
        per_part_fb = per_part.get("feedback") or per_part
        
        # Extract feedback - handle both string format and object format
        feedback = {}
        for criterion in ["fluency", "vocab", "grammar", "pronunciation"]:
            fb_value = per_part_fb.get(criterion)
            if fb_value:
                # If it's a string, use it directly
                if isinstance(fb_value, str):
                    feedback[criterion] = fb_value
                # If it's an object with mistakes/suggestions, convert to string
                elif isinstance(fb_value, dict):
                    mistakes = fb_value.get("mistakes", [])
                    suggestions = fb_value.get("suggestions", [])
                    parts = []
                    if mistakes:
                        parts.append("Mistakes: " + "; ".join(mistakes))
                    if suggestions:
                        parts.append("Suggestions: " + "; ".join(suggestions))
                    feedback[criterion] = "\n".join(parts) if parts else None
                else:
                    feedback[criterion] = None
            else:
                feedback[criterion] = None
        
        # Log for debugging
        has_feedback = any(feedback.values())
        logger.info(
            f"Part {part_number}: Extracted feedback from key '{part_key}'. "
            f"Has feedback: {has_feedback}, "
            f"Feedback keys with content: {[k for k, v in feedback.items() if v]}, "
            f"Available keys in perPart: {list(per_part_feedback.keys())}, "
            f"per_part structure: {list(per_part.keys()) if per_part else 'empty'}"
        )
        
        # Log for debugging
        logger.debug(
            f"Part {part_number}: Aggregated {num_questions} question(s). "
            f"Average overall band: {avg_bands['overall']}, "
            f"Feedback available: {any(feedback.values())}"
        )
        
        # Assemble part entry (one per part, not per question)
        parts_list.append({
            "n": part_number,
            "bands": avg_bands,
            "issues": combined_issues,
            "stats": aggregated_stats,
            "feedback": feedback,
        })
    
    # After iterating, compute overallBand
    if overall_bands:
        overall_band_raw = sum(overall_bands) / len(overall_bands)
        # Round to nearest 0.5
        overall_band = round(overall_band_raw * 2) / 2.0
    else:
        overall_band = None
    
    # Compute updatedAt
    updated = latest_update
    updated_iso = localtime(updated).isoformat()
    
    # Return final payload
    return {
        "overallBand": overall_band,
        "parts": parts_list,
        "runFeedback": {
            "overallComment": run_overall_comment,
        },
        "updatedAt": updated_iso,
    }

