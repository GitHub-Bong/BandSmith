"""
Run-related API views.
"""
import logging
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from ..models import Run, PartAttempt, BankItem
from ..storage import generate_presigned_put
from ..tasks import score_audio
from ..result_aggregator import build_run_result_payload
from ..serializers import UserSerializer

logger = logging.getLogger(__name__)


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_run(request):
    """POST /runs - Create a new speaking run for the current user."""
    try:
        run = Run.objects.create(
            user=request.user,
            status='PENDING'
        )
        logger.info(f"Created Run {run.id} for user {request.user.id}")
        return Response(
            {'runId': str(run.id)},
            status=status.HTTP_201_CREATED
        )
    except Exception as e:
        logger.error(f"Error creating run: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to create run'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_upload_url(request, run_id, part_number):
    """POST /runs/{id}/parts/{n}/upload-url - Get presigned URL for audio upload."""
    try:
        run = get_object_or_404(Run, id=run_id, user=request.user)
        
        # Generate S3 key: u/{userId}/r/{runId}/p/{partNumber}.wav
        key = f"u/{request.user.id}/r/{run_id}/p/{part_number}.wav"
        
        # Generate presigned PUT URL
        result = generate_presigned_put(key, content_type='audio/wav')
        
        logger.info(f"Generated upload URL for Run {run_id}, Part {part_number}")
        return Response(result, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error generating upload URL: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to generate upload URL'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_part(request, run_id, part_number):
    """POST /runs/{id}/parts/{n}/submit - Submit audio for scoring."""
    try:
        run = get_object_or_404(Run, id=run_id, user=request.user)
        key = request.data.get('key')
        question_text = request.data.get('question_text')  # Optional: question text to match
        
        if not key:
            return Response(
                {'error': 'key is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate question_index by counting existing PartAttempts for this part
        existing_count = PartAttempt.objects.filter(
            run=run,
            part_number=part_number
        ).count()
        question_index = existing_count
        
        # Get the correct question from bank
        part_type_map = {1: 'PART1', 2: 'PART2', 3: 'PART3'}
        part_type = part_type_map.get(part_number)
        
        if not part_type:
            return Response(
                {'error': f'Invalid part number: {part_number}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # If question_text is provided, try to find the matching BankItem
        # This ensures alignment with the question the user actually saw
        bank_item = None
        if question_text:
            bank_item = BankItem.objects.filter(
                type=part_type,
                status='APPROVED',
                text=question_text
            ).first()
            
            if not bank_item:
                logger.warning(
                    f"Question text not found in bank for Part {part_number}: '{question_text[:50]}...'. "
                    f"Falling back to random selection."
                )
        
        # Fallback to random selection if question_text not provided or not found
        if not bank_item:
            bank_item = get_random_question_for_part(part_number, part_type)
        
        if not bank_item:
            return Response(
                {'error': f'No questions available for part {part_number}'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create PartAttempt
        with transaction.atomic():
            part_attempt = PartAttempt.objects.create(
                run=run,
                part_number=part_number,
                question_index=question_index,
                bank_item=bank_item,
                object_key=key,
                status='QUEUED'
            )
            
            # Enqueue Celery task for scoring
            score_audio.delay(str(part_attempt.id))
            
            logger.info(
                f"Created PartAttempt {part_attempt.id} for Run {run_id}, "
                f"Part {part_number}, Question {question_index}, "
                f"BankItem {bank_item.id} (text: '{bank_item.text[:50]}...')"
            )
        
        return Response(
            {
                'status': 'queued',
                'attemptId': str(part_attempt.id)
            },
            status=status.HTTP_201_CREATED
        )
    except Exception as e:
        logger.error(f"Error submitting part: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to submit part'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def get_random_question_for_part(part_number: int, part_type: str, count: int = 1):
    """
    Get random question(s) from the bank for a part.
    
    For Part 1: Returns 10 questions (or as many as available)
    For Part 2: Returns 1 question
    For Part 3: Returns 5 questions (or as many as available)
    
    Args:
        part_number: Part number (1, 2, or 3)
        part_type: BankItem type ('PART1', 'PART2', or 'PART3')
        count: Number of questions to return (default: 1 for Part 2, 10 for Part 1, 5 for Part 3)
    
    Returns:
        BankItem instance (for Part 2) or first BankItem (for Part 1/3)
    """
    # Determine count based on part
    if part_number == 1:
        target_count = 10
    elif part_number == 2:
        target_count = 1
    elif part_number == 3:
        target_count = 5
    else:
        target_count = count
    
    # Get approved questions from bank
    questions = BankItem.objects.filter(
        type=part_type,
        status='APPROVED'
    ).order_by('?')  # Random order
    
    if not questions.exists():
        logger.warning(f"No approved questions found for {part_type}")
        return None
    
    # For Part 2, return single question
    if part_number == 2:
        return questions.first()
    
    # For Part 1 and 3, return first question (others will be selected on subsequent calls)
    # The system will call this multiple times to get multiple questions
    return questions.first()


@csrf_exempt
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_result(request, run_id):
    """GET /runs/{id}/result - Get evaluation results for a run."""
    try:
        run = get_object_or_404(Run, id=run_id, user=request.user)
        
        # Build result payload using result aggregator
        payload = build_run_result_payload(run)
        
        # Log what we're returning for debugging
        parts_count = len(payload.get('parts', []))
        overall_band = payload.get('overallBand')
        has_feedback = bool(run.final_feedback_json)
        
        logger.info(
            f"Returning result for Run {run_id}: "
            f"{parts_count} parts, overallBand={overall_band}, has_feedback={has_feedback}"
        )
        
        # If no parts, log why
        if parts_count == 0:
            part_attempts_count = run.part_attempts.count()
            part_attempts_with_results = run.part_attempts.filter(
                evaluation_result__isnull=False
            ).count()
            logger.warning(
                f"Run {run_id} has no parts in result: "
                f"{part_attempts_count} total PartAttempts, "
                f"{part_attempts_with_results} with EvaluationResult"
            )
        
        return Response(payload, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error getting result: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to get result'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_questions(request, part_number):
    """GET /questions/{part_number} - Get questions for a part."""
    try:
        part_type_map = {1: 'PART1', 2: 'PART2', 3: 'PART3'}
        part_type = part_type_map.get(part_number)
        
        if not part_type:
            return Response(
                {'error': f'Invalid part number: {part_number}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Determine how many questions to return
        if part_number == 1:
            target_count = 10
        elif part_number == 2:
            target_count = 1
        elif part_number == 3:
            target_count = 5
        else:
            target_count = 1
        
        # Get approved questions from bank
        questions = BankItem.objects.filter(
            type=part_type,
            status='APPROVED'
        ).order_by('?')[:target_count]  # Random order, limit to target count
        
        # Return just the text strings (frontend expects array of strings)
        questions_list = [q.text for q in questions]
        
        logger.info(f"Returning {len(questions_list)} questions for Part {part_number}")
        return Response(
            {'questions': questions_list},
            status=status.HTTP_200_OK
        )
    except Exception as e:
        logger.error(f"Error getting questions: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to get questions'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_runs(request):
    """GET /users/me/runs - Get all runs for the current user."""
    try:
        # Prefetch related data to avoid N+1 queries
        runs = Run.objects.filter(user=request.user).prefetch_related(
            'part_attempts__evaluation_result'
        ).order_by('-created_at')
        
        runs_list = []
        for run in runs:
            # Count parts with evaluation results using a query filter (avoids RelatedObjectDoesNotExist)
            parts_completed = run.part_attempts.filter(
                evaluation_result__isnull=False
            ).count()
            
            # Try to get overall score from result aggregator (only for completed runs)
            overall_score = None
            if run.status == 'COMPLETED' and parts_completed > 0:
                try:
                    result = build_run_result_payload(run)
                    overall_score = result.get('overallBand')
                except Exception as e:
                    logger.debug(f"Could not get result for run {run.id}: {e}")
            
            # Map status to frontend format
            status_mapping = {
                'COMPLETED': 'done',
                'IN_PROGRESS': 'in_progress',
                'PENDING': 'pending',
            }
            frontend_status = status_mapping.get(run.status, run.status.lower())
            
            runs_list.append({
                'id': str(run.id),
                'status': frontend_status,
                'createdAt': run.created_at.isoformat(),
                'overallScore': overall_score,
                'partsCompleted': parts_completed,
            })
        
        logger.info(f"Returning {len(runs_list)} runs for user {request.user.id}")
        return Response(runs_list, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error getting user runs: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to get user runs'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_stats(request):
    """GET /users/me/stats - Get statistics for the current user."""
    try:
        
        runs = Run.objects.filter(user=request.user)
        total_runs = runs.count()
        completed_runs = runs.filter(status='COMPLETED').count()
        
        # Get all completed runs with results
        completed_runs_with_results = runs.filter(
            status='COMPLETED'
        ).prefetch_related('part_attempts__evaluation_result')
        
        overall_bands = []
        all_fc_scores = []
        all_lr_scores = []
        all_gra_scores = []
        all_prn_scores = []
        
        for run in completed_runs_with_results:
            try:
                result = build_run_result_payload(run)
                
                # Only process runs that have actual parts with results
                if not result.get('parts') or len(result.get('parts', [])) == 0:
                    logger.debug(f"Run {run.id} has no parts in result, skipping for stats")
                    continue
                
                if result.get('overallBand'):
                    overall_bands.append(result['overallBand'])
                    logger.debug(f"Added overall band {result['overallBand']} from run {run.id}")
                
                # Extract criterion scores from parts
                for part in result.get('parts', []):
                    bands = part.get('bands', {})
                    if bands.get('fluency') is not None:
                        all_fc_scores.append(bands['fluency'])
                    if bands.get('vocab') is not None:
                        all_lr_scores.append(bands['vocab'])
                    if bands.get('grammar') is not None:
                        all_gra_scores.append(bands['grammar'])
                    if bands.get('pronunciation') is not None:
                        all_prn_scores.append(bands['pronunciation'])
            except Exception as e:
                logger.warning(f"Error processing run {run.id} for stats: {e}", exc_info=True)
                continue
        
        # Calculate averages
        avg_overall = sum(overall_bands) / len(overall_bands) if overall_bands else 0.0
        avg_fc = sum(all_fc_scores) / len(all_fc_scores) if all_fc_scores else 0.0
        avg_lr = sum(all_lr_scores) / len(all_lr_scores) if all_lr_scores else 0.0
        avg_gra = sum(all_gra_scores) / len(all_gra_scores) if all_gra_scores else 0.0
        avg_prn = sum(all_prn_scores) / len(all_prn_scores) if all_prn_scores else 0.0
        
        # Build practice calendar for last 30 days
        from datetime import datetime, timedelta
        from django.utils import timezone as django_timezone
        
        today = django_timezone.now().date()
        practice_dates = set()
        
        # Get dates when user completed runs (last 30 days)
        for run in completed_runs_with_results:
            run_date = run.created_at.date()
            if (today - run_date).days <= 30:
                practice_dates.add(run_date.isoformat())
        
        # Build calendar array for last 30 days
        practice_calendar = []
        for i in range(30):
            day_date = today - timedelta(days=29 - i)
            practice_calendar.append({
                'date': day_date.isoformat(),
                'practiced': day_date.isoformat() in practice_dates
            })
        
        # Calculate current streak (consecutive days with practice)
        current_streak = 0
        check_date = today
        while check_date.isoformat() in practice_dates:
            current_streak += 1
            check_date -= timedelta(days=1)
        
        # Build chart data from completed runs (last 30 days)
        chart_data = []
        for run in completed_runs_with_results:
            try:
                result = build_run_result_payload(run)
                if result.get('overallBand'):
                    chart_data.append({
                        'date': run.created_at.date().isoformat(),
                        'score': result['overallBand']
                    })
            except Exception as e:
                logger.warning(f"Error building chart data for run {run.id}: {e}")
                continue
        
        # Sort chart data by date
        chart_data.sort(key=lambda x: x['date'])
        
        # Build stats response matching frontend expectations
        stats = {
            'totalTests': completed_runs,
            'averageScores': {
                'overall': round(avg_overall, 1),
                'fc': round(avg_fc, 1),
                'lr': round(avg_lr, 1),
                'gra': round(avg_gra, 1),
                'prn': round(avg_prn, 1),
            },
            'bestScores': {
                'overall': round(max(overall_bands), 1) if overall_bands else 0.0,
                'fc': round(max(all_fc_scores), 1) if all_fc_scores else 0.0,
                'lr': round(max(all_lr_scores), 1) if all_lr_scores else 0.0,
                'gra': round(max(all_gra_scores), 1) if all_gra_scores else 0.0,
                'prn': round(max(all_prn_scores), 1) if all_prn_scores else 0.0,
            },
            'recentAverages': {
                'fc': round(avg_fc, 1),
                'lr': round(avg_lr, 1),
                'gra': round(avg_gra, 1),
                'prn': round(avg_prn, 1),
            },
            'streak': {
                'currentStreak': current_streak,
                'practiceCalendar': practice_calendar,
                'practicesLast30Days': len(practice_dates),
            },
            'chartData': chart_data,
            'improvement': {
                'overall': 0.0,  # TODO: Calculate improvement over time
            },
        }
        
        logger.info(
            f"Returning stats for user {request.user.id}: "
            f"{completed_runs} completed runs, "
            f"{len(overall_bands)} with overall bands, "
            f"avg_overall={avg_overall:.1f}"
        )
        return Response(stats, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error getting user stats: {e}", exc_info=True)
        return Response(
            {'error': 'Failed to get user stats'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

