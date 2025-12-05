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
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    
    class Meta:
        model = Topic
        fields = ['id', 'name', 'description', 'createdAt', 'updatedAt']
        read_only_fields = ['id', 'createdAt', 'updatedAt']
    
    def validate_name(self, value):
        """Validate that topic name is unique."""
        # Check if a topic with this name already exists (excluding current instance for updates)
        instance = self.instance
        if instance:
            # For updates, exclude the current instance
            if Topic.objects.filter(name=value).exclude(id=instance.id).exists():
                raise serializers.ValidationError("A topic with this name already exists.")
        else:
            # For creates, check if any topic with this name exists
            if Topic.objects.filter(name=value).exists():
                raise serializers.ValidationError("A topic with this name already exists.")
        return value


class BankItemSerializer(serializers.ModelSerializer):
    """Serializer for BankItem model."""
    topic = TopicSerializer(read_only=True)
    topic_id = serializers.UUIDField(write_only=True, required=False)
    topicId = serializers.UUIDField(write_only=True, required=False)  # Accept frontend format
    part = serializers.IntegerField(write_only=True, required=True)  # Accept part (1, 2, 3) from frontend
    part_readonly = serializers.SerializerMethodField()  # Read-only: maps type to part for API response
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    
    class Meta:
        model = BankItem
        fields = ['id', 'text', 'topic', 'topic_id', 'topicId', 'type', 'part', 'part_readonly', 'status', 'createdAt', 'updatedAt']
        read_only_fields = ['id', 'createdAt', 'updatedAt', 'part_readonly']
        extra_kwargs = {
            'type': {'write_only': True, 'required': False},  # type is write-only and optional (converted from part in validate)
        }
    
    def get_part_readonly(self, obj):
        """Map PART1/PART2/PART3 to 1/2/3 for read operations."""
        part_map = {'PART1': 1, 'PART2': 2, 'PART3': 3}
        return part_map.get(obj.type, None)
    
    def to_representation(self, instance):
        """Override to use 'part' instead of 'part_readonly' in the response."""
        representation = super().to_representation(instance)
        # Replace 'part_readonly' with 'part' for API compatibility
        if 'part_readonly' in representation:
            representation['part'] = representation.pop('part_readonly')
        return representation
    
    def validate_text(self, value):
        """Validate that question text is unique."""
        # Check if a bank item with this text already exists (excluding current instance for updates)
        instance = self.instance
        if instance:
            # For updates, exclude the current instance
            if BankItem.objects.filter(text=value).exclude(id=instance.id).exists():
                raise serializers.ValidationError("A question with this text already exists.")
        else:
            # For creates, check if any bank item with this text exists
            if BankItem.objects.filter(text=value).exists():
                raise serializers.ValidationError("A question with this text already exists.")
        return value
    
    def validate(self, data):
        """Validate and convert frontend format to backend format."""
        # Handle topicId (frontend) or topic_id (backend)
        topic_id = data.get('topicId') or data.get('topic_id')
        # Only require topicId for create operations, not for partial updates
        if not topic_id and not self.partial:
            raise serializers.ValidationError({
                'topicId': 'This field is required.'
            })
        if topic_id:
            data['topic_id'] = topic_id
            if 'topicId' in data:
                del data['topicId']
        
        # Handle part (frontend) - convert to type (backend)
        part = data.get('part')
        # Only require part for create operations, not for partial updates
        if part is None and not self.partial:
            raise serializers.ValidationError({
                'part': 'This field is required.'
            })
        if part is not None:
            part_map = {1: 'PART1', 2: 'PART2', 3: 'PART3'}
            if part not in part_map:
                raise serializers.ValidationError({
                    'part': 'Part must be 1, 2, or 3.'
                })
            data['type'] = part_map[part]
            del data['part']  # Remove part since we've converted it to type
        
        return data
    
    def create(self, validated_data):
        topic_id = validated_data.pop('topic_id')
        try:
            topic = Topic.objects.get(id=topic_id)
        except Topic.DoesNotExist:
            raise serializers.ValidationError({
                'topicId': f'Topic with id {topic_id} does not exist.'
            })
        validated_data['topic'] = topic
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        # Handle topicId (frontend) or topic_id (backend)
        topic_id = validated_data.pop('topic_id', None) or validated_data.pop('topicId', None)
        if topic_id:
            try:
                topic = Topic.objects.get(id=topic_id)
            except Topic.DoesNotExist:
                raise serializers.ValidationError({
                    'topicId': f'Topic with id {topic_id} does not exist.'
                })
            validated_data['topic'] = topic
        
        # Note: part is already converted to type in validate() method, so we don't need to handle it here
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


class UserRunSerializer(serializers.Serializer):
    """Serializer for user run in GET /users/me/runs response."""
    id = serializers.CharField()
    createdAt = serializers.CharField()
    status = serializers.CharField()
    overallScore = serializers.FloatField()
    partsCompleted = serializers.IntegerField()


class ScoresSerializer(serializers.Serializer):
    """Serializer for score breakdown."""
    fc = serializers.FloatField()
    lr = serializers.FloatField()
    gra = serializers.FloatField()
    prn = serializers.FloatField()
    overall = serializers.FloatField()


class ImprovementSerializer(serializers.Serializer):
    """Serializer for improvement metrics."""
    fc = serializers.FloatField()
    lr = serializers.FloatField()
    gra = serializers.FloatField()
    prn = serializers.FloatField()
    overall = serializers.FloatField()


class ChartDataPointSerializer(serializers.Serializer):
    """Serializer for chart data point."""
    date = serializers.CharField()
    score = serializers.FloatField()


class PracticeCalendarDaySerializer(serializers.Serializer):
    """Serializer for practice calendar day."""
    date = serializers.CharField()
    practiced = serializers.BooleanField()


class StreakDataSerializer(serializers.Serializer):
    """Serializer for streak information."""
    currentStreak = serializers.IntegerField()
    longestStreak = serializers.IntegerField()
    practicesLast30Days = serializers.IntegerField()
    practiceCalendar = PracticeCalendarDaySerializer(many=True)


class UserStatsSerializer(serializers.Serializer):
    """Serializer for GET /users/me/stats response."""
    totalTests = serializers.IntegerField()
    averageScores = ScoresSerializer()
    bestScores = ScoresSerializer()
    recentAverages = ScoresSerializer()
    improvement = ImprovementSerializer(allow_null=True)
    chartData = ChartDataPointSerializer(many=True)
    streak = StreakDataSerializer()
