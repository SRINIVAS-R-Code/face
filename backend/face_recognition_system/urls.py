"""
URL configuration for face_recognition_system project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.shortcuts import redirect

def api_root(request):
    """API root view with available endpoints"""
    return JsonResponse({
        "message": "Face Recognition System API",
        "version": "1.0.0",
        "documentation": "/api/",
        "endpoints": {
            "authentication": {
                "login": "/api/auth/login/",
                "logout": "/api/auth/logout/",
                "user": "/api/auth/user/"
            },
            "employees": "/api/employees/",
            "attendance": "/api/attendance/",
            "face_recognition": {
                "recognize": "/api/face-recognition/recognize/",
                "start": "/api/face-recognition/start/",
                "stop": "/api/face-recognition/stop/"
            },
            "analytics": "/api/analytics/",
            "system_health": "/api/system/health/",
            "cameras": "/api/cameras/",
            "logs": "/api/daily-logs/"
        },
        "admin_interface": "/admin/",
        "status": "running"
    })

urlpatterns = [
    path("", api_root, name="api-root"),  # Root API view
    path("admin/", admin.site.urls),  # Django admin interface
    path("api/", include("attendance.urls")),  # API endpoints
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
