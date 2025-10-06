from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class Employee(models.Model):
    """Employee model for face recognition system - Generic for all industries"""
    employee_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True, blank=True, null=True)

    # Industry-specific fields
    department = models.CharField(max_length=100, blank=True, null=True, help_text="Department/Team")
    position = models.CharField(max_length=100, blank=True, null=True, help_text="Job Title/Position")
    employee_type = models.CharField(max_length=50, blank=True, null=True, help_text="Employee Type (Full-time, Part-time, Contractor, etc.)")

    # Contact information
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    # Work-related information
    shift = models.CharField(max_length=50, blank=True, null=True, help_text="Work Shift (Morning, Evening, Night, etc.)")
    work_location = models.CharField(max_length=100, blank=True, null=True, help_text="Office Location/Branch")

    # Face recognition
    face_id = models.IntegerField(unique=True, blank=True, null=True)
    face_encoding = models.JSONField(blank=True, null=True)  # Store face encoding data
    profile_image = models.ImageField(upload_to='employee_profiles/', blank=True, null=True)

    # Status
    is_active = models.BooleanField(default=True)
    hire_date = models.DateField(blank=True, null=True)
    termination_date = models.DateField(blank=True, null=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'

    def __str__(self):
        return f"{self.name} ({self.employee_id or self.id}) - {self.position or 'Employee'}"


class AttendanceRecord(models.Model):
    """Attendance record model - Generic for all industries"""
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
        ('half_day', 'Half Day'),
        ('overtime', 'Overtime'),
        ('remote', 'Remote Work'),
        ('business_trip', 'Business Trip'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=timezone.now)
    check_in_time = models.TimeField(blank=True, null=True)
    check_out_time = models.TimeField(blank=True, null=True)
    break_start = models.TimeField(blank=True, null=True)
    break_end = models.TimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    work_hours = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    overtime_hours = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)  # Camera location
    ip_address = models.GenericIPAddressField(blank=True, null=True)  # For remote work tracking
    device_info = models.CharField(max_length=200, blank=True, null=True)  # Device used for check-in
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-check_in_time']
        unique_together = ['employee', 'date']
        verbose_name = 'Attendance Record'
        verbose_name_plural = 'Attendance Records'

    def __str__(self):
        return f"{self.employee.name} - {self.date} ({self.status})"

    def calculate_work_hours(self):
        """Calculate work hours based on check-in and check-out times"""
        if self.check_in_time and self.check_out_time:
            check_in = timezone.datetime.combine(self.date, self.check_in_time)
            check_out = timezone.datetime.combine(self.date, self.check_out_time)

            # Subtract break time if both break times are recorded
            if self.break_start and self.break_end:
                break_duration = (timezone.datetime.combine(self.date, self.break_end) -
                                timezone.datetime.combine(self.date, self.break_start))
                total_duration = check_out - check_in - break_duration
            else:
                total_duration = check_out - check_in

            self.work_hours = round(total_duration.total_seconds() / 3600, 2)
            self.save(update_fields=['work_hours'])
        return self.work_hours


class FaceDetection(models.Model):
    """Face detection log model - Generic for all industries"""
    STATUS_CHOICES = [
        ('recognized', 'Recognized'),
        ('unknown', 'Unknown'),
        ('error', 'Error'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    confidence = models.DecimalField(max_digits=5, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unknown')
    image_path = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    bounding_box = models.JSONField(blank=True, null=True)  # Store face coordinates
    processing_time = models.DecimalField(max_digits=6, decimal_places=3, blank=True, null=True)  # in seconds
    device_type = models.CharField(max_length=50, blank=True, null=True)  # Camera, Mobile, Desktop, etc.
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Face Detection'
        verbose_name_plural = 'Face Detections'

    def __str__(self):
        employee_name = self.employee.name if self.employee else "Unknown"
        return f"Face Detection - {employee_name} - {self.timestamp} ({self.status})"


class SystemLog(models.Model):
    """System activity log model"""
    LEVEL_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('critical', 'Critical'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='info')
    message = models.TextField()
    source = models.CharField(max_length=100, blank=True, null=True)  # API endpoint, function name, etc.
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'System Log'
        verbose_name_plural = 'System Logs'

    def __str__(self):
        return f"{self.level.upper()} - {self.message[:50]}"


class Notification(models.Model):
    """Real-time notification model"""
    NOTIFICATION_TYPES = [
        ('camera_access', 'Camera Access'),
        ('face_detected', 'Face Detected'),
        ('system_alert', 'System Alert'),
        ('user_activity', 'User Activity'),
        ('security_event', 'Security Event'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='system_alert')
    title = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    data = models.JSONField(blank=True, null=True)  # Additional notification data
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f"{self.type.upper()} - {self.title}"


class Camera(models.Model):
    """Camera configuration model"""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance'),
        ('error', 'Error'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    ip_address = models.GenericIPAddressField()
    port = models.IntegerField(default=554)
    username = models.CharField(max_length=50, blank=True, null=True)
    password = models.CharField(max_length=100, blank=True, null=True)
    stream_url = models.URLField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive')
    last_seen = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Camera'
        verbose_name_plural = 'Cameras'

    def __str__(self):
        return f"{self.name} ({self.location})"


class SystemConfiguration(models.Model):
    """System-wide configuration settings"""
    CONFIG_TYPES = [
        ('general', 'General Settings'),
        ('security', 'Security Settings'),
        ('performance', 'Performance Settings'),
        ('ai_model', 'AI Model Settings'),
        ('notifications', 'Notification Settings'),
        ('camera', 'Camera Settings'),
    ]

    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()  # JSON string for complex values
    config_type = models.CharField(max_length=20, choices=CONFIG_TYPES, default='general')
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        ordering = ['config_type', 'key']
        verbose_name = 'System Configuration'
        verbose_name_plural = 'System Configurations'

    def __str__(self):
        return f"{self.config_type}: {self.key}"


class AIModelSettings(models.Model):
    """AI Model configuration and performance settings"""
    MODEL_TYPES = [
        ('face_detection', 'Face Detection'),
        ('face_recognition', 'Face Recognition'),
        ('emotion_analysis', 'Emotion Analysis'),
        ('pose_estimation', 'Pose Estimation'),
    ]

    name = models.CharField(max_length=100, unique=True)
    model_type = models.CharField(max_length=20, choices=MODEL_TYPES, default='face_detection')
    model_path = models.CharField(max_length=255, blank=True, null=True)
    version = models.CharField(max_length=50, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    # Performance settings
    confidence_threshold = models.DecimalField(max_digits=3, decimal_places=2, default=0.7)
    processing_threads = models.IntegerField(default=1)
    max_batch_size = models.IntegerField(default=1)
    memory_limit_mb = models.IntegerField(default=1024)

    # Model parameters
    parameters = models.JSONField(blank=True, null=True)  # Store model-specific parameters

    # Performance metrics
    avg_processing_time = models.DecimalField(max_digits=6, decimal_places=3, blank=True, null=True)
    accuracy_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['model_type', 'name']
        verbose_name = 'AI Model Setting'
        verbose_name_plural = 'AI Model Settings'

    def __str__(self):
        return f"{self.model_type}: {self.name} (v{self.version or 'N/A'})"


class PerformanceMetrics(models.Model):
    """System performance monitoring and metrics"""
    METRIC_TYPES = [
        ('cpu_usage', 'CPU Usage'),
        ('memory_usage', 'Memory Usage'),
        ('disk_usage', 'Disk Usage'),
        ('network_io', 'Network I/O'),
        ('api_response_time', 'API Response Time'),
        ('face_detection_time', 'Face Detection Time'),
        ('face_recognition_time', 'Face Recognition Time'),
        ('database_query_time', 'Database Query Time'),
        ('active_connections', 'Active Connections'),
        ('error_rate', 'Error Rate'),
    ]

    timestamp = models.DateTimeField(auto_now_add=True)
    metric_type = models.CharField(max_length=30, choices=METRIC_TYPES)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, default='percent')  # percent, seconds, mb, etc.
    component = models.CharField(max_length=100, blank=True, null=True)  # Which system component
    metadata = models.JSONField(blank=True, null=True)  # Additional context

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp', 'metric_type']),
            models.Index(fields=['metric_type', 'component']),
        ]
        verbose_name = 'Performance Metric'
        verbose_name_plural = 'Performance Metrics'

    def __str__(self):
        return f"{self.metric_type}: {self.value} {self.unit} at {self.timestamp}"
