"""
Celery tasks for async audio scoring.
"""
import logging
from celery import shared_task
from django.db import transaction
from .models import PartAttempt, EvaluationResult
from .storage import generate_presigned_get
from .services.responses_api import score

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
        try:
            audio_url = generate_presigned_get(part_attempt.object_key, expires_in=3600)
        except Exception as e:
            logger.error(f"Error generating presigned GET URL for {part_attempt_id}: {e}")
            part_attempt.status = 'FAILED'
            part_attempt.save()
            raise
        
        # Call scoring service
        try:
            scores = score(audio_url)
        except Exception as e:
            logger.error(f"Error scoring audio for {part_attempt_id}: {e}")
            # Check if this is a retryable error
            if self.request.retries < self.max_retries:
                # Retry with exponential backoff
                import random
                countdown = 2 ** self.request.retries + random.randint(0, 10)
                logger.info(f"Retrying score_audio for {part_attempt_id} in {countdown} seconds")
                raise self.retry(exc=e, countdown=countdown)
            else:
                # Max retries reached, mark as failed
                part_attempt.status = 'FAILED'
                part_attempt.save()
                return
        
        # Save results in a transaction
        with transaction.atomic():
            # Create or update EvaluationResult
            evaluation_result, created = EvaluationResult.objects.get_or_create(
                part_attempt=part_attempt,
                defaults={
                    'fc': scores['fluency_coherence'],
                    'lr': scores['lexical_resource'],
                    'gra': scores['grammatical_range_accuracy'],
                    'prn': scores['pronunciation'],
                    'overall': scores['overall'],
                    'tips': scores['tips'],
                }
            )
            
            if not created:
                # Update existing result
                evaluation_result.fc = scores['fluency_coherence']
                evaluation_result.lr = scores['lexical_resource']
                evaluation_result.gra = scores['grammatical_range_accuracy']
                evaluation_result.prn = scores['pronunciation']
                evaluation_result.overall = scores['overall']
                evaluation_result.tips = scores['tips']
                evaluation_result.save()
            
            # Update PartAttempt status to DONE
            part_attempt.status = 'DONE'
            part_attempt.save()
        
        logger.info(
            f"Successfully scored PartAttempt {part_attempt_id} "
            f"(run_id={part_attempt.run.id}, part={part_attempt.part_number})"
        )
        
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

