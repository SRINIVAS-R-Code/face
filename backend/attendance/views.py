from django.shortcuts import render
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q, Avg
from django.db import models
from datetime import datetime, timedelta, time as dt_time
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from datetime import datetime, timedelta
import base64
import cv2
import numpy as np
import os
import json
import random
import time
from .models import Employee, AttendanceRecord, FaceDetection, SystemLog, Camera, Notification, SystemConfiguration, AIModelSettings, PerformanceMetrics
from .utils import PerformanceMonitor, Timer, record_system_metrics
from .serializers import (
    EmployeeSerializer, AttendanceRecordSerializer, AttendanceSummarySerializer,
    FaceDetectionSerializer, SystemLogSerializer, CameraSerializer,
    DashboardStatsSerializer, FaceRecognitionRequestSerializer,
    FaceRecognitionResponseSerializer, NotificationSerializer,
    SystemConfigurationSerializer, AIModelSettingsSerializer,
    PerformanceMetricsSerializer, SystemConfigUpdateSerializer,
    PerformanceDashboardSerializer
)


# Authentication Views
@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Handle user login"""
    try:
        username = request.data.get('username')
        password = request.data.get('password')

        if not username or not password:
            return Response(
                {'error': 'Username and password are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Try to find employee profile by email
            employee = Employee.objects.filter(email=user.email).first()

            return Response({
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'employee_id': employee.employee_id if employee else None,
                    'name': employee.name if employee else f"{user.first_name} {user.last_name}".strip() or user.username,
                    'department': employee.department if employee else 'General',
                    'position': employee.position if employee else 'Staff'
                },
                'session_id': request.session.session_key,
                'message': 'Login successful'
            })
        else:
            return Response(
                {'error': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )

    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Handle user logout"""
    try:
        logout(request)
        return Response({'message': 'Logout successful'})
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_view(request):
    """Get current user information"""
    try:
        user = request.user
        employee = Employee.objects.filter(user=user).first()

        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'employee_id': employee.employee_id if employee else None,
                'name': employee.name if employee else user.get_full_name(),
                'department': employee.department if employee else None,
                'position': employee.position if employee else None
            }
        })
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

class EmployeeViewSet(viewsets.ModelViewSet):
    """ViewSet for Employee model - Generic for all industries"""
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active employees"""
        queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    """ViewSet for AttendanceRecord model"""
    queryset = AttendanceRecord.objects.all()
    serializer_class = AttendanceRecordSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = AttendanceRecord.objects.select_related('employee')
        date = self.request.query_params.get('date')
        if date:
            queryset = queryset.filter(date=date)
        return queryset

    @action(detail=False, methods=['get'])
    def today(self, request):
        """Get today's attendance records"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(date=today)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get attendance summary for today"""
        today = timezone.now().date()
        total_employees = Employee.objects.filter(is_active=True).count()
        present_today = AttendanceRecord.objects.filter(
            date=today, status='present'
        ).count()
        absent_today = total_employees - present_today
        late_today = AttendanceRecord.objects.filter(
            date=today, status='late'
        ).count()

        attendance_rate = (present_today / total_employees * 100) if total_employees > 0 else 0

        data = {
            'total_employees': total_employees,
            'present_today': present_today,
            'absent_today': absent_today,
            'late_today': late_today,
            'attendance_rate': round(attendance_rate, 2)
        }

        serializer = AttendanceSummarySerializer(data)
        return Response(serializer.data)


class FaceDetectionViewSet(viewsets.ModelViewSet):
    """ViewSet for FaceDetection model"""
    queryset = FaceDetection.objects.select_related('employee')
    serializer_class = FaceDetectionSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent face detections"""
        limit = int(request.query_params.get('limit', 50))
        queryset = self.get_queryset()[:limit]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class SystemLogViewSet(viewsets.ModelViewSet):
    """ViewSet for SystemLog model"""
    queryset = SystemLog.objects.select_related('user')
    serializer_class = SystemLogSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def unresolved(self, request):
        """Get unresolved system logs"""
        queryset = self.get_queryset().filter(resolved=False)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class CameraViewSet(viewsets.ModelViewSet):
    """ViewSet for Camera model"""
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active cameras"""
        queryset = self.get_queryset().filter(is_active=True, status='active')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet for Notification model"""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Get unread notifications"""
        queryset = self.get_queryset().filter(is_read=False)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        serializer = self.get_serializer(notification)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({'message': 'All notifications marked as read'})

    @action(detail=False, methods=['post'])
    def create_camera_access(self, request):
        """Create camera access notification"""
        user_id = request.data.get('user_id')
        camera_name = request.data.get('camera_name', 'Unknown Camera')
        location = request.data.get('location', 'Unknown Location')
        activity = request.data.get('activity', 'camera_access')

        try:
            user = User.objects.get(id=user_id) if user_id else None
        except User.DoesNotExist:
            user = None

        # Define notification details based on activity type
        activity_config = {
            'camera_started': {
                'type': 'camera_access',
                'title': 'Camera Started',
                'message': f'User started camera: {camera_name} at {location}',
                'priority': 'medium'
            },
            'camera_paused': {
                'type': 'user_activity',
                'title': 'Camera Paused',
                'message': f'User paused camera: {camera_name} at {location}',
                'priority': 'low'
            },
            'camera_resumed': {
                'type': 'user_activity',
                'title': 'Camera Resumed',
                'message': f'User resumed camera: {camera_name} at {location}',
                'priority': 'low'
            },
            'camera_stopped': {
                'type': 'user_activity',
                'title': 'Camera Stopped',
                'message': f'User stopped camera: {camera_name} at {location}',
                'priority': 'medium'
            },
            'recording_started': {
                'type': 'user_activity',
                'title': 'Recording Started',
                'message': f'User started recording on camera: {camera_name} at {location}',
                'priority': 'high'
            },
            'recording_stopped': {
                'type': 'user_activity',
                'title': 'Recording Stopped',
                'message': f'User stopped recording on camera: {camera_name} at {location}',
                'priority': 'high'
            },
            'snapshot_captured': {
                'type': 'user_activity',
                'title': 'Snapshot Captured',
                'message': f'User captured snapshot from camera: {camera_name} at {location}',
                'priority': 'medium'
            },
            'user_logout': {
                'type': 'user_activity',
                'title': 'User Logout',
                'message': f'User logged out from: {camera_name} at {location}',
                'priority': 'low'
            },
            'camera_access': {
                'type': 'camera_access',
                'title': 'Camera Access Detected',
                'message': f'User accessed camera: {camera_name} at {location}',
                'priority': 'medium'
            }
        }

        config = activity_config.get(activity, activity_config['camera_access'])

        notification = Notification.objects.create(
            type=config['type'],
            title=config['title'],
            message=config['message'],
            priority=config['priority'],
            user=user,
            data={
                'camera_name': camera_name,
                'location': location,
                'activity': activity,
                'activity_time': timezone.now().isoformat(),
                'user_id': user_id
            }
        )

        serializer = self.get_serializer(notification)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class SystemConfigurationViewSet(viewsets.ModelViewSet):
    """ViewSet for SystemConfiguration model"""
    queryset = SystemConfiguration.objects.all()
    serializer_class = SystemConfigurationSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user if self.request.user.is_authenticated else None)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user if self.request.user.is_authenticated else None)

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Get configurations by type"""
        config_type = request.query_params.get('type')
        if config_type:
            queryset = self.get_queryset().filter(config_type=config_type, is_active=True)
        else:
            queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def bulk_update(self, request):
        """Bulk update system configurations"""
        serializer = SystemConfigUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        updated_configs = []
        for config_data in serializer.validated_data['configurations']:
            config, created = SystemConfiguration.objects.update_or_create(
                key=config_data['key'],
                defaults={
                    'value': config_data['value'],
                    'config_type': config_data.get('config_type', 'general'),
                    'description': config_data.get('description', ''),
                    'is_active': config_data.get('is_active', True),
                    'updated_by': request.user if request.user.is_authenticated else None
                }
            )
            updated_configs.append(config)

        serializer = self.get_serializer(updated_configs, many=True)
        return Response(serializer.data)


class AIModelSettingsViewSet(viewsets.ModelViewSet):
    """ViewSet for AIModelSettings model"""
    queryset = AIModelSettings.objects.all()
    serializer_class = AIModelSettingsSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active AI models"""
        queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Get models by type"""
        model_type = request.query_params.get('type')
        if model_type:
            queryset = self.get_queryset().filter(model_type=model_type)
        else:
            queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_performance(self, request, pk=None):
        """Update model performance metrics"""
        model = self.get_object()
        avg_processing_time = request.data.get('avg_processing_time')
        accuracy_score = request.data.get('accuracy_score')

        if avg_processing_time is not None:
            model.avg_processing_time = avg_processing_time
        if accuracy_score is not None:
            model.accuracy_score = accuracy_score

        model.save()
        serializer = self.get_serializer(model)
        return Response(serializer.data)


class PerformanceMetricsViewSet(viewsets.ModelViewSet):
    """ViewSet for PerformanceMetrics model"""
    queryset = PerformanceMetrics.objects.all()
    serializer_class = PerformanceMetricsSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = PerformanceMetrics.objects.all()
        metric_type = self.request.query_params.get('type')
        component = self.request.query_params.get('component')
        hours = self.request.query_params.get('hours')

        if metric_type:
            queryset = queryset.filter(metric_type=metric_type)
        if component:
            queryset = queryset.filter(component=component)
        if hours:
            try:
                hours_ago = timezone.now() - timedelta(hours=int(hours))
                queryset = queryset.filter(timestamp__gte=hours_ago)
            except ValueError:
                pass

        return queryset

    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get performance dashboard data"""
        # Get latest metrics for each type
        latest_metrics = {}
        for metric_type in ['cpu_usage', 'memory_usage', 'disk_usage', 'active_connections']:
            latest = self.get_queryset().filter(metric_type=metric_type).first()
            if latest:
                latest_metrics[metric_type] = latest.value

        # Calculate averages for last 24 hours
        yesterday = timezone.now() - timedelta(hours=24)
        recent_metrics = self.get_queryset().filter(timestamp__gte=yesterday)

        avg_response_time = recent_metrics.filter(metric_type='api_response_time').aggregate(
            avg=Avg('value'))['avg__value'] or 0

        error_rate = recent_metrics.filter(metric_type='error_rate').aggregate(
            avg=Avg('value'))['avg__value'] or 0

        uptime_hours = random.randint(20, 30)  # Mock uptime calculation

        dashboard_data = {
            'cpu_usage': latest_metrics.get('cpu_usage', 45.0),
            'memory_usage': latest_metrics.get('memory_usage', 62.0),
            'disk_usage': latest_metrics.get('disk_usage', 35.0),
            'active_connections': latest_metrics.get('active_connections', 23),
            'avg_response_time': round(avg_response_time, 3),
            'error_rate': round(error_rate, 2),
            'uptime_hours': uptime_hours,
            'last_updated': timezone.now()
        }

        serializer = PerformanceDashboardSerializer(dashboard_data)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def record_metric(self, request):
        """Record a new performance metric"""
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Additional API endpoints for advanced functionality
@api_view(['GET'])
def get_system_status(request):
    """Get comprehensive system status including AI models and performance"""
    try:
        # Get active AI models
        active_models = AIModelSettings.objects.filter(is_active=True)
        models_data = AIModelSettingsSerializer(active_models, many=True).data

        # Get recent performance metrics (last 1 hour)
        from django.utils import timezone
        one_hour_ago = timezone.now() - timezone.timedelta(hours=1)

        recent_metrics = PerformanceMetrics.objects.filter(
            timestamp__gte=one_hour_ago
        ).order_by('-timestamp')[:20]

        metrics_data = PerformanceMetricsSerializer(recent_metrics, many=True).data

        # Get system configuration
        system_configs = SystemConfiguration.objects.filter(is_active=True)
        config_data = SystemConfigurationSerializer(system_configs, many=True).data

        # Get current system health
        health_response = system_health(request)
        health_data = health_response.data if hasattr(health_response, 'data') else {}

        # Get performance summary
        from .utils import get_performance_summary, check_system_health
        perf_summary = get_performance_summary(hours=1)
        health_check = check_system_health()

        system_status = {
            'timestamp': timezone.now().isoformat(),
            'ai_models': {
                'active_count': active_models.count(),
                'models': models_data,
                'total_models': AIModelSettings.objects.count()
            },
            'performance': {
                'recent_metrics_count': len(metrics_data),
                'metrics': metrics_data,
                'total_metrics': PerformanceMetrics.objects.count(),
                'summary': perf_summary
            },
            'configuration': {
                'active_configs': len(config_data),
                'configs': config_data
            },
            'system_health': health_data,
            'health_check': health_check,
            'overall_status': health_check.get('status', 'unknown')
        }

        return Response(system_status)

    except Exception as e:
        return Response(
            {'error': str(e), 'status': 'error'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def record_system_metrics(request):
    """Manually trigger system metrics recording"""
    try:
        record_system_metrics()
        return Response({
            'success': True,
            'message': 'System metrics recorded successfully',
            'timestamp': timezone.now().isoformat()
        })
    except Exception as e:
        return Response(
            {'error': str(e), 'success': False},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def optimize_system_performance(request):
    """Optimize system performance based on current metrics"""
    try:
        # Analyze current performance metrics
        from django.utils import timezone
        one_hour_ago = timezone.now() - timezone.timedelta(hours=1)

        # Get average CPU and memory usage
        cpu_metrics = PerformanceMetrics.objects.filter(
            metric_type='cpu_usage',
            timestamp__gte=one_hour_ago
        )
        memory_metrics = PerformanceMetrics.objects.filter(
            metric_type='memory_usage',
            timestamp__gte=one_hour_ago
        )

        avg_cpu = cpu_metrics.aggregate(avg=Avg('value'))['avg__value'] or 0
        avg_memory = memory_metrics.aggregate(avg=Avg('value'))['avg__value'] or 0

        optimizations = []

        # CPU optimization recommendations
        if avg_cpu > 80:
            optimizations.append({
                'type': 'cpu_optimization',
                'severity': 'high',
                'recommendation': 'High CPU usage detected. Consider reducing AI scanning frequency.',
                'action': 'reduce_scanning_interval',
                'current_value': avg_cpu,
                'target_value': 70
            })

        # Memory optimization recommendations
        if avg_memory > 85:
            optimizations.append({
                'type': 'memory_optimization',
                'severity': 'high',
                'recommendation': 'High memory usage detected. Consider reducing concurrent processes.',
                'action': 'reduce_concurrent_processes',
                'current_value': avg_memory,
                'target_value': 75
            })

        # AI Model optimizations
        active_models = AIModelSettings.objects.filter(is_active=True)
        for model in active_models:
            if model.processing_threads > 2:
                optimizations.append({
                    'type': 'ai_model_optimization',
                    'severity': 'medium',
                    'recommendation': f'Reduce processing threads for {model.name} to improve performance.',
                    'action': 'reduce_model_threads',
                    'model_name': model.name,
                    'current_threads': model.processing_threads,
                    'recommended_threads': 2
                })

        # Apply automatic optimizations if requested
        if request.data.get('auto_apply', False):
            applied_changes = []

            for opt in optimizations:
                if opt['action'] == 'reduce_scanning_interval':
                    config, created = SystemConfiguration.objects.get_or_create(
                        key='ai_scanning_interval_seconds',
                        defaults={'value': '60', 'config_type': 'ai_model'}
                    )
                    if not created and int(config.value) < 60:
                        config.value = '60'
                        config.save()
                        applied_changes.append(f"Increased scanning interval to 60 seconds")

                elif opt['action'] == 'reduce_concurrent_processes':
                    config, created = SystemConfiguration.objects.get_or_create(
                        key='max_concurrent_users',
                        defaults={'value': '25', 'config_type': 'performance'}
                    )
                    if not created and int(config.value) > 25:
                        config.value = '25'
                        config.save()
                        applied_changes.append(f"Reduced max concurrent users to 25")

            if applied_changes:
                optimizations.append({
                    'type': 'applied_changes',
                    'changes': applied_changes
                })

        return Response({
            'success': True,
            'optimizations': optimizations,
            'total_recommendations': len(optimizations),
            'auto_applied': request.data.get('auto_apply', False)
        })

    except Exception as e:
        return Response(
            {'error': str(e), 'success': False},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def update_ai_model_performance(request, model_id):
    """Update AI model performance metrics"""
    try:
        model = AIModelSettings.objects.get(id=model_id)

        # Update performance metrics
        if 'processing_time' in request.data:
            model.avg_processing_time = request.data['processing_time']
        if 'accuracy' in request.data:
            model.accuracy_score = request.data['accuracy']

        model.save()

        # Record performance metric
        if 'processing_time' in request.data:
            PerformanceMetrics.objects.create(
                metric_type='face_detection_time' if model.model_type == 'face_detection' else 'face_recognition_time',
                value=request.data['processing_time'],
                unit='seconds',
                component=f'ai_model_{model.name}',
                metadata={'model_version': model.version, 'model_type': model.model_type}
            )

        serializer = AIModelSettingsSerializer(model)
        return Response(serializer.data)

    except AIModelSettings.DoesNotExist:
        return Response(
            {'error': 'AI model not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_performance_trends(request):
    """Get performance trends over time"""
    try:
        # Get time range (default last 24 hours)
        hours = int(request.query_params.get('hours', 24))
        from django.utils import timezone
        start_time = timezone.now() - timezone.timedelta(hours=hours)

        # Get metrics grouped by type
        metric_types = ['cpu_usage', 'memory_usage', 'api_response_time', 'face_detection_time']
        trends = {}

        for metric_type in metric_types:
            metrics = PerformanceMetrics.objects.filter(
                metric_type=metric_type,
                timestamp__gte=start_time
            ).order_by('timestamp')

            # Group by hour for trend analysis
            hourly_data = {}
            for metric in metrics:
                hour_key = metric.timestamp.strftime('%Y-%m-%d %H:00')
                if hour_key not in hourly_data:
                    hourly_data[hour_key] = []
                hourly_data[hour_key].append(metric.value)

            # Calculate hourly averages
            trend_data = []
            for hour, values in sorted(hourly_data.items()):
                avg_value = sum(values) / len(values)
                trend_data.append({
                    'timestamp': hour,
                    'average': round(avg_value, 2),
                    'count': len(values),
                    'min': min(values),
                    'max': max(values)
                })

            trends[metric_type] = trend_data

        return Response({
            'trends': trends,
            'time_range_hours': hours,
            'total_data_points': sum(len(data) for data in trends.values())
        })

    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def dashboard_stats(request):
    """Get dashboard statistics"""
    today = timezone.now().date()

    # Employee statistics
    total_employees = Employee.objects.filter(is_active=True).count()
    active_employees = Employee.objects.filter(is_active=True).count()

    # Attendance statistics
    today_attendance = AttendanceRecord.objects.filter(date=today).count()
    present_today = AttendanceRecord.objects.filter(date=today, status='present').count()
    absent_today = AttendanceRecord.objects.filter(date=today, status='absent').count()
    attendance_rate = (present_today / total_employees * 100) if total_employees > 0 else 0

    # Face detection statistics
    total_detections = FaceDetection.objects.count()
    recognized_faces = FaceDetection.objects.filter(status='recognized').count()
    unknown_faces = FaceDetection.objects.filter(status='unknown').count()

    # Camera statistics
    active_cameras = Camera.objects.filter(is_active=True, status='active').count()

    # System health (simplified)
    system_health = "Healthy"

    data = {
        'total_employees': total_employees,
        'active_employees': active_employees,
        'today_attendance': today_attendance,
        'present_today': present_today,
        'absent_today': absent_today,
        'attendance_rate': round(attendance_rate, 2),
        'total_detections': total_detections,
        'recognized_faces': recognized_faces,
        'unknown_faces': unknown_faces,
        'active_cameras': active_cameras,
        'system_health': system_health
    }

    serializer = DashboardStatsSerializer(data)
    return Response(serializer.data)


@api_view(['POST'])
def face_recognition(request):
    """Face recognition endpoint with performance monitoring"""
    with Timer('face_recognition', 'api') as timer:
        try:
            serializer = FaceRecognitionRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            # Start face processing timer
            processing_start = time.time()

            # Decode base64 image
            image_data = base64.b64decode(serializer.validated_data['image'].split(',')[1])
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            # Mock face recognition (replace with actual implementation)
            results = []
            attendance_updates = []

            # Simulate face detection
            import random
            num_faces = random.randint(0, 3)

            for i in range(num_faces):
                confidence = random.uniform(50, 95)
                recognized = confidence > 70

                if recognized:
                    # Get random employee
                    employees = list(Employee.objects.filter(is_active=True))
                    if employees:
                        employee = random.choice(employees)

                        # Create face detection record
                        FaceDetection.objects.create(
                            employee=employee,
                            confidence=confidence,
                            status='recognized',
                            location=serializer.validated_data.get('location', 'Unknown'),
                            bounding_box={'x': 100, 'y': 100, 'w': 200, 'h': 200}
                        )

                        # Auto-mark attendance
                        today = timezone.now().date()
                        attendance, created = AttendanceRecord.objects.get_or_create(
                            employee=employee,
                            date=today,
                            defaults={
                                'status': 'present',
                                'check_in_time': timezone.now().time(),
                                'confidence_score': confidence,
                                'location': serializer.validated_data.get('location', 'Unknown')
                            }
                        )

                        if created:
                            attendance_updates.append({
                                'employee_id': employee.employee_id,
                                'employee_name': employee.name,
                                'action': 'check_in',
                                'time': timezone.now().time().strftime('%H:%M:%S')
                            })

                        results.append({
                            'recognized': True,
                            'employee_id': employee.employee_id,
                            'name': employee.name,
                            'confidence': confidence,
                            'location': (100, 100, 200, 200)
                        })
                    else:
                        results.append({
                            'recognized': False,
                            'confidence': confidence,
                            'location': (100, 100, 200, 200)
                        })
                else:
                    # Unknown face
                    FaceDetection.objects.create(
                        confidence=confidence,
                        status='unknown',
                        location=serializer.validated_data.get('location', 'Unknown'),
                        bounding_box={'x': 100, 'y': 100, 'w': 200, 'h': 200}
                    )

                    results.append({
                        'recognized': False,
                        'confidence': confidence,
                        'location': (100, 100, 200, 200)
                    })

            # Calculate processing time
            processing_time = time.time() - processing_start

            # Record face processing performance
            PerformanceMonitor.record_face_processing_time(
                'recognition',
                processing_time,
                confidence=confidence if 'confidence' in locals() else None
            )

            # Encode processed frame back to base64
            _, buffer = cv2.imencode('.jpg', frame)
            processed_image = base64.b64encode(buffer).decode('utf-8')

            response_data = {
                'success': True,
                'results': results,
                'attendance_updates': attendance_updates,
                'processed_image': f'data:image/jpeg;base64,{processed_image}',
                'processing_time': round(processing_time, 3)
            }

            response_serializer = FaceRecognitionResponseSerializer(response_data)
            return Response(response_serializer.data)

        except Exception as e:
            return Response(
                {'error': str(e), 'success': False},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@api_view(['POST'])
def start_face_recognition(request):
    """Start face recognition service"""
    # Mock implementation - in real system, this would start camera streams
    return Response({
        'success': True,
        'message': 'Face recognition started',
        'status': 'running'
    })


@api_view(['POST'])
def stop_face_recognition(request):
    """Stop face recognition service"""
    # Mock implementation - in real system, this would stop camera streams
    return Response({
        'success': True,
        'message': 'Face recognition stopped',
        'status': 'stopped'
    })


@api_view(['GET'])
def system_health(request):
    """Get system health status"""
    # Mock system health check
    health_data = {
        'status': 'healthy',
        'database': 'connected',
        'face_recognition': 'active',
        'cameras': 'online',
        'last_check': timezone.now().isoformat(),
        'uptime': '7 days, 14 hours',
        'cpu_usage': '45%',
        'memory_usage': '62%',
        'active_connections': 23
    }
    return Response(health_data)


@api_view(['GET'])
def analytics(request):
    """Get advanced analytics data"""
    today = timezone.now().date()

    # Weekly attendance trend (mock data)
    weekly_data = []
    for i in range(7):
        date = today - timedelta(days=6-i)
        attendance_count = random.randint(8, 10)
        weekly_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'attendance': attendance_count,
            'present': attendance_count,
            'absent': 10 - attendance_count
        })

    # Department statistics
    departments = ['Engineering', 'Marketing', 'Sales', 'HR', 'Finance', 'Operations', 'IT']
    department_stats = {}
    for dept in departments:
        total = random.randint(8, 12)
        present = random.randint(total-2, total)
        department_stats[dept] = {
            'total': total,
            'present': present,
            'absent': total - present,
            'rate': round((present/total)*100, 1)
        }

    # Productivity metrics
    productivity_data = {
        'overall_score': random.randint(85, 95),
        'efficiency_rate': random.randint(88, 96),
        'work_hours_avg': round(random.uniform(7.5, 9.0), 1),
        'break_time_avg': round(random.uniform(0.5, 1.5), 1),
        'overtime_hours': random.randint(5, 15)
    }

    analytics_data = {
        'weekly_trend': weekly_data,
        'department_stats': department_stats,
        'productivity': productivity_data,
        'generated_at': timezone.now().isoformat()
    }

    return Response(analytics_data)


@api_view(['POST'])
def ai_scan(request):
    """Perform AI-powered face recognition scan"""
    try:
        # Mock AI scan response
        scan_results = {
            'success': True,
            'scan_id': f"scan_{timezone.now().strftime('%Y%m%d_%H%M%S')}",
            'timestamp': timezone.now().isoformat(),
            'faces_detected': random.randint(0, 3),
            'recognized': random.randint(0, 3),
            'unknown': random.randint(0, 1),
            'processing_time': round(random.uniform(0.1, 0.5), 2),
            'confidence_avg': round(random.uniform(85, 98), 1),
            'screenshot_url': f"/media/screenshots/scan_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        }

        # Simulate attendance updates
        if scan_results['recognized'] > 0:
            employees = list(Employee.objects.filter(is_active=True))
            if employees:
                recognized_employee = random.choice(employees)
                scan_results['attendance_updates'] = [{
                    'employee_id': recognized_employee.employee_id,
                    'employee_name': recognized_employee.name,
                    'action': 'check_in' if random.random() > 0.5 else 'check_out',
                    'time': timezone.now().time().strftime('%H:%M:%S'),
                    'location': 'Main Entrance'
                }]

        # Generate daily log entry
        generate_daily_log_entry(scan_results)

        return Response(scan_results)

    except Exception as e:
        return Response(
            {'error': str(e), 'success': False},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def live_camera_feed(request, camera_id):
    """Get live camera feed for a specific camera"""
    try:
        # Mock camera feed data
        camera_feeds = {
            'main_entrance': {
                'id': 'main_entrance',
                'name': 'Main Entrance',
                'stream_url': 'rtsp://camera1.example.com/live',
                'status': 'online',
                'last_frame': f"/media/camera_frames/main_entrance_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                'resolution': '1920x1080',
                'fps': 30,
                'bitrate': '2048kbps'
            },
            'office_lobby': {
                'id': 'office_lobby',
                'name': 'Office Lobby',
                'stream_url': 'rtsp://camera2.example.com/live',
                'status': 'online',
                'last_frame': f"/media/camera_frames/office_lobby_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                'resolution': '1280x720',
                'fps': 25,
                'bitrate': '1536kbps'
            },
            'parking_area': {
                'id': 'parking_area',
                'name': 'Parking Area',
                'stream_url': 'rtsp://camera3.example.com/live',
                'status': 'online',
                'last_frame': f"/media/camera_frames/parking_area_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                'resolution': '1920x1080',
                'fps': 30,
                'bitrate': '2560kbps'
            },
            'warehouse': {
                'id': 'warehouse',
                'name': 'Warehouse',
                'stream_url': 'rtsp://camera4.example.com/live',
                'status': 'maintenance',
                'last_frame': None,
                'resolution': '1280x720',
                'fps': 0,
                'bitrate': '0kbps'
            }
        }

        if camera_id in camera_feeds:
            return Response(camera_feeds[camera_id])
        else:
            return Response(
                {'error': 'Camera not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def daily_logs(request):
    """Get daily AI-generated logs"""
    try:
        today = timezone.now().date()
        logs = []

        # Generate mock daily logs based on AI activity
        for hour in range(9, 18):  # 9 AM to 6 PM
            for minute in [0, 15, 30, 45]:
                timestamp = timezone.datetime.combine(
                    today,
                    dt_time(hour, minute)
                )

                # Simulate AI activities
                activities = [
                    'Face recognition scan completed',
                    'Employee check-in detected',
                    'Employee check-out detected',
                    'Unknown face detected',
                    'System health check passed',
                    'Camera feed analyzed',
                    'Attendance record updated',
                    'AI confidence score calculated'
                ]

                activity = random.choice(activities)
                log_type = 'info'

                if 'detected' in activity:
                    log_type = 'success' if 'check-in' in activity or 'check-out' in activity else 'warning'
                elif 'error' in activity or 'failed' in activity:
                    log_type = 'error'

                logs.append({
                    'id': f"log_{timestamp.strftime('%Y%m%d_%H%M%S')}",
                    'timestamp': timestamp.isoformat(),
                    'type': log_type,
                    'activity': activity,
                    'details': f"AI processed {random.randint(1, 5)} faces with {random.randint(85, 98)}% average confidence",
                    'location': random.choice(['Main Entrance', 'Office Lobby', 'Parking Area'])
                })

        # Sort logs by timestamp (most recent first)
        logs.sort(key=lambda x: x['timestamp'], reverse=True)

        return Response({
            'date': today.isoformat(),
            'total_logs': len(logs),
            'logs': logs[:50]  # Return last 50 logs
        })

    except Exception as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def capture_screenshot(request):
    """Capture screenshot from camera feed"""
    try:
        data = request.data
        camera_id = data.get('camera_id')
        location = data.get('location', 'unknown')

        if not camera_id:
            return Response(
                {'error': 'Camera ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mock screenshot capture
        screenshot_data = {
            'success': True,
            'screenshot_id': f"screenshot_{timezone.now().strftime('%Y%m%d_%H%M%S')}",
            'camera_id': camera_id,
            'location': location,
            'timestamp': timezone.now().isoformat(),
            'image_url': f"/media/screenshots/{camera_id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg",
            'resolution': '1920x1080',
            'file_size': f"{random.randint(500, 2000)}KB",
            'faces_detected': random.randint(0, 4),
            'ai_analysis': {
                'processing_time': round(random.uniform(0.2, 0.8), 2),
                'confidence_score': round(random.uniform(85, 98), 1),
                'recognized_employees': random.randint(0, 3)
            }
        }

        # Log the screenshot capture
        SystemLog.objects.create(
            level='info',
            message=f'Screenshot captured from {camera_id} at {location}',
            source='screenshot_capture',
            user=request.user if request.user.is_authenticated else None
        )

        return Response(screenshot_data)

    except Exception as e:
        return Response(
            {'error': str(e), 'success': False},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def generate_daily_log_entry(scan_results):
    """Generate daily log entry based on AI scan results"""
    try:
        log_message = f"AI Scan completed: {scan_results['faces_detected']} faces detected, {scan_results['recognized']} recognized"

        if scan_results.get('attendance_updates'):
            for update in scan_results['attendance_updates']:
                log_message += f" | {update['employee_name']} - {update['action']}"

        SystemLog.objects.create(
            level='info',
            message=log_message,
            source='ai_scan',
            user=None  # System-generated
        )

    except Exception as e:
        print(f"Error generating daily log: {e}")
