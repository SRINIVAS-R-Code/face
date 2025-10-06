from django.core.management.base import BaseCommand
from attendance.models import SystemConfiguration, AIModelSettings, PerformanceMetrics
from django.utils import timezone
import json


class Command(BaseCommand):
    help = 'Populate system with default configuration data'

    def handle(self, *args, **options):
        self.stdout.write('Populating system configuration...')

        # System Configuration Defaults
        system_configs = [
            {
                'key': 'face_recognition_confidence_threshold',
                'value': '70',
                'config_type': 'ai_model',
                'description': 'Minimum confidence score for face recognition (0-100)',
            },
            {
                'key': 'max_concurrent_users',
                'value': '50',
                'config_type': 'performance',
                'description': 'Maximum number of concurrent users allowed',
            },
            {
                'key': 'session_timeout_minutes',
                'value': '60',
                'config_type': 'security',
                'description': 'User session timeout in minutes',
            },
            {
                'key': 'auto_backup_enabled',
                'value': 'true',
                'config_type': 'general',
                'description': 'Enable automatic daily backups',
            },
            {
                'key': 'notification_email_enabled',
                'value': 'true',
                'config_type': 'notifications',
                'description': 'Send email notifications for alerts',
            },
            {
                'key': 'camera_resolution_default',
                'value': '1080p',
                'config_type': 'camera',
                'description': 'Default camera resolution setting',
            },
            {
                'key': 'log_retention_days',
                'value': '90',
                'config_type': 'general',
                'description': 'Number of days to retain system logs',
            },
            {
                'key': 'ai_scanning_interval_seconds',
                'value': '30',
                'config_type': 'ai_model',
                'description': 'Interval between AI scanning cycles',
            },
        ]

        for config_data in system_configs:
            config, created = SystemConfiguration.objects.get_or_create(
                key=config_data['key'],
                defaults={
                    'value': config_data['value'],
                    'config_type': config_data['config_type'],
                    'description': config_data['description'],
                    'is_active': True,
                }
            )
            if created:
                self.stdout.write(f'Created config: {config.key}')
            else:
                self.stdout.write(f'Config already exists: {config.key}')

        # AI Model Settings Defaults
        ai_models = [
            {
                'name': 'LBPH Face Recognizer',
                'model_type': 'face_recognition',
                'version': '1.0.0',
                'confidence_threshold': 0.70,
                'processing_threads': 1,
                'max_batch_size': 1,
                'memory_limit_mb': 256,
                'parameters': json.dumps({
                    'radius': 1,
                    'neighbors': 8,
                    'grid_x': 8,
                    'grid_y': 8,
                }),
                'is_active': True,
            },
            {
                'name': 'FaceAPI.js Detector',
                'model_type': 'face_detection',
                'version': '1.0.0',
                'confidence_threshold': 0.70,
                'processing_threads': 2,
                'max_batch_size': 4,
                'memory_limit_mb': 512,
                'parameters': json.dumps({
                    'inputSize': 512,
                    'scoreThreshold': 0.7,
                }),
                'is_active': True,
            },
            {
                'name': 'Emotion Recognition Model',
                'model_type': 'emotion_analysis',
                'version': '1.0.0',
                'confidence_threshold': 0.60,
                'processing_threads': 1,
                'max_batch_size': 1,
                'memory_limit_mb': 128,
                'parameters': json.dumps({
                    'emotions': ['happy', 'sad', 'angry', 'surprised', 'neutral'],
                }),
                'is_active': True,
            },
        ]

        for model_data in ai_models:
            model, created = AIModelSettings.objects.get_or_create(
                name=model_data['name'],
                defaults=model_data
            )
            if created:
                self.stdout.write(f'Created AI model: {model.name}')
            else:
                self.stdout.write(f'AI model already exists: {model.name}')

        # Create some sample performance metrics
        performance_data = [
            ('cpu_usage', 45.5, 'percent'),
            ('memory_usage', 62.3, 'percent'),
            ('disk_usage', 35.8, 'percent'),
            ('active_connections', 23, 'count'),
            ('api_response_time', 0.245, 'seconds'),
            ('face_detection_time', 0.089, 'seconds'),
            ('face_recognition_time', 0.156, 'seconds'),
            ('database_query_time', 0.034, 'seconds'),
        ]

        for metric_type, value, unit in performance_data:
            # Create metrics for the last 24 hours
            for hours_ago in range(24):
                timestamp = timezone.now() - timezone.timedelta(hours=hours_ago)
                # Add some random variation
                variation = (value * 0.1) * (0.5 - (hours_ago % 2) * 0.1)
                metric_value = max(0, value + variation)

                PerformanceMetrics.objects.get_or_create(
                    timestamp=timestamp,
                    metric_type=metric_type,
                    defaults={
                        'value': metric_value,
                        'unit': unit,
                        'component': 'system' if metric_type in ['cpu_usage', 'memory_usage', 'disk_usage'] else 'api',
                    }
                )

        self.stdout.write(self.style.SUCCESS('System configuration populated successfully!'))