# BandSmith - Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### 1. Start Backend
```bash
cd infra
docker compose up -d
docker compose exec api python manage.py migrate
```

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
# Create .env.local with:
# NEXT_PUBLIC_API_MODE=REAL
# NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

### 4. Open Application
- Frontend: http://localhost:3000
- API: http://localhost:8000/health
- MinIO Console: http://localhost:9001 (minioadmin/minioadmin)

---

## 📝 Common Commands

### Docker
```bash
docker compose up -d          # Start all services
docker compose down            # Stop all services
docker compose logs -f api     # View API logs
docker compose logs -f worker  # View worker logs
docker compose ps              # Check status
```

### Django
```bash
docker compose exec api python manage.py migrate      # Run migrations
docker compose exec api python manage.py shell       # Open shell
docker compose exec api python manage.py test       # Run tests
```

### Frontend
```bash
npm run dev        # Start dev server
npm run build      # Build for production
npm test           # Run tests
```

---

## 🔑 Default Credentials

- **Admin**: `admin1` / `admin1`
- **Learner**: `learner1` / `learner1`
- **MinIO**: `minioadmin` / `minioadmin`

---

## 🐛 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| Containers won't start | Check Docker Desktop is running |
| "Connection refused" | Wait 30s, then `docker compose ps` |
| "Forbidden" error | Check you're logged in as ADMIN |
| Frontend errors | Check `.env.local` has `NEXT_PUBLIC_API_MODE=REAL` |

---

**For detailed instructions, see [GETTING_STARTED.md](./GETTING_STARTED.md)**


