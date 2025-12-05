"""
URL configuration for bandsmith project.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from speaking.views import health, auth, runs, admin_views
from speaking.admin import admin_site

router = DefaultRouter()
router.register(r'api/admin/banks', admin_views.BankItemViewSet, basename='bankitem')
router.register(r'api/admin/topics', admin_views.TopicViewSet, basename='topic')

urlpatterns = [
    # Admin API endpoints - router handles /admin/banks and /admin/topics
    # IMPORTANT: These must come BEFORE the Django admin path to avoid URL conflicts
    path('api/admin/banks/generate-questions', admin_views.generate_questions, name='generate-questions'),
    path('', include(router.urls)),
    path('admin/', admin_site.urls),  # Django admin with enforced authentication
    path('health', health.health_check, name='health'),
    path('auth/login', auth.login_view, name='login'),
    path('auth/register', auth.register_view, name='register'),
    path('auth/me', auth.me_view, name='me'),
    path('runs', runs.create_run, name='create-run'),
    path('runs/<uuid:run_id>/result', runs.get_result, name='get-result'),
    path('runs/<uuid:run_id>/parts/<int:part_number>/upload-url', runs.get_upload_url, name='get-upload-url'),
    path('runs/<uuid:run_id>/parts/<int:part_number>/submit', runs.submit_part, name='submit-part'),
    path('questions/<int:part_number>', runs.get_questions, name='get-questions'),
    path('users/me/runs', runs.get_user_runs, name='get-user-runs'),
    path('users/me/stats', runs.get_user_stats, name='get-user-stats'),
]

