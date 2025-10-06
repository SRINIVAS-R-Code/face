import psutil
import time
from django.utils import timezone
from .models import PerformanceMetrics
import logging

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Utility class for monitoring system performance"""

    @staticmethod
    def record_system_metrics():
        """Record current system performance metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            PerformanceMetrics.objects.create(
                metric_type='cpu_usage',
                value=cpu_percent,
                unit='percent',
                component='system'
            )

            # Memory usage
            memory = psutil.virtual_memory()
            PerformanceMetrics.objects.create(
                metric_type='memory_usage',
                value=memory.percent,
                unit='percent',
                component='system'
            )

            # Disk usage
            disk = psutil.disk_usage('/')
            PerformanceMetrics.objects.create(
                metric_type='disk_usage',
                value=disk.percent,
                unit='percent',
                component='system'
            )

            # Active connections (simplified)
            active_connections = len(psutil.net_connections())
            PerformanceMetrics.objects.create(
                metric_type='active_connections',
                value=active_connections,
                unit='count',
                component='network'
            )

        except Exception as e:
            logger.error(f"Error recording system metrics: {e}")

    @staticmethod
    def record_api_response_time(endpoint, response_time, method='GET'):
        """Record API response time"""
        try:
            PerformanceMetrics.objects.create(
                metric_type='api_response_time',
                value=response_time,
                unit='seconds',
                component=f'api_{method.lower()}',
                metadata={'endpoint': endpoint, 'method': method}
            )
        except Exception as e:
            logger.error(f"Error recording API response time: {e}")

    @staticmethod
    def record_face_processing_time(processing_type, processing_time, confidence=None):
        """Record face processing time"""
        try:
            metric_type = 'face_detection_time' if processing_type == 'detection' else 'face_recognition_time'

            metadata = {'processing_type': processing_type}
            if confidence is not None:
                metadata['confidence'] = confidence

            PerformanceMetrics.objects.create(
                metric_type=metric_type,
                value=processing_time,
                unit='seconds',
                component='ai_processing',
                metadata=metadata
            )
        except Exception as e:
            logger.error(f"Error recording face processing time: {e}")

    @staticmethod
    def record_database_query_time(query_type, execution_time, table=None):
        """Record database query execution time"""
        try:
            metadata = {'query_type': query_type}
            if table:
                metadata['table'] = table

            PerformanceMetrics.objects.create(
                metric_type='database_query_time',
                value=execution_time,
                unit='seconds',
                component='database',
                metadata=metadata
            )
        except Exception as e:
            logger.error(f"Error recording database query time: {e}")

    @staticmethod
    def get_performance_summary(hours=24):
        """Get performance summary for the specified time period"""
        try:
            from django.utils import timezone
            from django.db.models import Avg, Max, Min, Count

            start_time = timezone.now() - timezone.timedelta(hours=hours)

            # Get metrics summary
            metrics_summary = PerformanceMetrics.objects.filter(
                timestamp__gte=start_time
            ).values('metric_type').annotate(
                avg_value=Avg('value'),
                max_value=Max('value'),
                min_value=Min('value'),
                count=Count('id')
            ).order_by('metric_type')

            summary = {
                'time_period_hours': hours,
                'metrics': list(metrics_summary),
                'generated_at': timezone.now().isoformat()
            }

            return summary

        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {'error': str(e)}

    @staticmethod
    def check_system_health():
        """Check overall system health based on performance metrics"""
        try:
            from django.utils import timezone

            # Check last hour metrics
            one_hour_ago = timezone.now() - timezone.timedelta(hours=1)

            recent_metrics = PerformanceMetrics.objects.filter(
                timestamp__gte=one_hour_ago
            )

            health_status = {
                'status': 'healthy',
                'issues': [],
                'last_check': timezone.now().isoformat()
            }

            # Check CPU usage
            from django.db.models import Avg

            cpu_metrics = recent_metrics.filter(metric_type='cpu_usage')
            if cpu_metrics.exists():
                avg_cpu = cpu_metrics.aggregate(avg=Avg('value'))['avg']
                if avg_cpu and avg_cpu > 90:
                    health_status['status'] = 'critical'
                    health_status['issues'].append(f'High CPU usage: {avg_cpu:.1f}%')

            # Check memory usage
            memory_metrics = recent_metrics.filter(metric_type='memory_usage')
            if memory_metrics.exists():
                avg_memory = memory_metrics.aggregate(avg=Avg('value'))['avg']
                if avg_memory and avg_memory > 95:
                    health_status['status'] = 'critical'
                    health_status['issues'].append(f'High memory usage: {avg_memory:.1f}%')

            # Check API response times
            api_metrics = recent_metrics.filter(metric_type='api_response_time')
            if api_metrics.exists():
                avg_response = api_metrics.aggregate(avg=Avg('value'))['avg']
                if avg_response and avg_response > 2.0:  # More than 2 seconds
                    health_status['status'] = 'warning'
                    health_status['issues'].append(f'Slow API responses: {avg_response:.2f}s')

            # Check error rate (if we had error metrics)
            error_metrics = recent_metrics.filter(metric_type='error_rate')
            if error_metrics.exists():
                avg_errors = error_metrics.aggregate(avg=Avg('value'))['avg']
                if avg_errors and avg_errors > 5:  # More than 5% error rate
                    health_status['status'] = 'warning'
                    health_status['issues'].append(f'High error rate: {avg_errors:.1f}%')

            return health_status

        except Exception as e:
            logger.error(f"Error checking system health: {e}")
            return {
                'status': 'error',
                'issues': [f'Health check failed: {str(e)}'],
                'last_check': timezone.now().isoformat()
            }


class Timer:
    """Context manager for timing operations"""

    def __init__(self, operation_name, category='general'):
        self.operation_name = operation_name
        self.category = category
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time

            # Record the timing based on category
            if self.category == 'api':
                PerformanceMonitor.record_api_response_time(self.operation_name, duration)
            elif self.category == 'face_processing':
                PerformanceMonitor.record_face_processing_time(self.operation_name, duration)
            elif self.category == 'database':
                PerformanceMonitor.record_database_query_time(self.operation_name, duration)
            else:
                # Generic timing metric
                try:
                    PerformanceMetrics.objects.create(
                        metric_type='operation_time',
                        value=duration,
                        unit='seconds',
                        component=self.category,
                        metadata={'operation': self.operation_name}
                    )
                except Exception as e:
                    logger.error(f"Error recording operation time: {e}")


# Utility functions for easy access
def record_system_metrics():
    """Convenience function to record system metrics"""
    PerformanceMonitor.record_system_metrics()


def get_performance_summary(hours=24):
    """Convenience function to get performance summary"""
    return PerformanceMonitor.get_performance_summary(hours)


def check_system_health():
    """Convenience function to check system health"""
    return PerformanceMonitor.check_system_health()