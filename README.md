# Full-Stack Django Project

A production-ready Django application featuring real-time messaging, user profiles, and a modern responsive UI. Built with professional deployment practices suitable for showcasing as work experience.

## Author

**Robyetul Islam**

## Project Overview

This repository contains a full-stack Django application called **rirheadq** - a Twitter-like social platform with the following features:

### Features
- **Authentication**: User registration, login, logout with secure password handling
- **Posts/Tweets**: Create, edit, delete posts with character limits
- **Real-time Messaging**: Private chat between users with thread management
- **User Profiles**: Customizable display names and profile pictures
- **Search**: Full-text search across posts and users
- **Responsive UI**: Mobile-first design with CSS custom properties
- **Production Hardening**: CSP, HSTS, rate limiting, brute-force protection
- **Monitoring**: Health check endpoint, structured logging, Sentry integration

### Tech Stack

| Layer | Technology |
|-------|------------|
| Framework | Django 5.2 |
| Database | PostgreSQL 16 (production), SQLite (development) |
| Cache/Queue | Redis 7 |
| Web Server | Gunicorn + Nginx |
| Static Files | WhiteNoise |
| Containerization | Docker multi-stage builds |
| Orchestration | Docker Compose |
| CI/CD | GitHub Actions |
| Monitoring | Sentry, structured JSON logging |
| Security | django-axes, django-ratelimit, CSP, HSTS |

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 16+ (optional, SQLite works for dev)
- Redis 7+ (optional, for caching/rate limiting)

### Setup

```bash
# Navigate to project directory
cd rirheadq

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic --noinput

# Run development server
python manage.py runserver
```

Visit `http://localhost:8000` to see the application.

## Project Structure

```
Fullstact Django/
├── README.md                 # This file
├── rirheadq/                 # Main Django project
│   ├── .github/workflows/    # CI/CD pipelines
│   ├── rirheadq/             # Project settings
│   ├── tweet/                # Main application
│   ├── static/               # Static assets
│   ├── media/                # User uploads (dev)
│   ├── templates/            # Base templates
│   ├── requirements.txt      # Python dependencies
│   ├── Dockerfile            # Multi-stage Docker build
│   ├── docker-compose.yml    # Service orchestration
│   ├── nginx.conf            # Nginx reverse proxy config
│   └── pytest.ini           # Test configuration
```

## Documentation

For detailed documentation including production deployment, testing, security features, and CI/CD pipeline, see the [project README](rirheadq/README.md).

## License

MIT License - see LICENSE file for details.

---

*Built by Robyetul Islam*