#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'face_recognition_system.settings')
django.setup()

from django.contrib.auth.models import User
from attendance.models import Employee

def create_users():
    print("Creating default users...")

    # Create admin user
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        admin.first_name = 'Admin'
        admin.last_name = 'User'
        admin.save()
        print('[SUCCESS] Admin user created: admin / admin123')
    else:
        print('[INFO] Admin user already exists')

    # Create regular user
    if not User.objects.filter(username='user').exists():
        user = User.objects.create_user('user', 'user@example.com', 'user123')
        user.first_name = 'Regular'
        user.last_name = 'User'
        user.save()
        print('[SUCCESS] Regular user created: user / user123')
    else:
        print('[INFO] Regular user already exists')

    # Create sample employees (not linked to users)
    if not Employee.objects.filter(employee_id='ADM001').exists():
        Employee.objects.create(
            name='Admin User',
            email='admin@example.com',
            employee_id='ADM001',
            department='IT',
            position='System Administrator',
            is_active=True
        )
        print('[SUCCESS] Admin employee record created')

    if not Employee.objects.filter(employee_id='USR001').exists():
        Employee.objects.create(
            name='Regular User',
            email='user@example.com',
            employee_id='USR001',
            department='Operations',
            position='Staff Member',
            is_active=True
        )
        print('[SUCCESS] Regular employee record created')

    print('[COMPLETE] Users and employees setup complete!')

if __name__ == '__main__':
    create_users()