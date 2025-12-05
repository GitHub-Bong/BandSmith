from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework.authentication import SessionAuthentication
import logging

from ..models import Topic, BankItem
from ..serializers import TopicSerializer, BankItemSerializer
from ..permissions import IsAdmin
from ..question_generator import resolve_temperature, create_bank_items_from_ai_json
from ..llm_question_client import OpenAIQuestionGeneratorClient

logger = logging.getLogger(__name__)


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """Session authentication that doesn't enforce CSRF."""
    def enforce_csrf(self, request):
        return  # Do not enforce CSRF


@method_decorator(csrf_exempt, name='dispatch')
class TopicViewSet(viewsets.ModelViewSet):
    """ViewSet for Topic CRUD operations (admin only)."""
    queryset = Topic.objects.all().order_by('-created_at')  # Order by creation date
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    pagination_class = None  # Disable pagination - return all topics as array
    # JWT authentication is used, no CSRF needed
    # Don't set authentication_classes - let it use REST_FRAMEWORK defaults (JWT)


@method_decorator(csrf_exempt, name='dispatch')
class BankItemViewSet(viewsets.ModelViewSet):
    """ViewSet for BankItem CRUD operations (admin only)."""
    queryset = BankItem.objects.all().order_by('-created_at')  # Order by creation date
    serializer_class = BankItemSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    pagination_class = None  # Disable pagination - return all items as array
    # JWT authentication is used, no CSRF needed
    # Don't set authentication_classes - let it use REST_FRAMEWORK defaults (JWT)
    
    def get_queryset(self):
        """Filter by part and status if provided."""
        queryset = BankItem.objects.all().order_by('-created_at')  # Order by creation date
        part = self.request.query_params.get('part', None)
        status_param = self.request.query_params.get('status', None)
        
        if part:
            # Map 1/2/3 to PART1/PART2/PART3
            part_map = {'1': 'PART1', '2': 'PART2', '3': 'PART3'}
            part_type = part_map.get(part)
            if part_type:
                queryset = queryset.filter(type=part_type)
        
        if status_param:
            queryset = queryset.filter(status=status_param)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Override create to log validation errors."""
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Creating bank item with data: {request.data}")
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.error(f"Validation errors: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    def update(self, request, *args, **kwargs):
        """Override update to log validation errors."""
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Updating bank item with data: {request.data}")
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)  # Always use partial=True for updates
        if not serializer.is_valid():
            logger.error(f"Validation errors: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        self.perform_update(serializer)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """POST /admin/banks/{id}/publish - Publish a DRAFT bank item."""
        bank_item = self.get_object()
        
        if bank_item.status != 'DRAFT':
            return Response(
                {'error': f'Can only publish DRAFT items, current status: {bank_item.status}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        bank_item.status = 'APPROVED'
        bank_item.save()
        
        serializer = self.get_serializer(bank_item)
        return Response(serializer.data)


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdmin])
def generate_questions(request):
    """
    POST /admin/banks/generate-questions - Generate questions using AI (ADMIN only).
    
    Request body:
    {
        "part": 1,  # integer 1, 2, or 3
        "topic": "travel",  # optional string
        "count": 5,  # integer (1-20, clamped to max)
        "creativity": "balanced"  # "safe"|"balanced"|"creative"
    }
    
    Response:
    {
        "generationBatchId": "uuid-string",
        "createdCount": 5,
        "items": [
            {
                "id": "uuid",
                "type": "PART1",
                "status": "DRAFT",
                "topic": "travel",
                "text": "Do you prefer travelling alone or with others?"
            }
        ]
    }
    """
    # Validate request data
    part = request.data.get('part')
    topic = request.data.get('topic')  # Optional
    count = request.data.get('count', 5)
    creativity = request.data.get('creativity', 'balanced')
    
    # Validate part
    if part not in [1, 2, 3]:
        return Response(
            {'error': 'part must be 1, 2, or 3'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate count (clamp to 1-20)
    count = max(1, min(20, int(count)))
    
    # Validate creativity
    if creativity not in ['safe', 'balanced', 'creative']:
        return Response(
            {'error': 'creativity must be "safe", "balanced", or "creative"'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Convert part to string
    part_str = str(part)
    
    # Resolve temperature
    temperature = resolve_temperature(creativity)
    
    try:
        # Instantiate LLM client
        client = OpenAIQuestionGeneratorClient()
        
        # Call LLM to generate questions
        json_data = client.generate(
            part=part_str,
            topic=topic,
            count=count,
            temperature=temperature
        )
        
        # Map JSON to BankItems
        generation_batch_id, created_items = create_bank_items_from_ai_json(
            part=part_str,
            json_data=json_data,
            admin_provided_topic=topic,
            generated_by="AI"
        )
        
        # Build response
        items_data = []
        for item in created_items:
            items_data.append({
                "id": str(item.id),
                "type": item.type,
                "status": item.status,
                "topic": item.topic.name,
                "text": item.text[:100] + "..." if len(item.text) > 100 else item.text,  # Truncate for response
            })
        
        return Response({
            "generationBatchId": generation_batch_id,
            "createdCount": len(created_items),
            "items": items_data
        }, status=status.HTTP_201_CREATED)
    
    except ValueError as e:
        logger.error(f"Question generation validation error: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.exception(f"Question generation failed: {e}")
        return Response(
            {'error': f'Question generation failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

