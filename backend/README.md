# Face Recognition System Backend

A production-ready Django REST API backend for the unified face recognition system, serving both admin and user dashboards.

## 🚀 Features

### Core Functionality
- **RESTful API** - Complete REST API with Django REST Framework
- **Face Recognition** - Mock face detection and recognition endpoints
- **Employee Management** - CRUD operations for employee data
- **Attendance Tracking** - Automated attendance recording
- **Analytics Engine** - Performance metrics and reporting
- **System Health** - Real-time monitoring and diagnostics
- **Camera Management** - Multi-camera feed handling

### Security & Performance
- **CORS Enabled** - Cross-origin resource sharing configured
- **Rate Limiting** - API throttling for security
- **Logging** - Comprehensive logging system
- **Error Handling** - Robust exception handling
- **Authentication** - Token-based auth ready

## 🛠️ Technology Stack

- **Framework**: Django 4.2.7
- **API**: Django REST Framework 3.14.0
- **Database**: SQLite (production-ready)
- **CORS**: django-cors-headers
- **Image Processing**: OpenCV + Pillow
- **AI Integration**: OpenAI API ready
- **WebSockets**: Django Channels (optional)

## 📦 Installation

### Prerequisites
- Python 3.9+
- pip package manager

### Setup
```bash
# Clone the repository
cd face-recognition-dashboard/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Start development server
python manage.py runserver 127.0.0.1:8000
```

## ⚙️ Configuration

### Environment Variables
Create a `.env` file in the backend directory:

```env
DEBUG=True
SECRET_KEY=your-secure-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com
DATABASE_URL=sqlite:///db.sqlite3
OPENAI_API_KEY=your-openai-api-key
```

### Settings Configuration

**Security Settings:**
- `SECRET_KEY`: Changed to production-ready key
- `DEBUG`: Set to False in production
- `ALLOWED_HOSTS`: Configured for multiple environments

**API Settings:**
- Rate limiting: 100 requests/hour for anonymous, 1000 for authenticated users
- CORS: Enabled for frontend domains
- Pagination: 20 items per page
- Authentication: Session and basic auth enabled

**Logging:**
- Console logging for development
- Structured logging format
- Custom logger for face recognition operations

## 🌐 API Endpoints

### Authentication
```
POST /api/auth/login/          # User login
POST /api/auth/logout/         # User logout
GET  /api/auth/user/           # Current user info
```

### Employee Management
```
GET    /api/employees/          # List employees
POST   /api/employees/          # Create employee
GET    /api/employees/{id}/     # Get employee details
PUT    /api/employees/{id}/     # Update employee
DELETE /api/employees/{id}/     # Delete employee
GET    /api/employees/active/   # Active employees only
```

### Attendance Tracking
```
GET    /api/attendance/          # List attendance records
POST   /api/attendance/          # Create attendance record
GET    /api/attendance/{id}/     # Get attendance details
GET    /api/attendance/today/    # Today's attendance
GET    /api/attendance/summary/  # Attendance summary
```

### Face Recognition
```
POST /api/face-recognition/recognize/    # Face recognition
POST /api/face-recognition/start/        # Start recognition service
POST /api/face-recognition/stop/         # Stop recognition service
POST /api/face-recognition/scan/         # AI-powered scan
```

### Analytics & Reporting
```
GET /api/analytics/              # Performance analytics
GET /api/daily-logs/            # System activity logs
GET /api/system/health/         # System health status
```

### Camera Management
```
GET /api/cameras/                # List cameras
GET /api/cameras/{id}/feed/      # Camera feed data
POST /api/capture-screenshot/    # Capture screenshot
```

## 🗄️ Database Schema

### Core Models

**Employee:**
- `employee_id`: Unique identifier
- `name`: Full name
- `position`: Job title
- `department`: Department name
- `is_active`: Employment status

**AttendanceRecord:**
- `employee`: Foreign key to Employee
- `date`: Attendance date
- `check_in`: Check-in time
- `check_out`: Check-out time (optional)
- `status`: Present/Absent/Late
- `confidence_score`: AI confidence
- `location`: Check-in location

**FaceDetection:**
- `employee`: Detected employee (optional)
- `confidence`: Detection confidence
- `status`: Recognized/Unknown
- `bounding_box`: Face coordinates
- `location`: Detection location

**SystemLog:**
- `level`: Log level (INFO, WARNING, ERROR)
- `message`: Log message
- `source`: Component that generated log
- `user`: Associated user (optional)

## 🔒 Security Features

### Authentication
- Session-based authentication
- CSRF protection enabled
- Secure cookie settings

### API Security
- Rate limiting per user/IP
- CORS protection
- Input validation and sanitization
- SQL injection prevention

### Data Protection
- Secure password hashing
- Sensitive data encryption
- Audit logging for all operations

## 📊 Monitoring & Analytics

### System Health
- CPU and memory usage
- Database connection status
- API response times
- Active connections count

### Performance Metrics
- Face recognition accuracy
- Processing speed
- System uptime
- Error rates

### Logging
- Structured logging with timestamps
- Different log levels
- Component-specific loggers
- Log rotation ready

## 🚀 Deployment

### Development
```bash
python manage.py runserver 127.0.0.1:8000
```

### Production
```bash
# Set DEBUG=False in settings.py
# Configure ALLOWED_HOSTS
# Use a production WSGI server (gunicorn)
# Set up reverse proxy (nginx)
# Configure SSL certificates
```

### Docker (Optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["gunicorn", "face_recognition_system.wsgi:application", "--bind", "0.0.0.0:8000"]
```

## 🧪 Testing

### Run Tests
```bash
python manage.py test
```

### API Testing
```bash
# Health check
curl http://127.0.0.1:8000/api/system/health/

# Get employees
curl http://127.0.0.1:8000/api/employees/

# Face recognition test
curl -X POST http://127.0.0.1:8000/api/face-recognition/scan/ \
  -H "Content-Type: application/json" \
  -d '{"auto_scan": true}'
```

## 🔧 Maintenance

### Database Management
```bash
# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Backup database
python manage.py dumpdata > backup.json

# Restore database
python manage.py loaddata backup.json
```

### Log Management
```bash
# View logs
tail -f logs/django.log

# Clear old logs
find logs/ -name "*.log" -mtime +30 -delete
```

## 📞 Support

### Troubleshooting
- Check system health endpoint: `/api/system/health/`
- Review application logs
- Verify database connectivity
- Test API endpoints with curl/Postman

### Common Issues
- **CORS errors**: Check CORS_ALLOWED_ORIGINS in settings
- **Database errors**: Run migrations and check permissions
- **Performance issues**: Monitor system health metrics
- **Authentication errors**: Verify session configuration

## 📈 Roadmap

### Planned Features
- [ ] Real face recognition integration (replace mock)
- [ ] WebSocket support for real-time updates
- [ ] Advanced analytics dashboard
- [ ] Multi-tenant support
- [ ] API versioning
- [ ] GraphQL API support

### Performance Improvements
- [ ] Database query optimization
- [ ] Caching layer (Redis)
- [ ] Background task processing (Celery)
- [ ] API response compression

---

**Face Recognition System Backend** - Production-ready Django REST API for enterprise face recognition and attendance management.