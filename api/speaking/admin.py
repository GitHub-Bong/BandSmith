"""
Django admin configuration for the speaking app.
"""
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Topic, BankItem, Run, PartAttempt, EvaluationResult, KBArticle


class BandSmithAdminSite(AdminSite):
    """Custom admin site with enforced authentication."""
    site_header = "BandSmith Administration"
    site_title = "BandSmith Admin"
    index_title = "Welcome to BandSmith Administration"


# Create custom admin site instance
admin_site = BandSmithAdminSite(name='bandsmith_admin')


@admin.register(User, site=admin_site)
class UserAdmin(BaseUserAdmin):
    """Admin interface for User model."""
    list_display = ['username', 'email', 'role', 'is_staff', 'is_active', 'date_joined']
    list_filter = ['role', 'is_staff', 'is_active', 'date_joined']
    search_fields = ['username', 'email']
    ordering = ['-date_joined']


@admin.register(Topic, site=admin_site)
class TopicAdmin(admin.ModelAdmin):
    """Admin interface for Topic model."""
    list_display = ['name', 'description', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['name', 'description']
    ordering = ['-created_at']


@admin.register(BankItem, site=admin_site)
class BankItemAdmin(admin.ModelAdmin):
    """Admin interface for BankItem model."""
    list_display = ['type', 'status', 'text_preview', 'topic', 'created_at', 'updated_at']
    list_filter = ['type', 'status', 'created_at', 'updated_at']
    search_fields = ['text', 'topic__name']
    ordering = ['-created_at']
    
    def text_preview(self, obj):
        """Show first 50 characters of text."""
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Text Preview'


@admin.register(Run, site=admin_site)
class RunAdmin(admin.ModelAdmin):
    """Admin interface for Run model."""
    list_display = ['id', 'user', 'status', 'created_at', 'updated_at']
    list_filter = ['status', 'created_at', 'updated_at']
    search_fields = ['user__username', 'id']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(PartAttempt, site=admin_site)
class PartAttemptAdmin(admin.ModelAdmin):
    """Admin interface for PartAttempt model."""
    list_display = ['id', 'run', 'part_number', 'question_index', 'status', 'created_at']
    list_filter = ['part_number', 'status', 'created_at']
    search_fields = ['run__id', 'id']
    readonly_fields = ['id', 'created_at']
    ordering = ['part_number', 'question_index']


@admin.register(EvaluationResult, site=admin_site)
class EvaluationResultAdmin(admin.ModelAdmin):
    """Admin interface for EvaluationResult model."""
    list_display = ['id', 'part_attempt', 'overall', 'created_at']
    list_filter = ['created_at']
    search_fields = ['part_attempt__id', 'id']
    readonly_fields = ['id', 'created_at']
    ordering = ['-created_at']


@admin.register(KBArticle, site=admin_site)
class KBArticleAdmin(admin.ModelAdmin):
    """Admin interface for Knowledge Base articles used in feedback generation."""
    list_display = ['title', 'part', 'criterion', 'band_range_display', 'tags_display', 'updated_at']
    list_filter = ['part', 'criterion', 'created_at', 'updated_at']
    search_fields = ['title', 'body_markdown']

    fieldsets = (
        ('Basic Info', {
            'fields': ('title', 'body_markdown'),
            'description': 'The teaching tip content that will be shown to GPT as inspiration'
        }),
        ('Targeting', {
            'fields': ('part', 'criterion', 'band_min', 'band_max', 'tags'),
            'description': 'These fields determine when this article will be retrieved. '
                         'Tags can include: (1) Tags from evaluation_schema.py vocabularies '
                         '(e.g., "frequent_fillers", "tense_consistency"), (2) System-derived tags '
                         'like "fluency_low", "vocab_low", "grammar_low", "pronunciation_low" '
                         '(added when bands < 6.0), or (3) Issue tags like "mispronunciation", "monotone".'
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['id', 'created_at', 'updated_at']

    def band_range_display(self, obj):
        """Display band range in a readable format."""
        if obj.band_min is not None and obj.band_max is not None:
            return f"{obj.band_min}-{obj.band_max}"
        elif obj.band_min is not None:
            return f"≥{obj.band_min}"
        elif obj.band_max is not None:
            return f"≤{obj.band_max}"
        return "Any"
    band_range_display.short_description = 'Band Range'
    band_range_display.admin_order_field = 'band_min'

    def tags_display(self, obj):
        """Display tags as comma-separated list."""
        if obj.tags:
            tags_str = ", ".join(obj.tags[:3])
            if len(obj.tags) > 3:
                tags_str += f" (+{len(obj.tags) - 3} more)"
            return tags_str
        return "—"
    tags_display.short_description = 'Tags'

