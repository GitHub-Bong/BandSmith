from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from ..models import Topic, BankItem
from ..serializers import TopicSerializer, BankItemSerializer
from ..permissions import IsAdmin


class TopicViewSet(viewsets.ModelViewSet):
    """ViewSet for Topic CRUD operations (admin only)."""
    queryset = Topic.objects.all()
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated, IsAdmin]


class BankItemViewSet(viewsets.ModelViewSet):
    """ViewSet for BankItem CRUD operations (admin only)."""
    queryset = BankItem.objects.all()
    serializer_class = BankItemSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get_queryset(self):
        """Filter by part and status if provided."""
        queryset = BankItem.objects.all()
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

