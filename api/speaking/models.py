import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom User model with role field."""
    ROLE_CHOICES = [
        ('ADMIN', 'ADMIN'),
        ('LEARNER', 'LEARNER'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='LEARNER')
    
    def __str__(self):
        return f"{self.username} ({self.role})"


class Topic(models.Model):
    """Topic for organizing bank items."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name


class BankItem(models.Model):
    """Question bank item for IELTS speaking parts."""
    PART_CHOICES = [
        ('PART1', 'PART1'),
        ('PART2', 'PART2'),
        ('PART3', 'PART3'),
    ]
    
    STATUS_CHOICES = [
        ('DRAFT', 'DRAFT'),
        ('APPROVED', 'APPROVED'),
        ('ARCHIVED', 'ARCHIVED'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='bank_items')
    type = models.CharField(max_length=10, choices=PART_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.type} - {self.text[:50]}"


class Run(models.Model):
    """A speaking test run for a user."""
    STATUS_CHOICES = [
        ('PENDING', 'PENDING'),
        ('IN_PROGRESS', 'IN_PROGRESS'),
        ('COMPLETED', 'COMPLETED'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='runs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Run {self.id} - {self.user.username} - {self.status}"


class PartAttempt(models.Model):
    """An attempt for a specific part (1, 2, or 3) of a run."""
    STATUS_CHOICES = [
        ('UPLOADED', 'UPLOADED'),
        ('QUEUED', 'QUEUED'),
        ('SCORING', 'SCORING'),
        ('DONE', 'DONE'),
        ('FAILED', 'FAILED'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(Run, on_delete=models.CASCADE, related_name='part_attempts')
    part_number = models.IntegerField()  # 1, 2, or 3
    object_key = models.CharField(max_length=500, blank=True, null=True)  # S3 key
    duration_secs = models.IntegerField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='UPLOADED')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['run', 'part_number']
        ordering = ['part_number']
    
    def __str__(self):
        return f"Part {self.part_number} - Run {self.run.id} - {self.status}"


class EvaluationResult(models.Model):
    """Evaluation results for a part attempt."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    part_attempt = models.OneToOneField(PartAttempt, on_delete=models.CASCADE, related_name='evaluation_result')
    fc = models.FloatField()  # Fluency & Coherence
    lr = models.FloatField()  # Lexical Resource
    gra = models.FloatField()  # Grammar Range & Accuracy
    prn = models.FloatField()  # Pronunciation
    overall = models.FloatField()
    tips = models.JSONField(default=list)  # List of tip strings
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Result for {self.part_attempt} - Overall: {self.overall}"

