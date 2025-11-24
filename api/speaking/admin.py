from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.utils import timezone
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse
from datetime import timedelta
from .models import User, Topic, BankItem, Run, PartAttempt, EvaluationResult


# Custom AdminSite that enforces authentication
class SecureAdminSite(admin.AdminSite):
    """Custom admin site that always requires authentication."""
    
    def login(self, request, extra_context=None):
        """Override login to ensure proper authentication."""
        # If user is already authenticated but not staff, log them out
        if request.user.is_authenticated and not request.user.is_staff:
            logout(request)
        return super().login(request, extra_context)
    
    def index(self, request, extra_context=None):
        """Override index to ensure user is authenticated and staff."""
        if not request.user.is_authenticated or not request.user.is_staff:
            return redirect(self.login_url + '?next=' + request.path)
        return super().index(request, extra_context)


# Create custom admin site instance
admin_site = SecureAdminSite(name='admin')


# Custom filter for last login
class LastLoginFilter(admin.SimpleListFilter):
    title = 'last login'
    parameter_name = 'last_login'

    def lookups(self, request, model_admin):
        return (
            ('never', 'Never logged in'),
            ('today', 'Today'),
            ('week', 'Last 7 days'),
            ('month', 'Last 30 days'),
            ('3months', 'Last 90 days'),
            ('older', 'More than 90 days ago'),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        if self.value() == 'never':
            return queryset.filter(last_login__isnull=True)
        elif self.value() == 'today':
            return queryset.filter(last_login__date=now.date())
        elif self.value() == 'week':
            return queryset.filter(last_login__gte=now - timedelta(days=7))
        elif self.value() == 'month':
            return queryset.filter(last_login__gte=now - timedelta(days=30))
        elif self.value() == '3months':
            return queryset.filter(last_login__gte=now - timedelta(days=90))
        elif self.value() == 'older':
            return queryset.filter(last_login__lt=now - timedelta(days=90))
        return queryset


@admin.register(User, site=admin_site)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_staff', 'is_active', 'date_joined', 'last_login_display', 'days_since_login']
    list_filter = ['role', 'is_staff', 'is_superuser', 'is_active', 'date_joined', LastLoginFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    readonly_fields = ['date_joined', 'last_login']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )
    
    # Add batch actions
    actions = ['batch_deactivate_users', 'batch_activate_users']
    
    def last_login_display(self, obj):
        """Display last login with formatting."""
        if obj.last_login:
            return obj.last_login.strftime('%Y-%m-%d %H:%M:%S')
        return format_html('<span style="color: #999;">Never</span>')
    last_login_display.short_description = 'Last Login'
    last_login_display.admin_order_field = 'last_login'
    
    def days_since_login(self, obj):
        """Display days since last login with color coding."""
        if not obj.last_login:
            return format_html('<span style="color: #dc2626; font-weight: bold;">Never</span>')
        
        days_ago = (timezone.now() - obj.last_login).days
        
        if days_ago == 0:
            return format_html('<span style="color: #10b981;">Today</span>')
        elif days_ago < 7:
            formatted_text = '<span style="color: #10b981;">{} days ago</span>'.format(days_ago)
            return format_html(formatted_text)
        elif days_ago < 30:
            formatted_text = '<span style="color: #f59e0b;">{} days ago</span>'.format(days_ago)
            return format_html(formatted_text)
        elif days_ago < 90:
            formatted_text = '<span style="color: #ef4444;">{} days ago</span>'.format(days_ago)
            return format_html(formatted_text)
        else:
            formatted_text = '<span style="color: #dc2626; font-weight: bold;">{} days ago</span>'.format(days_ago)
            return format_html(formatted_text)
    days_since_login.short_description = 'Days Since Login'
    days_since_login.admin_order_field = 'last_login'
    
    @admin.action(description='Deactivate selected users')
    def batch_deactivate_users(self, request, queryset):
        """Batch deactivate selected users."""
        count = queryset.update(is_active=False)
        self.message_user(
            request,
            f"Successfully deactivated {count} user(s).",
            level='success'
        )
    batch_deactivate_users.short_description = "Deactivate selected users"
    
    @admin.action(description='Activate selected users')
    def batch_activate_users(self, request, queryset):
        """Batch activate selected users."""
        count = queryset.update(is_active=True)
        self.message_user(
            request,
            f"Successfully activated {count} user(s).",
            level='success'
        )
    batch_activate_users.short_description = "Activate selected users"


@admin.register(Topic, site=admin_site)
class TopicAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(BankItem, site=admin_site)
class BankItemAdmin(admin.ModelAdmin):
    list_display = ['text', 'topic', 'type', 'status', 'created_at']
    list_filter = ['type', 'status', 'topic']
    search_fields = ['text']


@admin.register(Run, site=admin_site)
class RunAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(PartAttempt, site=admin_site)
class PartAttemptAdmin(admin.ModelAdmin):
    list_display = ['id', 'run', 'part_number', 'status', 'created_at']
    list_filter = ['status', 'part_number']
    readonly_fields = ['id', 'created_at']


@admin.register(EvaluationResult, site=admin_site)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = ['id', 'part_attempt', 'overall', 'created_at']
    readonly_fields = ['id', 'created_at']

