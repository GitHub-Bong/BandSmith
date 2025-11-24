from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from django.db.models import Avg, Max, Count, Q
from datetime import timedelta
from ..models import Run, PartAttempt, EvaluationResult
from ..serializers import RunResultSerializer, PartResultSerializer, UserRunSerializer, UserStatsSerializer
from ..storage import generate_presigned_put, ensure_bucket_exists
from ..tasks import score_audio
import logging

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_run(request):
    """POST /runs - Create a new run for the authenticated user."""
    run = Run.objects.create(
        user=request.user,
        status='PENDING'
    )
    return Response({
        'runId': str(run.id)  # API spec uses 'runId' not 'id'
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_result(request, run_id):
    """GET /runs/{id}/result - Get results for a run."""
    run = get_object_or_404(Run, id=run_id)
    
    # Check ownership or ADMIN access
    if run.user != request.user and request.user.role != 'ADMIN':
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all part attempts with evaluation results
    part_attempts = PartAttempt.objects.filter(
        run=run,
        evaluation_result__isnull=False
    ).select_related('evaluation_result').order_by('part_number')
    
    parts = []
    latest_update = run.updated_at
    
    for attempt in part_attempts:
        if hasattr(attempt, 'evaluation_result'):
            result = attempt.evaluation_result
            parts.append({
                'n': attempt.part_number,
                'scores': {
                    'fc': result.fc,
                    'lr': result.lr,
                    'gra': result.gra,
                    'prn': result.prn,
                    'overall': result.overall,
                },
                'tips': result.tips if isinstance(result.tips, list) else []
            })
            # Update latest_update if this result is newer
            if result.created_at > latest_update:
                latest_update = result.created_at
    
    return Response({
        'parts': parts,
        'updatedAt': latest_update.isoformat()
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_upload_url(request, run_id, part_number):
    """POST /runs/{id}/parts/{n}/upload-url - Get presigned URL for uploading audio."""
    # Validate part_number
    if part_number < 1 or part_number > 3:
        return Response(
            {'error': 'part_number must be between 1 and 3'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get run and check ownership
    run = get_object_or_404(Run, id=run_id)
    if run.user != request.user and request.user.role != 'ADMIN':
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Ensure bucket exists
    try:
        ensure_bucket_exists()
    except Exception as e:
        logger.error(f"Error ensuring bucket exists: {e}")
        return Response(
            {'error': 'Storage service unavailable'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    # Generate object key
    object_key = f"u/{run.user.id}/r/{run.id}/p/{part_number}.wav"
    
    # Generate presigned PUT URL
    try:
        result = generate_presigned_put(
            key=object_key,
            content_type='audio/wav',
            expires_in=900  # 15 minutes
        )
        return Response(result)
    except Exception as e:
        logger.error(f"Error generating presigned URL: {e}")
        return Response(
            {'error': 'Failed to generate upload URL'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_part(request, run_id, part_number):
    """POST /runs/{id}/parts/{n}/submit - Submit a part attempt for scoring."""
    # Validate part_number
    if part_number < 1 or part_number > 3:
        return Response(
            {'error': 'part_number must be between 1 and 3'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get run and check ownership
    run = get_object_or_404(Run, id=run_id)
    if run.user != request.user and request.user.role != 'ADMIN':
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get key from request body
    key = request.data.get('key')
    if not key:
        return Response(
            {'error': 'key is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate key format (optional but recommended)
    expected_prefix = f"u/{run.user.id}/r/{run.id}/p/{part_number}"
    if not key.startswith(expected_prefix):
        return Response(
            {'error': 'Invalid key format'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create or update PartAttempt
    with transaction.atomic():
        part_attempt, created = PartAttempt.objects.get_or_create(
            run=run,
            part_number=part_number,
            defaults={
                'object_key': key,
                'status': 'QUEUED',
            }
        )
        
        if not created:
            # Update existing attempt
            part_attempt.object_key = key
            part_attempt.status = 'QUEUED'
            part_attempt.save()
    
    # Enqueue Celery task
    try:
        score_audio.delay(str(part_attempt.id))
        logger.info(f"Enqueued score_audio task for PartAttempt {part_attempt.id}")
    except Exception as e:
        logger.error(f"Error enqueueing score_audio task: {e}")
        # Update status to FAILED since we couldn't queue the task
        part_attempt.status = 'FAILED'
        part_attempt.save()
        return Response(
            {
                'error': 'Failed to queue scoring task. Please try again.',
                'attemptId': str(part_attempt.id)
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    return Response({
        'status': 'queued',
        'attemptId': str(part_attempt.id)
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_runs(request):
    """GET /users/me/runs - Get all runs for authenticated user."""
    # Get all runs for the user with at least one completed evaluation
    runs = Run.objects.filter(user=request.user).prefetch_related(
        'part_attempts__evaluation_result'
    ).order_by('-created_at')
    
    runs_data = []
    for run in runs:
        # Get all evaluation results for this run
        part_attempts = run.part_attempts.filter(
            evaluation_result__isnull=False
        ).select_related('evaluation_result')
        
        if part_attempts.exists():
            # Calculate average overall score from all parts
            overall_scores = [
                pa.evaluation_result.overall 
                for pa in part_attempts 
                if hasattr(pa, 'evaluation_result')
            ]
            
            if overall_scores:
                avg_overall = sum(overall_scores) / len(overall_scores)
                
                runs_data.append({
                    'id': str(run.id),
                    'createdAt': run.created_at.isoformat(),
                    'status': run.status,
                    'overallScore': round(avg_overall, 1),
                    'partsCompleted': len(overall_scores)
                })
    
    serializer = UserRunSerializer(data=runs_data, many=True)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.validated_data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_stats(request):
    """GET /users/me/stats - Get statistics and analytics for authenticated user."""
    user = request.user
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)
    sixty_days_ago = now - timedelta(days=60)
    
    # Get all completed evaluation results for the user
    all_results = EvaluationResult.objects.filter(
        part_attempt__run__user=user
    ).select_related('part_attempt__run')
    
    # Get results from last 30 days
    recent_results = all_results.filter(
        created_at__gte=thirty_days_ago
    )
    
    # Get results from 30-60 days ago for comparison
    previous_results = all_results.filter(
        created_at__gte=sixty_days_ago,
        created_at__lt=thirty_days_ago
    )
    
    # Calculate aggregates for all time
    total_tests = Run.objects.filter(
        user=user,
        part_attempts__evaluation_result__isnull=False
    ).distinct().count()
    
    # Calculate average scores
    if all_results.exists():
        avg_scores = all_results.aggregate(
            fc=Avg('fc'),
            lr=Avg('lr'),
            gra=Avg('gra'),
            prn=Avg('prn'),
            overall=Avg('overall')
        )
        
        best_scores = all_results.aggregate(
            fc=Max('fc'),
            lr=Max('lr'),
            gra=Max('gra'),
            prn=Max('prn'),
            overall=Max('overall')
        )
    else:
        avg_scores = {'fc': 0, 'lr': 0, 'gra': 0, 'prn': 0, 'overall': 0}
        best_scores = {'fc': 0, 'lr': 0, 'gra': 0, 'prn': 0, 'overall': 0}
    
    # Calculate recent averages for comparison
    if recent_results.exists():
        recent_avg = recent_results.aggregate(
            fc=Avg('fc'),
            lr=Avg('lr'),
            gra=Avg('gra'),
            prn=Avg('prn'),
            overall=Avg('overall')
        )
    else:
        recent_avg = {'fc': 0, 'lr': 0, 'gra': 0, 'prn': 0, 'overall': 0}
    
    if previous_results.exists():
        previous_avg = previous_results.aggregate(
            fc=Avg('fc'),
            lr=Avg('lr'),
            gra=Avg('gra'),
            prn=Avg('prn'),
            overall=Avg('overall')
        )
    else:
        previous_avg = None
    
    # Prepare chart data (last 30 days)
    chart_data = []
    runs_with_results = Run.objects.filter(
        user=user,
        created_at__gte=thirty_days_ago,
        part_attempts__evaluation_result__isnull=False
    ).distinct().order_by('created_at')
    
    for run in runs_with_results:
        part_attempts = run.part_attempts.filter(
            evaluation_result__isnull=False
        ).select_related('evaluation_result')
        
        if part_attempts.exists():
            overall_scores = [
                pa.evaluation_result.overall 
                for pa in part_attempts
            ]
            avg_overall = sum(overall_scores) / len(overall_scores)
            
            chart_data.append({
                'date': run.created_at.date().isoformat(),
                'score': round(avg_overall, 1)
            })
    
    # Calculate streak
    streak_data = calculate_streak(user)
    
    # Calculate improvement
    improvement = None
    if previous_avg and recent_results.exists():
        improvement = {
            'fc': round(recent_avg['fc'] - previous_avg['fc'], 1) if previous_avg['fc'] else 0,
            'lr': round(recent_avg['lr'] - previous_avg['lr'], 1) if previous_avg['lr'] else 0,
            'gra': round(recent_avg['gra'] - previous_avg['gra'], 1) if previous_avg['gra'] else 0,
            'prn': round(recent_avg['prn'] - previous_avg['prn'], 1) if previous_avg['prn'] else 0,
            'overall': round(recent_avg['overall'] - previous_avg['overall'], 1) if previous_avg['overall'] else 0,
        }
    
    # Prepare response data
    stats_data = {
        'totalTests': total_tests,
        'averageScores': {
            'fc': round(avg_scores['fc'], 1) if avg_scores['fc'] else 0,
            'lr': round(avg_scores['lr'], 1) if avg_scores['lr'] else 0,
            'gra': round(avg_scores['gra'], 1) if avg_scores['gra'] else 0,
            'prn': round(avg_scores['prn'], 1) if avg_scores['prn'] else 0,
            'overall': round(avg_scores['overall'], 1) if avg_scores['overall'] else 0,
        },
        'bestScores': {
            'fc': round(best_scores['fc'], 1) if best_scores['fc'] else 0,
            'lr': round(best_scores['lr'], 1) if best_scores['lr'] else 0,
            'gra': round(best_scores['gra'], 1) if best_scores['gra'] else 0,
            'prn': round(best_scores['prn'], 1) if best_scores['prn'] else 0,
            'overall': round(best_scores['overall'], 1) if best_scores['overall'] else 0,
        },
        'recentAverages': {
            'fc': round(recent_avg['fc'], 1) if recent_avg['fc'] else 0,
            'lr': round(recent_avg['lr'], 1) if recent_avg['lr'] else 0,
            'gra': round(recent_avg['gra'], 1) if recent_avg['gra'] else 0,
            'prn': round(recent_avg['prn'], 1) if recent_avg['prn'] else 0,
            'overall': round(recent_avg['overall'], 1) if recent_avg['overall'] else 0,
        },
        'improvement': improvement,
        'chartData': chart_data,
        'streak': streak_data
    }
    
    serializer = UserStatsSerializer(data=stats_data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.validated_data)


def calculate_streak(user):
    """Calculate current streak and practice days for a user."""
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)
    
    # Get all runs with completed evaluations
    runs_with_results = Run.objects.filter(
        user=user,
        part_attempts__evaluation_result__isnull=False
    ).distinct().order_by('-created_at')
    
    if not runs_with_results.exists():
        return {
            'currentStreak': 0,
            'longestStreak': 0,
            'practicesLast30Days': 0,
            'practiceCalendar': []
        }
    
    # Get unique practice dates (days with at least one completed test)
    practice_dates = set()
    for run in runs_with_results:
        practice_dates.add(run.created_at.date())
    
    # Calculate current streak
    current_streak = 0
    check_date = now.date()
    
    while check_date in practice_dates:
        current_streak += 1
        check_date -= timedelta(days=1)
    
    # If today hasn't been practiced yet, start from yesterday
    if now.date() not in practice_dates and current_streak == 0:
        check_date = now.date() - timedelta(days=1)
        while check_date in practice_dates:
            current_streak += 1
            check_date -= timedelta(days=1)
    
    # Calculate longest streak (all time)
    sorted_dates = sorted(practice_dates)
    longest_streak = 1
    temp_streak = 1
    
    for i in range(1, len(sorted_dates)):
        if (sorted_dates[i] - sorted_dates[i-1]).days == 1:
            temp_streak += 1
            longest_streak = max(longest_streak, temp_streak)
        else:
            temp_streak = 1
    
    # Count practices in last 30 days
    recent_practices = sum(1 for date in practice_dates if date >= thirty_days_ago.date())
    
    # Build practice calendar for last 30 days
    practice_calendar = []
    for i in range(29, -1, -1):
        date = now.date() - timedelta(days=i)
        practice_calendar.append({
            'date': date.isoformat(),
            'practiced': date in practice_dates
        })
    
    return {
        'currentStreak': current_streak,
        'longestStreak': longest_streak if len(practice_dates) > 0 else 0,
        'practicesLast30Days': recent_practices,
        'practiceCalendar': practice_calendar
    }

