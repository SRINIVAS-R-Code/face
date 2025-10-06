from rest_framework import serializers
from .models import Employee, AttendanceRecord, FaceDetection, SystemLog, Camera, Notification, SystemConfiguration, AIModelSettings, PerformanceMetrics


class EmployeeSerializer(serializers.ModelSerializer):
    """Serializer for Employee model - Generic for all industries"""
    attendance_count = serializers.SerializerMethodField()
    last_attendance = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            'id', 'employee_id', 'name', 'email', 'department', 'position',
            'employee_type', 'phone', 'work_location', 'shift', 'face_id',
            'profile_image', 'is_active', 'hire_date', 'created_at',
            'updated_at', 'attendance_count', 'last_attendance'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_attendance_count(self, obj):
        return obj.attendance_records.filter(status='present').count()

    def get_last_attendance(self, obj):
        last_record = obj.attendance_records.filter(status='present').first()
        return last_record.date if last_record else None


class AttendanceRecordSerializer(serializers.ModelSerializer):
    """Serializer for AttendanceRecord model"""
    employee_name = serializers.CharField(source='employee.name', read_only=True)
    employee_department = serializers.CharField(source='employee.department', read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            'id', 'employee', 'employee_name', 'employee_department', 'date',
            'check_in_time', 'check_out_time', 'status', 'work_hours',
            'confidence_score', 'location', 'notes', 'created_by',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AttendanceSummarySerializer(serializers.Serializer):
    """Serializer for attendance summary data"""
    total_employees = serializers.IntegerField()
    present_today = serializers.IntegerField()
    absent_today = serializers.IntegerField()
    late_today = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=2)


class FaceDetectionSerializer(serializers.ModelSerializer):
    """Serializer for FaceDetection model"""
    employee_name = serializers.CharField(source='employee.name', read_only=True)

    class Meta:
        model = FaceDetection
        fields = [
            'id', 'employee', 'employee_name', 'timestamp', 'confidence',
            'status', 'image_path', 'location', 'bounding_box',
            'processing_time', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class SystemLogSerializer(serializers.ModelSerializer):
    """Serializer for SystemLog model"""
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = SystemLog
        fields = [
            'id', 'level', 'message', 'source', 'user', 'user_name',
            'ip_address', 'user_agent', 'timestamp', 'resolved'
        ]
        read_only_fields = ['id', 'timestamp']


class CameraSerializer(serializers.ModelSerializer):
    """Serializer for Camera model"""
    class Meta:
        model = Camera
        fields = [
            'id', 'name', 'location', 'ip_address', 'port', 'stream_url',
            'status', 'last_seen', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        extra_kwargs = {
            'username': {'write_only': True},
            'password': {'write_only': True}
        }


class DashboardStatsSerializer(serializers.Serializer):
    """Serializer for dashboard statistics"""
    total_employees = serializers.IntegerField()
    active_employees = serializers.IntegerField()
    today_attendance = serializers.IntegerField()
    present_today = serializers.IntegerField()
    absent_today = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    total_detections = serializers.IntegerField()
    recognized_faces = serializers.IntegerField()
    unknown_faces = serializers.IntegerField()
    active_cameras = serializers.IntegerField()
    system_health = serializers.CharField()


class FaceRecognitionRequestSerializer(serializers.Serializer):
    """Serializer for face recognition requests"""
    image = serializers.CharField(required=True, help_text="Base64 encoded image")
    location = serializers.CharField(required=False, help_text="Camera location")


class FaceRecognitionResponseSerializer(serializers.Serializer):
    """Serializer for face recognition responses"""
    success = serializers.BooleanField()
    results = serializers.ListField()
    attendance_updates = serializers.ListField()
    processed_image = serializers.CharField()
    processing_time = serializers.DecimalField(max_digits=6, decimal_places=3)


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model"""
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'type', 'title', 'message', 'priority', 'user', 'user_name',
            'is_read', 'data', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class SystemConfigurationSerializer(serializers.ModelSerializer):
    """Serializer for SystemConfiguration model"""
    updated_by_name = serializers.CharField(source='updated_by.username', read_only=True)

    class Meta:
        model = SystemConfiguration
        fields = [
            'id', 'key', 'value', 'config_type', 'description', 'is_active',
            'created_at', 'updated_at', 'updated_by', 'updated_by_name'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AIModelSettingsSerializer(serializers.ModelSerializer):
    """Serializer for AIModelSettings model"""
    class Meta:
        model = AIModelSettings
        fields = [
            'id', 'name', 'model_type', 'model_path', 'version', 'is_active',
            'confidence_threshold', 'processing_threads', 'max_batch_size',
            'memory_limit_mb', 'parameters', 'avg_processing_time',
            'accuracy_score', 'last_updated', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'last_updated']


class PerformanceMetricsSerializer(serializers.ModelSerializer):
    """Serializer for PerformanceMetrics model"""
    class Meta:
        model = PerformanceMetrics
        fields = [
            'id', 'timestamp', 'metric_type', 'value', 'unit', 'component',
            'metadata'
        ]
        read_only_fields = ['id', 'timestamp']


class SystemConfigUpdateSerializer(serializers.Serializer):
    """Serializer for bulk system configuration updates"""
    configurations = serializers.ListField(
        child=serializers.DictField(),
        help_text="List of configuration updates with key, value, and config_type"
    )


class PerformanceDashboardSerializer(serializers.Serializer):
    """Serializer for performance dashboard data"""
    cpu_usage = serializers.DecimalField(max_digits=5, decimal_places=2)
    memory_usage = serializers.DecimalField(max_digits=5, decimal_places=2)
    disk_usage = serializers.DecimalField(max_digits=5, decimal_places=2)
    active_connections = serializers.IntegerField()
    avg_response_time = serializers.DecimalField(max_digits=6, decimal_places=3)
    error_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    uptime_hours = serializers.IntegerField()
    last_updated = serializers.DateTimeField()