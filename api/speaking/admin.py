from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Topic, BankItem, Run, PartAttempt, EvaluationResult


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_staff', 'date_joined']
    list_filter = ['role', 'is_staff', 'is_superuser']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(BankItem)
class BankItemAdmin(admin.ModelAdmin):
    list_display = ['text', 'topic', 'type', 'status', 'created_at']
    list_filter = ['type', 'status', 'topic']
    search_fields = ['text']


@admin.register(Run)
class RunAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(PartAttempt)
class PartAttemptAdmin(admin.ModelAdmin):
    list_display = ['id', 'run', 'part_number', 'status', 'created_at']
    list_filter = ['status', 'part_number']
    readonly_fields = ['id', 'created_at']


@admin.register(EvaluationResult)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = ['id', 'part_attempt', 'overall', 'created_at']
    readonly_fields = ['id', 'created_at']

