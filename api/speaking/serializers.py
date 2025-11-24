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
        try:
            topic = Topic.objects.get(id=topic_id)
        except Topic.DoesNotExist:
            raise serializers.ValidationError({
                'topic_id': f'Topic with id {topic_id} does not exist.'
            })
        validated_data['topic'] = topic
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        if 'topic_id' in validated_data:
            topic_id = validated_data.pop('topic_id')
            try:
                topic = Topic.objects.get(id=topic_id)
            except Topic.DoesNotExist:
                raise serializers.ValidationError({
                    'topic_id': f'Topic with id {topic_id} does not exist.'
                })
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
