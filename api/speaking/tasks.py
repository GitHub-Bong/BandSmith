"""
Celery tasks for async audio scoring.
"""
import logging
from celery import shared_task
from django.db import transaction
from .models import Run, PartAttempt, EvaluationResult, BankItem
from .storage import generate_presigned_get
from .services.responses_api import score
from .stt_providers.rev_adapter import transcribe_to_srt
from .transcript import parse_srt_to_transcript_json
from .evaluation_adapter import score_part_attempt  # Deprecated: kept for reference, not used in AZ-2+
from .llm_clients import OpenAIEvaluationClient, OpenAIFeedbackClient
from .feedback_adapter import generate_final_feedback_for_run
from .azure_adapter import assess_speaking

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=5)
def score_audio(self, part_attempt_id: str):
    """
    Score audio for a PartAttempt.
    
    Args:
        part_attempt_id: UUID of the PartAttempt to score
    """
    try:
        # Fetch PartAttempt
        try:
            part_attempt = PartAttempt.objects.get(id=part_attempt_id)
        except PartAttempt.DoesNotExist:
            logger.error(f"PartAttempt {part_attempt_id} not found")
            return
        
        # Check if object_key exists
        if not part_attempt.object_key:
            logger.error(f"PartAttempt {part_attempt_id} has no object_key")
            part_attempt.status = 'FAILED'
            part_attempt.save()
            return
        
        # Update status to SCORING
        part_attempt.status = 'SCORING'
        part_attempt.save()
        
        # Generate presigned GET URL for the audio
        # Use internal endpoint since Celery worker runs in Docker and needs to access minio service
        try:
            audio_url = generate_presigned_get(part_attempt.object_key, expires_in=3600, use_internal_endpoint=True)
        except Exception as e:
            logger.error(f"Error generating presigned GET URL for {part_attempt_id}: {e}")
            part_attempt.status = 'FAILED'
            part_attempt.save()
            raise
        
        # Step 1: Get the question text from PartAttempt's bank_item
        question_text = None
        
        if part_attempt.bank_item:
            # Use the question that was assigned when PartAttempt was created
            question_text = part_attempt.bank_item.text
            logger.info(f"Using assigned question from BankItem {part_attempt.bank_item.id} for PartAttempt {part_attempt_id}")
        else:
            # Fallback: Get a random question (for backward compatibility with existing PartAttempts)
            part_type_map = {1: 'PART1', 2: 'PART2', 3: 'PART3'}
            part_type = part_type_map.get(part_attempt.part_number)
            
            if not part_type:
                logger.error(f"Invalid part_number {part_attempt.part_number} for PartAttempt {part_attempt_id}")
                part_attempt.status = 'FAILED'
                part_attempt.save()
                return
            
            try:
                bank_item = BankItem.objects.filter(
                    type=part_type,
                    status='APPROVED'
                ).order_by('?').first()  # Random selection
                
                if not bank_item:
                    # Fallback to any question (including DRAFT) if no APPROVED exists
                    bank_item = BankItem.objects.filter(type=part_type).first()
                
                if not bank_item:
                    logger.error(f"No BankItem found for part {part_attempt.part_number} (type {part_type})")
                    part_attempt.status = 'FAILED'
                    part_attempt.save()
                    return
                
                question_text = bank_item.text
                # Store the selected question for future reference
                part_attempt.bank_item = bank_item
                part_attempt.save(update_fields=['bank_item'])
                logger.info(f"Selected and stored random question from BankItem {bank_item.id} for PartAttempt {part_attempt_id}")
            except Exception as e:
                logger.error(f"Error fetching BankItem for PartAttempt {part_attempt_id}: {e}")
                part_attempt.status = 'FAILED'
                part_attempt.save()
                return
        
        # Step 2: Verify audio file exists and is accessible
        try:
            # Check if requests is available before trying to download
            try:
                import requests
                logger.info(f"requests library available: {requests.__version__}")
            except ImportError:
                logger.error("requests library is NOT available - cannot download audio")
                raise ImportError("requests library is required for LIVE mode. Install with: pip install requests")
            
            # Verify audio URL is accessible
            logger.info(f"Verifying audio URL is accessible: {audio_url[:80]}...")
            resp = requests.head(audio_url, timeout=10)
            if resp.status_code == 200:
                logger.info(f"Audio file exists and is accessible (size: {resp.headers.get('Content-Length', 'unknown')} bytes)")
            else:
                logger.warning(f"Audio URL returned status {resp.status_code}, but continuing anyway")
        except Exception as e:
            logger.error(f"Error verifying audio file: {e}")
            # Don't fail here - let Azure adapter handle it
        
        # Step 3: Call Azure Pronunciation Assessment adapter (AZ-5 LIVE)
        # Pass object_key for direct S3 download (more reliable than presigned URLs in Docker)
        try:
            logger.info(f"Calling Azure assessment for PartAttempt {part_attempt_id}")
            azure_summary = assess_speaking(
                audio_url, 
                question_text, 
                object_key=part_attempt.object_key,
                part_number=part_attempt.part_number,
                question_index=part_attempt.question_index
            )
            logger.info(f"Azure assessment completed for PartAttempt {part_attempt_id}")
        except Exception as e:
            # Log and mark FAILED
            logger.exception("Azure assessment failed for part %s: %s", part_attempt_id, e)
            part_attempt.status = 'FAILED'
            part_attempt.save(update_fields=["status"])
            # Check if this is a retryable error
            if self.request.retries < self.max_retries:
                import random
                countdown = 2 ** self.request.retries + random.randint(0, 10)
                logger.info(f"Retrying Azure assessment for {part_attempt_id} in {countdown} seconds")
                raise self.retry(exc=e, countdown=countdown)
            else:
                # Max retries reached - create minimal evaluation result so result page can display failure
                logger.warning(f"Max retries reached for {part_attempt_id}. Creating minimal evaluation result.")
                try:
                    from .azure_summary import build_azure_summary_from_scores
                    # Create minimal summary with zero scores to indicate failure
                    error_message = str(e)
                    minimal_summary = build_azure_summary_from_scores(
                        transcript="",  # No transcript available
                        scores={
                            "pronunciation": 0,
                            "accuracy": 0,
                            "fluency": 0,
                            "prosody": 0,
                            "vocabulary": 0,
                            "grammar": 0,
                            "topic": 0,
                        },
                        question=question_text or "Unknown question",
                        duration_seconds=0.0,
                        problem_words=[],
                        part_number=part_attempt.part_number,
                        question_index=part_attempt.question_index,
                    )
                    # Add error info to meta
                    minimal_summary["meta"]["error"] = error_message
                    
                    # Create EvaluationResult with minimal data
                    with transaction.atomic():
                        evaluation_result, created = EvaluationResult.objects.get_or_create(
                            part_attempt=part_attempt,
                            defaults={
                                'fc': 0.0,
                                'lr': 0.0,
                                'gra': 0.0,
                                'prn': 0.0,
                                'overall': 0.0,
                                'tips': [f"Assessment failed: {error_message}"],
                                'eval_json': minimal_summary,
                            }
                        )
                        if not created:
                            evaluation_result.fc = 0.0
                            evaluation_result.lr = 0.0
                            evaluation_result.gra = 0.0
                            evaluation_result.prn = 0.0
                            evaluation_result.overall = 0.0
                            evaluation_result.tips = [f"Assessment failed: {error_message}"]
                            evaluation_result.eval_json = minimal_summary
                            evaluation_result.save()
                        
                        # Update PartAttempt status to DONE (even though it failed, we have a result)
                        part_attempt.status = 'DONE'
                        part_attempt.save()
                    
                    logger.info(f"Created minimal evaluation result for failed PartAttempt {part_attempt_id}")
                except Exception as create_error:
                    logger.error(f"Failed to create minimal evaluation result for {part_attempt_id}: {create_error}")
                
                return
        
        # Step 4: Populate PartAttempt.transcript_json from Azure summary
        try:
            # Extract transcript and stats from Azure summary
            transcript = azure_summary.get("transcript", "")
            duration_seconds = azure_summary.get("meta", {}).get("duration_seconds", 0.0)
            
            # Calculate word count from transcript
            word_count_total = len(transcript.split()) if transcript else 0
            
            # Calculate words per minute
            words_per_minute = (word_count_total / duration_seconds * 60.0) if duration_seconds > 0 else 0.0
            
            # Build transcript_json structure
            # Note: Azure summary doesn't provide segments or filler analysis,
            # so we populate minimal stats from the summary
            transcript_json = {
                "segments": [],  # Azure doesn't provide segment-level data in summary
                "full_transcript_raw": transcript,
                "stats": {
                    "duration_seconds": duration_seconds,
                    "word_count_total": word_count_total,
                    "word_count_proper": word_count_total,  # Azure doesn't distinguish fillers
                    "words_per_minute": words_per_minute,
                    "filler_count": 0,  # Not available from Azure summary
                    "fillers_breakdown": {},
                    "pause_longest_seconds": 0.0,  # Not available from Azure summary
                    "pause_over_threshold_count": 0
                }
            }
            
            part_attempt.transcript_json = transcript_json
            part_attempt.save()
            logger.info(
                f"Saved transcript_json for PartAttempt {part_attempt_id} "
                f"(transcript_length={len(transcript)}, "
                f"duration={duration_seconds:.2f}s, "
                f"wpm={words_per_minute:.1f})"
            )
        except Exception as e:
            logger.error(f"Error populating transcript_json for {part_attempt_id}: {e}")
            # Continue anyway - transcript_json is not critical for evaluation
        
        # Step 4: Save evaluation results (Azure summary in eval_json)
        with transaction.atomic():
            # Extract IELTS bands from Azure summary for backward compatibility with legacy fields
            ielts_bands = azure_summary.get("ielts_bands", {})
            fluency_band = ielts_bands.get("fluency_coherence", 0.0)
            vocab_band = ielts_bands.get("lexical_resource", 0.0)
            grammar_band = ielts_bands.get("grammatical_range_accuracy", 0.0)
            pronunciation_band = ielts_bands.get("pronunciation", 0.0)
            overall_band = ielts_bands.get("overall", 0.0)
            
            # Create or update EvaluationResult
            # Store Azure summary in eval_json (AZ-2)
            evaluation_result, created = EvaluationResult.objects.get_or_create(
                part_attempt=part_attempt,
                defaults={
                    # Legacy fields (for backward compatibility)
                    'fc': fluency_band,
                    'lr': vocab_band,
                    'gra': grammar_band,
                    'prn': pronunciation_band,
                    'overall': overall_band,
                    'tips': [],  # Tips will be generated from issues in P2-5
                    # Azure summary stored in eval_json (AZ-2)
                    'eval_json': azure_summary,
                }
            )
            
            if not created:
                # Update existing result
                evaluation_result.fc = fluency_band
                evaluation_result.lr = vocab_band
                evaluation_result.gra = grammar_band
                evaluation_result.prn = pronunciation_band
                evaluation_result.overall = overall_band
                evaluation_result.eval_json = azure_summary  # Store Azure summary
                evaluation_result.save()
            
            # Update PartAttempt status to DONE
            part_attempt.status = 'DONE'
            part_attempt.save()
        
        logger.info(
            f"Successfully scored PartAttempt {part_attempt_id} "
            f"(run_id={part_attempt.run.id}, part={part_attempt.part_number})"
        )
        
        # Step 6: Check if all parts are done and update run status
        # Refresh run from database to get latest state
        # Use select_for_update to prevent race conditions
        with transaction.atomic():
            run = Run.objects.select_for_update().get(id=part_attempt.run.id)
            
            # Check if all parts (1, 2, 3) have at least one completed attempt
            parts_with_done = PartAttempt.objects.filter(
                run=run,
                status='DONE'
            ).values_list('part_number', flat=True).distinct()
            
            parts_set = set(parts_with_done)
            required_parts = {1, 2, 3}
            
            # If all 3 parts have at least one completed attempt, mark run as COMPLETED
            if parts_set >= required_parts and run.status != 'COMPLETED':
                run.status = 'COMPLETED'
                run.save(update_fields=['status'])
                logger.info(f"Marked Run {run.id} as COMPLETED (all parts done)")
            
            # Enqueue run-level feedback generation
            maybe_enqueue_run_feedback(run)
        
    except Exception as e:
        logger.error(f"Unexpected error in score_audio for {part_attempt_id}: {e}", exc_info=True)
        # Try to mark as failed if we can
        try:
            part_attempt = PartAttempt.objects.get(id=part_attempt_id)
            part_attempt.status = 'FAILED'
            part_attempt.save()
        except:
            pass
        
        # Retry if we haven't exceeded max retries
        if self.request.retries < self.max_retries:
            import random
            countdown = 2 ** self.request.retries + random.randint(0, 10)
            raise self.retry(exc=e, countdown=countdown)
        else:
            raise


def maybe_enqueue_run_feedback(run: Run):
    """
    Enqueue feedback generation if appropriate.
    
    Rules for v2.0:
    - If run.final_feedback_json is empty AND at least one EvaluationResult exists,
      enqueue generate_run_feedback_task(run.id).
    - If run.final_feedback_json exists, check if all parts (1, 2, 3) have evaluation results.
      If yes and feedback is incomplete (missing some parts), regenerate feedback.
    
    Args:
        run: Run instance to check and potentially enqueue feedback for
    """
    # Refresh run from database to ensure we have latest state
    run.refresh_from_db()
    
    # Count parts with evaluation results
    parts_with_results = PartAttempt.objects.filter(
        run=run,
        evaluation_result__isnull=False
    ).values_list('part_number', flat=True).distinct()
    
    parts_with_results_set = set(parts_with_results)
    
    logger.info(
        f"maybe_enqueue_run_feedback called for Run {run.id}. "
        f"Parts with results: {sorted(parts_with_results_set)}, "
        f"Has feedback: {run.final_feedback_json is not None}"
    )
    
    # Check if feedback exists and if it's complete
    if run.final_feedback_json:
        per_part_feedback = run.final_feedback_json.get("perPart", {})
        feedback_parts = set(int(k) for k in per_part_feedback.keys() if k.isdigit())
        
        missing_parts = parts_with_results_set - feedback_parts
        
        # If we have more parts with results than parts with feedback, regenerate
        if missing_parts:
            logger.warning(
                f"Run {run.id} has new parts with results ({sorted(parts_with_results_set)}) "
                f"but feedback only covers {sorted(feedback_parts)}. "
                f"Missing parts: {sorted(missing_parts)}. Regenerating feedback."
            )
            # Clear existing feedback to trigger regeneration
            run.final_feedback_json = None
            run.save(update_fields=["final_feedback_json"])
            logger.info(f"Cleared existing feedback for Run {run.id}")
        else:
            logger.info(
                f"Run {run.id} already has complete feedback "
                f"(parts with results: {sorted(parts_with_results_set)}, "
                f"feedback covers: {sorted(feedback_parts)}). Skipping enqueue."
            )
            return
    
    # Enqueue if we have at least one part with results
    if parts_with_results_set:
        # Add a delay to allow other parts to complete before generating feedback
        # This helps when Parts 2 and 3 complete close together
        # Delay: 15 seconds to give time for other parts to finish
        delay_seconds = 15
        
        logger.warning(
            f"Enqueuing feedback generation for Run {run.id} "
            f"(parts with results: {sorted(parts_with_results_set)}) "
            f"with {delay_seconds}s delay to allow other parts to complete"
        )
        try:
            # Use apply_async with countdown to delay execution
            generate_run_feedback_task.apply_async(
                args=[str(run.id)],
                countdown=delay_seconds
            )
            logger.info(
                f"Feedback generation task enqueued successfully for Run {run.id} "
                f"(will execute in {delay_seconds} seconds)"
            )
        except Exception as e:
            logger.error(
                f"Failed to enqueue feedback generation task for Run {run.id}: {e}",
                exc_info=True
            )
            # Fallback: Try immediate execution if async enqueue fails
            logger.warning(f"Falling back to immediate execution for Run {run.id}")
            try:
                generate_run_feedback_task.delay(str(run.id))
                logger.info(f"Feedback generation task enqueued (immediate) for Run {run.id}")
            except Exception as e2:
                logger.error(
                    f"Failed to enqueue feedback generation task (immediate) for Run {run.id}: {e2}",
                    exc_info=True
                )
    else:
        logger.debug(f"Run {run.id} has no evaluation results yet, skipping feedback enqueue")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_run_feedback_task(self, run_id: str):
    """
    Celery task: generate final feedback for a Run using GPT + KB.
    
    Args:
        run_id: UUID string of the Run to generate feedback for
    """
    try:
        run = Run.objects.select_related("user").get(id=run_id)
    except Run.DoesNotExist:
        logger.error(f"Run {run_id} not found, cannot generate feedback")
        return
    
    # Note: We allow regeneration if maybe_enqueue_run_feedback cleared final_feedback_json
    # This happens when new parts complete after initial feedback generation
    
    try:
        # Refresh run to get latest state
        run.refresh_from_db()
        
        # Verify which parts have evaluation results before generating
        parts_with_results = PartAttempt.objects.filter(
            run=run,
            evaluation_result__isnull=False
        ).values_list('part_number', flat=True).distinct()
        
        logger.info(
            f"Generating feedback for Run {run_id}. "
            f"Parts with evaluation results: {sorted(parts_with_results)}"
        )
        
        client = OpenAIFeedbackClient()
        feedback_json = generate_final_feedback_for_run(run, client)
        # validate_final_feedback_json is already called inside adapter
        
        # Verify feedback includes all parts
        feedback_parts = set(
            int(k) for k in feedback_json.get("perPart", {}).keys()
            if k.isdigit()
        )
        parts_set = set(parts_with_results)
        
        if feedback_parts != parts_set:
            logger.warning(
                f"Run {run_id}: Feedback generation mismatch! "
                f"Parts with results: {sorted(parts_set)}, "
                f"Parts in feedback: {sorted(feedback_parts)}. "
                f"Missing: {sorted(parts_set - feedback_parts)}"
            )
            
            # If we're missing parts, check if new parts completed while we were generating
            # Re-check parts with results NOW (in case Part 2/3 completed during generation)
            current_parts_with_results = set(
                PartAttempt.objects.filter(
                    run=run,
                    evaluation_result__isnull=False
                ).values_list('part_number', flat=True).distinct()
            )
            
            if current_parts_with_results != parts_set:
                logger.warning(
                    f"Run {run_id}: New parts completed during feedback generation! "
                    f"Original: {sorted(parts_set)}, Now: {sorted(current_parts_with_results)}. "
                    f"Will need to regenerate."
                )
                # Don't save incomplete feedback - let it regenerate
                # Clear feedback so maybe_enqueue_run_feedback will trigger again
                run.final_feedback_json = None
                run.save(update_fields=["final_feedback_json"])
                
                # Retry after a short delay to allow all parts to complete
                if self.request.retries < self.max_retries:
                    logger.info(f"Retrying feedback generation for Run {run_id} after 30s to include all parts")
                    raise self.retry(countdown=30)
                else:
                    logger.error(
                        f"Run {run_id}: Max retries reached. "
                        f"Feedback incomplete (missing parts: {sorted(current_parts_with_results - feedback_parts)})"
                    )
                    # Save what we have, but log the issue
                    with transaction.atomic():
                        run.final_feedback_json = feedback_json
                        run.save(update_fields=["final_feedback_json"])
                    return
            else:
                # GPT didn't include all parts even though they exist
                # This shouldn't happen with our enhanced prompt, but handle it
                logger.error(
                    f"Run {run_id}: GPT response missing parts even though they exist. "
                    f"This may indicate a prompt issue."
                )
                # Save what we have - user can manually regenerate
                with transaction.atomic():
                    run.final_feedback_json = feedback_json
                    run.save(update_fields=["final_feedback_json"])
                return
        else:
            logger.info(
                f"Run {run_id}: Feedback successfully includes all parts: {sorted(feedback_parts)}"
            )
        
        with transaction.atomic():
            run.final_feedback_json = feedback_json
            run.save(update_fields=["final_feedback_json"])
        
        logger.info(f"Successfully generated and saved feedback for Run {run_id}")
        
        # Final verification: Check again after saving to ensure we didn't miss anything
        # This catches cases where a part completed right after we started generation
        run.refresh_from_db()
        final_parts_check = set(
            PartAttempt.objects.filter(
                run=run,
                evaluation_result__isnull=False
            ).values_list('part_number', flat=True).distinct()
        )
        final_feedback_check = set(
            int(k) for k in run.final_feedback_json.get("perPart", {}).keys()
            if k.isdigit()
        )
        
        if final_parts_check - final_feedback_check:
            missing_final = sorted(final_parts_check - final_feedback_check)
            logger.warning(
                f"Run {run_id}: Final check detected missing parts: {missing_final}. "
                f"Parts with results: {sorted(final_parts_check)}, "
                f"Feedback covers: {sorted(final_feedback_check)}. "
                f"Triggering regeneration..."
            )
            # Clear and re-enqueue
            run.final_feedback_json = None
            run.save(update_fields=["final_feedback_json"])
            # Re-enqueue with a longer delay to ensure all parts are done
            generate_run_feedback_task.apply_async(
                args=[str(run.id)],
                countdown=30  # 30 second delay for final regeneration
            )
            logger.info(f"Re-enqueued feedback generation for Run {run_id} with 30s delay")
        
    except Exception as exc:
        # Log and handle gracefully
        logger.exception("Failed to generate GPT feedback for run %s: %s", run_id, exc)
        # Optionally leave run.final_feedback_json as None; /runs/{id}/result
        # should still work and just show bands without textual feedback.
        # Check if this is a retryable error
        if self.request.retries < self.max_retries:
            import random
            countdown = 60 * (2 ** self.request.retries) + random.randint(0, 30)
            logger.info(f"Retrying feedback generation for Run {run_id} in {countdown} seconds")
            raise self.retry(exc=exc, countdown=countdown)
        else:
            logger.error(f"Max retries reached for Run {run_id} feedback generation")
            # Don't raise - allow the task to complete without feedback
            return

