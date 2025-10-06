from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router for ViewSets
router = DefaultRouter()
router.register(r'employees', views.EmployeeViewSet)
router.register(r'attendance', views.AttendanceRecordViewSet)
router.register(r'face-detections', views.FaceDetectionViewSet)
router.register(r'system-logs', views.SystemLogViewSet)
router.register(r'cameras', views.CameraViewSet)
router.register(r'notifications', views.NotificationViewSet)
router.register(r'system-config', views.SystemConfigurationViewSet)
router.register(r'ai-models', views.AIModelSettingsViewSet)
router.register(r'performance-metrics', views.PerformanceMetricsViewSet)

# URL patterns
urlpatterns = [
    path('', include(router.urls)),

    # Authentication endpoints
    path('auth/login/', views.login_view, name='auth-login'),
    path('auth/logout/', views.logout_view, name='auth-logout'),
    path('auth/user/', views.user_view, name='auth-user'),

    # Dashboard endpoints
    path('dashboard/stats/', views.dashboard_stats, name='dashboard-stats'),

    # Face recognition endpoints
    path('face-recognition/recognize/', views.face_recognition, name='face-recognition'),
    path('face-recognition/start/', views.start_face_recognition, name='start-face-recognition'),
    path('face-recognition/stop/', views.stop_face_recognition, name='stop-face-recognition'),

    # System endpoints
    path('system/health/', views.system_health, name='system-health'),

    # Advanced AI endpoints
    path('analytics/', views.analytics, name='analytics'),
    path('face-recognition/scan/', views.ai_scan, name='ai-scan'),

    # Live camera and logging endpoints
    path('cameras/<str:camera_id>/feed/', views.live_camera_feed, name='live-camera-feed'),
    path('daily-logs/', views.daily_logs, name='daily-logs'),
    path('capture-screenshot/', views.capture_screenshot, name='capture-screenshot'),

    # Advanced system management endpoints
    path('system/status/', views.get_system_status, name='system-status'),
    path('system/optimize/', views.optimize_system_performance, name='optimize-performance'),
    path('system/record-metrics/', views.record_system_metrics, name='record-system-metrics'),
    path('ai-models/<uuid:model_id>/performance/', views.update_ai_model_performance, name='update-ai-performance'),
    path('performance/trends/', views.get_performance_trends, name='performance-trends'),
]