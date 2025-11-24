# BandSmith Infrastructure

This directory contains Docker Compose configuration for running the BandSmith backend services locally.

## Prerequisites

- Docker and Docker Compose installed
- Ports 5432, 6379, 8000, 9000, 9001 available

## Quick Start

1. **Start all services:**
   ```bash
   docker compose up -d
   ```

2. **Run migrations:**
   ```bash
   docker compose exec api python manage.py migrate
   ```

3. **Create a superuser:**
   ```bash
   docker compose exec api python manage.py createsuperuser
   ```

4. **Create test users (ADMIN and LEARNER):**
   ```bash
   docker compose exec api python manage.py shell
   ```
   
   Then in the Django shell:
   ```python
   from speaking.models import User
   
   # Create ADMIN user
   admin_user = User.objects.create_user(
       username='admin1',
       password='admin1',
       role='ADMIN'
   )
   
   # Create LEARNER user
   learner_user = User.objects.create_user(
       username='learner1',
       password='learner1',
       role='LEARNER'
   )
   ```

## Services

- **PostgreSQL** (port 5432): Database
- **Redis** (port 6379): Celery broker and result backend
- **MinIO** (ports 9000, 9001): S3-compatible object storage for audio files
  - Console: http://localhost:9001
  - Access Key: minioadmin (default)
  - Secret Key: minioadmin (default)
  - Bucket: `bandsmith-audio` (created automatically)
- **API** (port 8000): Django REST API
  - Health check: http://localhost:8000/health
  - Admin: http://localhost:8000/admin
- **Worker**: Celery worker for async audio scoring tasks

## Environment Variables

Copy `.env.dev` to `.env` and modify as needed, or set environment variables directly.

### Required Environment Variables

- `DB_NAME`, `DB_USER`, `DB_PASSWORD`: PostgreSQL database credentials
- `SECRET_KEY`: Django secret key
- `CELERY_BROKER_URL`: Redis URL for Celery broker (default: `redis://redis:6379/0`)
- `CELERY_RESULT_BACKEND`: Redis URL for Celery results (default: `redis://redis:6379/1`)
- `S3_ENDPOINT_URL`: MinIO endpoint (default: `http://minio:9000`)
- `S3_ACCESS_KEY`: MinIO access key (default: `minioadmin`)
- `S3_SECRET_KEY`: MinIO secret key (default: `minioadmin`)
- `S3_BUCKET_NAME`: S3 bucket name (default: `bandsmith-audio`)
- `MAX_AUDIO_MB`: Maximum audio file size in MB (default: `10`)

## Useful Commands

- **View logs:**
  ```bash
  # API logs
  docker compose logs -f api
  
  # Worker logs (Celery tasks)
  docker compose logs -f worker
  
  # All services
  docker compose logs -f
  ```

- **Stop services:**
  ```bash
  docker compose down
  ```

- **Stop and remove volumes (clean slate):**
  ```bash
  docker compose down -v
  ```

- **Run Django management commands:**
  ```bash
  docker compose exec api python manage.py <command>
  ```

- **Access Django shell:**
  ```bash
  docker compose exec api python manage.py shell
  ```

- **Verify Celery worker is running:**
  ```bash
  docker compose logs worker | grep "celery@"
  ```
  You should see a message like: `celery@<hostname> ready.`

- **Monitor Celery tasks:**
  ```bash
  # Watch worker logs in real-time
  docker compose logs -f worker
  
  # Check for task processing
  docker compose logs worker | grep "score_audio"
  ```

## Testing the API

1. **Health check:**
   ```bash
   curl http://localhost:8000/health
   ```

2. **Login as admin:**
   ```bash
   curl -X POST http://localhost:8000/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username":"admin1","password":"admin1"}'
   ```

3. **Login as learner:**
   ```bash
   curl -X POST http://localhost:8000/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username":"learner1","password":"learner1"}'
   ```

4. **Get current user (with token from login):**
   ```bash
   curl http://localhost:8000/auth/me \
     -H "Authorization: Bearer <token>"
   ```

