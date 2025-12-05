# BandSmith - IELTS Speaking Test Practice Application

BandSmith is an IELTS Speaking Test practice application that helps learners improve their speaking skills through AI-powered evaluation and detailed feedback.

## Features

- 🎤 **Practice Speaking Tests**: Complete IELTS Speaking test practice (Parts 1, 2, and 3)
- 📊 **AI-Powered Evaluation**: Uses Azure Pronunciation Assessment for accurate scoring
- 📈 **IELTS Band Scores**: Provides scores for all 4 IELTS criteria (Fluency, Vocabulary, Grammar, Pronunciation)
- 💬 **Detailed Feedback**: GPT-generated personalized feedback with specific examples
- 📚 **Question Bank Management**: Admin interface for managing IELTS questions
- 📝 **Progress Tracking**: View history of all practice sessions

## Quick Start

### Prerequisites

- **Docker Desktop** (download from [docker.com](https://www.docker.com/products/docker-desktop))
- **Node.js** version 18 or higher (download from [nodejs.org](https://nodejs.org/))
- **Git** (optional, for cloning)

### 1. Start Backend Services

```bash
cd infra
docker compose up -d
docker compose exec api python manage.py migrate
```

Wait 30-60 seconds for all services to start.

### 2. Create Users

```bash
docker compose exec api python manage.py shell
```

Then paste:
```python
from speaking.models import User
User.objects.create_user(username='admin1', password='admin1', role='ADMIN')
User.objects.create_user(username='learner1', password='learner1', role='LEARNER')
exit()
```

### 3. Start Frontend

```bash
cd ../web
npm install
```

Create `.env.local` file:
```
NEXT_PUBLIC_API_MODE=REAL
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Then start the dev server:
```bash
npm run dev
```

### 4. Access the Application

- **Frontend**: http://localhost:3000
- **API Health**: http://localhost:8000/health
- **MinIO Console**: http://localhost:9001 (minioadmin/minioadmin)

### Default Credentials

- **Admin**: `admin1` / `admin1`
- **Learner**: `learner1` / `learner1`

---

## Project Structure

```
BandSmith/
├── api/                 # Django REST API backend
│   ├── speaking/        # Main application module
│   ├── bandsmith/      # Django project settings
│   └── manage.py
├── web/                 # Next.js frontend
│   ├── app/            # Next.js app directory
│   ├── src/            # Source code
│   └── package.json
├── infra/              # Docker Compose configuration
│   ├── docker-compose.yml
│   └── env.example
├── docs/               # Documentation
├── WORKFLOW.md         # Detailed system architecture and data flow
└── README.md           # This file
```

---

## Architecture Overview

BandSmith uses a microservices architecture:

- **PostgreSQL**: Primary database for all application data
- **Redis**: Message queue for async task processing (Celery)
- **MinIO**: S3-compatible object storage for audio files
- **Django**: REST API backend
- **Celery**: Async background worker for audio processing
- **Azure Speech Service**: Speech assessment and scoring
- **OpenAI GPT**: Feedback generation

For detailed architecture and data flow documentation, see [WORKFLOW.md](./WORKFLOW.md).

---

## Common Commands

### Docker Services

```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f api      # API logs
docker compose logs -f worker   # Worker logs

# Check status
docker compose ps
```

### Django Management

```bash
# Run migrations
docker compose exec api python manage.py migrate

# Open Django shell
docker compose exec api python manage.py shell

# Create superuser
docker compose exec api python manage.py createsuperuser
```

### Frontend

```bash
# Development server
npm run dev

# Build for production
npm run build

# Run tests
npm test
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Containers won't start | Check Docker Desktop is running |
| "Connection refused" | Wait 30-60 seconds, then check `docker compose ps` |
| "Forbidden" error | Ensure you're logged in with correct role (ADMIN for admin pages) |
| Frontend can't connect to API | Check `.env.local` has `NEXT_PUBLIC_API_MODE=REAL` |
| Audio upload fails | Check MinIO is running and accessible |
| Evaluation not working | Check Celery worker logs: `docker compose logs -f worker` |

---

## Development

### Environment Variables

Backend environment variables are set in `infra/docker-compose.yml`. Key variables:

- `AZURE_SPEECH_KEY`: Azure Speech Service API key
- `AZURE_SPEECH_REGION`: Azure region (e.g., `japaneast`)
- `OPENAI_API_KEY`: OpenAI API key for feedback generation
- `BANDSMITH_SPEECH_MODE`: `LIVE` or `MOCK` (default: `MOCK`)

### Running Tests

```bash
# Backend tests
docker compose exec api python manage.py test

# Frontend tests
cd web
npm test
```

### Code Structure

- **API Endpoints**: `api/speaking/views/`
- **Database Models**: `api/speaking/models.py`
- **Celery Tasks**: `api/speaking/tasks.py`
- **Azure Integration**: `api/speaking/azure_adapter.py`
- **Feedback Generation**: `api/speaking/feedback_adapter.py`

---

## Documentation

- **[WORKFLOW.md](./WORKFLOW.md)**: Comprehensive system architecture, component details, and data flow
- **[infra/README.md](./infra/README.md)**: Infrastructure setup and configuration
- **[web/README.md](./web/README.md)**: Frontend development guide

---

## License

[Add your license information here]

---

## Support

For issues, questions, or contributions, please [create an issue](link-to-issues) or contact the development team.

