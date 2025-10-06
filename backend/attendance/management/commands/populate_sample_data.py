from django.core.management.base import BaseCommand
from django.utils import timezone
from attendance.models import Employee, AttendanceRecord, Camera
import random
from datetime import timedelta


class Command(BaseCommand):
    help = 'Populate database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample employees...')

        # Sample employee data for various industries
        employees_data = [
            {'name': 'John Doe', 'department': 'Engineering', 'position': 'Software Developer', 'email': 'john.doe@techcorp.com', 'work_location': 'Head Office'},
            {'name': 'Jane Smith', 'department': 'Marketing', 'position': 'Marketing Manager', 'email': 'jane.smith@techcorp.com', 'work_location': 'Head Office'},
            {'name': 'Bob Johnson', 'department': 'Sales', 'position': 'Sales Representative', 'email': 'bob.johnson@techcorp.com', 'work_location': 'Branch A'},
            {'name': 'Alice Brown', 'department': 'HR', 'position': 'HR Specialist', 'email': 'alice.brown@techcorp.com', 'work_location': 'Head Office'},
            {'name': 'Charlie Wilson', 'department': 'Finance', 'position': 'Accountant', 'email': 'charlie.wilson@techcorp.com', 'work_location': 'Head Office'},
            {'name': 'Diana Davis', 'department': 'Operations', 'position': 'Operations Manager', 'email': 'diana.davis@techcorp.com', 'work_location': 'Warehouse'},
            {'name': 'Edward Miller', 'department': 'IT', 'position': 'System Administrator', 'email': 'edward.miller@techcorp.com', 'work_location': 'Data Center'},
            {'name': 'Fiona Garcia', 'department': 'Customer Service', 'position': 'Support Specialist', 'email': 'fiona.garcia@techcorp.com', 'work_location': 'Call Center'},
            {'name': 'George Lee', 'department': 'Research', 'position': 'Research Analyst', 'email': 'george.lee@techcorp.com', 'work_location': 'R&D Lab'},
            {'name': 'Helen Taylor', 'department': 'Legal', 'position': 'Legal Counsel', 'email': 'helen.taylor@techcorp.com', 'work_location': 'Head Office'},
        ]

        employees = []
        for i, employee_data in enumerate(employees_data):
            employee, created = Employee.objects.get_or_create(
                name=employee_data['name'],
                defaults={
                    'employee_id': f'EMP{i+1:03d}',
                    'department': employee_data['department'],
                    'position': employee_data['position'],
                    'email': employee_data['email'],
                    'work_location': employee_data['work_location'],
                    'face_id': i + 1,
                    'phone': f'+1-555-{1000+i:04d}',
                    'shift': 'Regular' if i % 2 == 0 else 'Night',
                    'hire_date': timezone.now().date() - timedelta(days=random.randint(30, 1000))
                }
            )
            employees.append(employee)
            if created:
                self.stdout.write(f'  Created employee: {employee.name} - {employee.position}')

        # Create sample attendance records for the last 7 days
        self.stdout.write('Creating sample attendance records...')

        today = timezone.now().date()
        for days_ago in range(7):
            date = today - timedelta(days=days_ago)

            for employee in employees:
                # 80% chance of being present
                if random.random() < 0.8:
                    # Random check-in time between 8:00 and 10:00
                    check_in_hour = random.randint(8, 10)
                    check_in_minute = random.randint(0, 59)
                    check_in_time = f'{check_in_hour:02d}:{check_in_minute:02d}'

                    # Check-out time 7-9 hours later
                    work_hours = random.randint(7, 9)
                    check_out_hour = check_in_hour + work_hours
                    check_out_minute = random.randint(0, 59)
                    check_out_time = f'{check_out_hour:02d}:{check_out_minute:02d}'

                    attendance, created = AttendanceRecord.objects.get_or_create(
                        employee=employee,
                        date=date,
                        defaults={
                            'check_in_time': check_in_time,
                            'check_out_time': check_out_time,
                            'status': 'present',
                            'work_hours': work_hours + (check_out_minute - check_in_minute) / 60,
                            'confidence_score': random.uniform(85, 98),
                            'location': employee.work_location or 'Main Entrance'
                        }
                    )
                    if created:
                        self.stdout.write(f'  Created attendance: {employee.name} on {date}')

        # Create sample cameras
        self.stdout.write('Creating sample cameras...')

        cameras_data = [
            {'name': 'Main Entrance Camera', 'location': 'Main Entrance', 'ip_address': '192.168.1.100'},
            {'name': 'Office Lobby Camera', 'location': 'Office Lobby', 'ip_address': '192.168.1.101'},
            {'name': 'Parking Area Camera', 'location': 'Parking Area', 'ip_address': '192.168.1.102'},
            {'name': 'Warehouse Camera', 'location': 'Warehouse', 'ip_address': '192.168.1.103'},
        ]

        for camera_data in cameras_data:
            camera, created = Camera.objects.get_or_create(
                name=camera_data['name'],
                defaults={
                    'location': camera_data['location'],
                    'ip_address': camera_data['ip_address'],
                    'port': 554,
                    'stream_url': f'rtsp://{camera_data["ip_address"]}:554/stream',
                    'status': 'active' if random.random() < 0.8 else 'inactive'
                }
            )
            if created:
                self.stdout.write(f'  Created camera: {camera.name}')

        self.stdout.write(self.style.SUCCESS('Sample data populated successfully!'))