from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone
from ..models import Run, PartAttempt, EvaluationResult
from ..serializers import RunResultSerializer, PartResultSerializer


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
    run = get_object_or_404(Run, id=run_id, user=request.user)
    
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

