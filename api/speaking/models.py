"""
Django models for the speaking app.
"""

import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.contrib.postgres.fields import ArrayField


class User(AbstractUser):
    """Custom user model with UUID primary key and role field."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(
        max_length=10,
        choices=[('ADMIN', 'ADMIN'), ('LEARNER', 'LEARNER')],
        default='LEARNER'
    )

    def __str__(self):
        return self.username


class Topic(models.Model):
    """Topic for organizing bank items (e.g., "Work", "Hobbies", "Travel")."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class BankItem(models.Model):
    """Question bank item for Parts 1, 2, or 3."""
    TYPE_CHOICES = [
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
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    text = models.TextField()
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='bank_items')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.type} - {self.text[:50]}..."


class Run(models.Model):
    """A complete speaking test run (Parts 1, 2, 3)."""
    STATUS_CHOICES = [
        ('PENDING', 'PENDING'),
        ('IN_PROGRESS', 'IN_PROGRESS'),
        ('COMPLETED', 'COMPLETED'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='runs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    final_feedback_json = models.JSONField(default=None, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Run {self.id} - {self.status}"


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
    question_index = models.IntegerField(
        default=0,
        help_text="Index of the question within the part (0-based). For Part 1 and 3 with multiple questions, this distinguishes between questions."
    )
    bank_item = models.ForeignKey(
        'BankItem',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='part_attempts'
    )
    object_key = models.CharField(max_length=500, blank=True, null=True)  # S3 key
    duration_secs = models.IntegerField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='UPLOADED')
    transcript_json = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('run', 'part_number', 'question_index')]
        ordering = ['part_number', 'question_index']

    def __str__(self):
        return f"Part {self.part_number} - Run {self.run.id} - {self.status}"


class EvaluationResult(models.Model):
    """Evaluation result for a PartAttempt, storing Azure assessment data."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    part_attempt = models.OneToOneField(
        PartAttempt,
        on_delete=models.CASCADE,
        related_name='evaluation_result'
    )
    # Legacy fields (kept for backward compatibility)
    fc = models.FloatField()  # Fluency & Coherence
    lr = models.FloatField()  # Lexical Resource
    gra = models.FloatField()  # Grammar Range & Accuracy
    prn = models.FloatField()  # Pronunciation
    overall = models.FloatField()
    tips = models.JSONField(default=list)
    # Azure summary stored as JSON
    eval_json = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Evaluation for PartAttempt {self.part_attempt.id}"


class KBArticle(models.Model):
    """Knowledge Base article for providing teaching tips in feedback generation."""
    PART_CHOICES = [
        ('1', 'Part 1'),
        ('2', 'Part 2'),
        ('3', 'Part 3'),
        ('general', 'General'),
    ]
    CRITERION_CHOICES = [
        ('fluency', 'Fluency'),
        ('vocab', 'Vocabulary'),
        ('grammar', 'Grammar'),
        ('pronunciation', 'Pronunciation'),
        ('general', 'General'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    part = models.CharField(
        max_length=10,
        choices=PART_CHOICES,
        help_text="Which part this tip is targeted at: 1, 2, 3, or general."
    )
    criterion = models.CharField(
        max_length=20,
        choices=CRITERION_CHOICES,
        help_text="fluency, vocab, grammar, pronunciation, or general."
    )
    band_min = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Minimum band score for this article (nullable)."
    )
    band_max = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Maximum band score for this article (nullable)."
    )
    tags = ArrayField(
        models.TextField(),
        default=list,
        blank=True,
        help_text="Use only known issue tags (e.g. from FLUENCY_TAGS, GRAMMAR_TAGS, etc.). Tags should come from the fixed vocabularies defined in evaluation_schema.py."
    )
    title = models.CharField(max_length=200, help_text="Short title for the article.")
    body_markdown = models.TextField(
        help_text="Short teaching content in markdown format (not huge essay)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['part', 'criterion'], name='speaking_kb_part_b0c35d_idx'),
            models.Index(fields=['band_min', 'band_max'], name='speaking_kb_band_mi_16ca26_idx'),
        ]

    def __str__(self):
        return f"{self.title} ({self.part}/{self.criterion})"

