# rirheadq - A Twitter-like Social Platform

A production-ready Django application featuring real-time messaging, user profiles, and a modern responsive UI. Built with professional deployment practices suitable for showcasing as work experience.

## Features

- **Authentication**: User registration, login, logout with secure password handling
- **Posts/Tweets**: Create, edit, delete posts with character limits
- **Real-time Messaging**: Private chat between users with thread management
- **User Profiles**: Customizable display names and profile pictures
- **Search**: Full-text search across posts and users
- **Responsive UI**: Mobile-first design with CSS custom properties
- **Production Hardening**: CSP, HSTS, rate limiting, brute-force protection
- **Monitoring**: Health check endpoint, structured logging, Sentry integration

## Tech Stack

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

## Quick Start (Development)

### Prerequisites

- Python 3.11+
- PostgreSQL 16+ (optional, SQLite works for dev)
- Redis 7+ (optional, for caching/rate limiting)

### Setup

```bash
# Clone and navigate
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

## Production Deployment

### Using Docker Compose (Recommended)

```bash
# Configure production environment
cp .env.example .env.production
# Edit .env.production with production values:
# - Strong SECRET_KEY
# - Database credentials
# - Redis password
# - ALLOWED_HOSTS
# - SENTRY_DSN (optional)
# - AWS credentials for media storage (optional)

# Build and start all services
docker compose -f docker-compose.yml up -d --build

# Run migrations
docker compose exec web python manage.py migrate

# Create superuser
docker compose exec web python manage.py createsuperuser

# Collect static files
docker compose exec web python manage.py collectstatic --noinput
```

Services will be available at:
- Application: `http://localhost` (via Nginx on port 80/443)
- Health check: `http://localhost/health/`

### Manual Deployment

1. **Provision Infrastructure**:
   - PostgreSQL 16 database
   - Redis 7 instance
   - SSL certificates (Let's Encrypt recommended)

2. **Configure Environment**:
   ```bash
   export DJANGO_SETTINGS_MODULE=rirheadq.settings_prod
   export SECRET_KEY="your-strong-secret-key"
   export DATABASE_URL="postgres://user:pass@host:5432/dbname"
   export REDIS_URL="redis://:password@host:6379/0"
   export ALLOWED_HOSTS="yourdomain.com,www.yourdomain.com"
   ```

3. **Deploy Application**:
   ```bash
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic --noinput
   gunicorn rirheadq.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```

4. **Configure Nginx** (use provided `nginx.conf`):
   - Update `server_name` with your domain
   - Configure SSL certificates
   - Set up rate limiting zones

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Django secret key (50+ chars) |
| `DEBUG` | No | Debug mode (default: False) |
| `ALLOWED_HOSTS` | Yes | Comma-separated hostnames |
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `REDIS_URL` | Yes | Redis connection string |
| `CSRF_TRUSTED_ORIGINS` | Yes | Trusted origins for CSRF |
| `SECURE_SSL_REDIRECT` | No | Force HTTPS (default: True) |
| `SENTRY_DSN` | No | Sentry error tracking DSN |
| `AWS_ACCESS_KEY_ID` | No | AWS credentials for S3 media |
| `AWS_SECRET_ACCESS_KEY` | No | AWS secret key |
| `AWS_STORAGE_BUCKET_NAME` | No | S3 bucket for media files |
| `AWS_S3_REGION_NAME` | No | AWS region |
| `EMAIL_HOST` | No | SMTP host for emails |
| `EMAIL_PORT` | No | SMTP port |
| `EMAIL_HOST_USER` | No | SMTP username |
| `EMAIL_HOST_PASSWORD` | No | SMTP password |

## Project Structure

```
rirheadq/
├── .github/workflows/       # CI/CD pipelines
├── rirheadq/               # Project settings
│   ├── settings.py         # Development settings
│   ├── settings_prod.py    # Production settings
│   ├── urls.py             # URL routing
│   └── wsgi.py             # WSGI entry point
├── tweet/                  # Main application
│   ├── models.py           # Data models
│   ├── views.py            # View logic
│   ├── forms.py            # Form definitions
│   ├── urls.py             # App URLs
│   ├── tests/              # Test suite
│   └── templates/          # HTML templates
├── static/                 # Static assets (CSS, JS)
├── media/                  # User uploads (dev only)
├── templates/              # Base templates
├── requirements.txt        # Python dependencies
├── Dockerfile              # Multi-stage Docker build
├── docker-compose.yml      # Service orchestration
├── nginx.conf              # Nginx reverse proxy config
├── pytest.ini             # Test configuration
├── .pre-commit-config.yaml # Pre-commit hooks
└── .env.example           # Environment template
```

## Testing

```bash
# Run all tests with coverage
pytest --cov=rirheadq --cov=tweet --cov-report=html

# Run specific test module
pytest tweet/tests/test_models.py -v

# Run with specific marker
pytest -m "not slow"
```

## Security Features

- **Content Security Policy**: Strict CSP with nonce-based scripts
- **HSTS**: HTTP Strict Transport Security with preload
- **Secure Cookies**: HttpOnly, Secure, SameSite flags
- **Rate Limiting**: Per-IP limits on auth endpoints
- **Brute Force Protection**: django-axes with lockout
- **SQL Injection Prevention**: ORM-only queries
- **XSS Protection**: Template auto-escaping, CSP
- **CSRF Protection**: Django's built-in CSRF middleware
- **Dependency Scanning**: Bandit + Safety in CI

## Monitoring & Observability

- **Health Check**: `GET /health/` returns JSON status
- **Structured Logging**: JSON logs with correlation IDs
- **Error Tracking**: Sentry integration (configure `SENTRY_DSN`)
- **Metrics**: Gunicorn access logs, Nginx access logs

## CI/CD Pipeline

The GitHub Actions workflow (`.github/workflows/ci-cd.yml`) includes:

1. **Lint & Type Check**: Ruff + MyPy
2. **Tests**: Pytest with PostgreSQL + Redis services
3. **Security Scan**: Bandit (SAST) + Safety (dependencies)
4. **Docker Build**: Multi-platform images pushed to GHCR
5. **Deploy Staging**: Auto-deploy on `develop` branch
6. **Deploy Production**: Manual trigger on release publish

## Contributing

1. Install pre-commit hooks: `pre-commit install`
2. Make changes with tests
3. Ensure all checks pass: `pre-commit run --all-files`
4. Submit PR

## License

MIT License - see LICENSE file for details.

## Professional Highlights

This project demonstrates:

- **Full-stack Django development** with modern patterns
- **Production deployment** with Docker, Nginx, Gunicorn
- **Security hardening** following OWASP best practices
- **CI/CD automation** with GitHub Actions
- **Testing culture** with pytest, coverage, factories
- **Code quality** with Ruff, MyPy, pre-commit hooks
- **Observability** with structured logging, health checks, Sentry
- **Scalability** with Redis caching, connection pooling, multi-worker setup