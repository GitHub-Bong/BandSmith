"""
URL configuration for bandsmith project.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from speaking.views import health, auth, runs, admin_views

router = DefaultRouter()
router.register(r'admin/banks', admin_views.BankItemViewSet, basename='bankitem')
router.register(r'admin/topics', admin_views.TopicViewSet, basename='topic')

urlpatterns = [
    path('admin/', admin.site.urls),  # Django admin
    path('health', health.health_check, name='health'),
    path('auth/login', auth.login_view, name='login'),
    path('auth/register', auth.register_view, name='register'),
    path('auth/me', auth.me_view, name='me'),
    path('runs', runs.create_run, name='create-run'),
    path('runs/<uuid:run_id>/result', runs.get_result, name='get-result'),
    # Admin endpoints - note: router adds /api/ prefix, but API spec says /admin/banks
    # We'll use /api/admin/banks for now and can adjust if needed
    path('', include(router.urls)),
]

