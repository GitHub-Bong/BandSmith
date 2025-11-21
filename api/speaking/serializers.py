from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, Topic, BankItem, Run, PartAttempt, EvaluationResult


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    class Meta:
        model = User
        fields = ['id', 'username', 'role']
        read_only_fields = ['id', 'role']


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT token serializer that includes role in token claims."""
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        data['role'] = self.user.role
        data['user'] = UserSerializer(self.user).data
        return data


class TopicSerializer(serializers.ModelSerializer):
    """Serializer for Topic model."""
    class Meta:
        model = Topic
        fields = ['id', 'name', 'description', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class BankItemSerializer(serializers.ModelSerializer):
    """Serializer for BankItem model."""
    topic = TopicSerializer(read_only=True)
    topic_id = serializers.UUIDField(write_only=True)
    
    # Map 'type' to 'part' for API compatibility
    part = serializers.SerializerMethodField()
    
    class Meta:
        model = BankItem
        fields = ['id', 'text', 'topic', 'topic_id', 'type', 'part', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_part(self, obj):
        """Map PART1/PART2/PART3 to 1/2/3."""
        part_map = {'PART1': 1, 'PART2': 2, 'PART3': 3}
        return part_map.get(obj.type)
    
    def create(self, validated_data):
        topic_id = validated_data.pop('topic_id')
        topic = Topic.objects.get(id=topic_id)
        validated_data['topic'] = topic
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        if 'topic_id' in validated_data:
            topic_id = validated_data.pop('topic_id')
            topic = Topic.objects.get(id=topic_id)
            validated_data['topic'] = topic
        return super().update(instance, validated_data)


class EvaluationResultSerializer(serializers.ModelSerializer):
    """Serializer for EvaluationResult model."""
    class Meta:
        model = EvaluationResult
        fields = ['fc', 'lr', 'gra', 'prn', 'overall', 'tips']


class PartResultSerializer(serializers.Serializer):
    """Serializer for part result in GET /runs/{id}/result response."""
    n = serializers.IntegerField()  # Part number
    scores = serializers.DictField()
    tips = serializers.ListField(child=serializers.CharField())


class RunResultSerializer(serializers.Serializer):
    """Serializer for GET /runs/{id}/result response."""
    parts = PartResultSerializer(many=True)
    updatedAt = serializers.DateTimeField()

