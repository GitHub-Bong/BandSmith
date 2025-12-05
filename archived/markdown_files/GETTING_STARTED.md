# BandSmith - Complete Getting Started Guide

This guide will walk you through setting up and running the BandSmith application from scratch.

## 📋 Table of Contents

1. [What is BandSmith?](#what-is-bandsmith)
2. [Prerequisites](#prerequisites)
3. [Step 1: Backend Setup (Docker)](#step-1-backend-setup-docker)
4. [Step 2: Create Users](#step-2-create-users)
5. [Step 3: Frontend Setup](#step-3-frontend-setup)
6. [Step 4: Understanding the Application](#step-4-understanding-the-application)
7. [Step 5: Testing the Features](#step-5-testing-the-features)
8. [Troubleshooting](#troubleshooting)

---

## What is BandSmith?

BandSmith is an IELTS Speaking Test practice application that:
- Allows learners to practice speaking tests (Part 1, Part 2, Part 3)
- Records audio responses
- Evaluates responses using AI (currently using a mock/stub implementation)
- Provides IELTS band scores (0-9) and feedback tips
- Tracks progress and statistics
- Allows admins to manage topics and question banks

---

## Prerequisites

Before starting, make sure you have:

1. **Docker Desktop** installed and running
   - Download from: https://www.docker.com/products/docker-desktop
   - Make sure Docker is running (you should see the Docker icon in your system tray)

2. **Node.js** (version 18 or higher)
   - Download from: https://nodejs.org/
   - Verify installation: Open terminal and run `node --version`

3. **Git** (optional, if cloning from repository)

4. **A code editor** (VS Code, Cursor, etc.)

---

## Step 1: Backend Setup (Docker)

The backend runs in Docker containers. Let's set it up:

### 1.1 Navigate to the Infrastructure Directory

Open a terminal (PowerShell on Windows) and navigate to the project:

```bash
cd C:\Users\bweil\BandSmith\infra
```

### 1.2 Start All Services

This will start PostgreSQL, Redis, MinIO, the Django API, and the Celery worker:

```bash
docker compose up -d
```

**What this does:**
- `up` - Starts the containers
- `-d` - Runs in "detached" mode (runs in background)

**Expected output:** You should see containers starting:
```
[+] Running 6/6
 ✔ Container bandsmith-postgres  Started
 ✔ Container bandsmith-redis    Started
 ✔ Container bandsmith-minio    Started
 ✔ Container bandsmith-api      Started
 ✔ Container bandsmith-worker    Started
```

**Wait 30-60 seconds** for all services to fully start.

### 1.3 Check Service Status

Verify all services are running:

```bash
docker compose ps
```

You should see all services with status "Up" (healthy).

### 1.4 Run Database Migrations

This creates the database tables:

```bash
docker compose exec api python manage.py migrate
```

**Expected output:**
```
Operations to perform:
  Apply all migrations: ...
Running migrations:
  Applying speaking.0001_initial... OK
  ...
```

### 1.5 Verify Services Are Working

**Test the API health endpoint:**
```bash
curl http://localhost:8000/health
```

Or open in browser: http://localhost:8000/health

You should see: `{"status":"ok"}`

**Check what services are running:**
- **API**: http://localhost:8000
- **MinIO Console**: http://localhost:9001 (login: minioadmin/minioadmin)
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

---

## Step 2: Create Users

You need to create at least two users: one ADMIN and one LEARNER.

### 2.1 Open Django Shell

```bash
docker compose exec api python manage.py shell
```

### 2.2 Create Users

Copy and paste this code into the shell:

```python
from speaking.models import User

# Create ADMIN user
admin_user = User.objects.create_user(
    username='admin1',
    password='admin1',
    role='ADMIN'
)
print(f"Created admin user: {admin_user.username}")

# Create LEARNER user
learner_user = User.objects.create_user(
    username='learner1',
    password='learner1',
    role='LEARNER'
)
print(f"Created learner user: {learner_user.username}")

# Exit the shell
exit()
```

**Note:** You can create more users later if needed.

### 2.3 Verify Users Were Created

Test login with curl (optional):

```bash
# Test admin login
curl -X POST http://localhost:8000/auth/login -H "Content-Type: application/json" -d "{\"username\":\"admin1\",\"password\":\"admin1\"}"

# Test learner login
curl -X POST http://localhost:8000/auth/login -H "Content-Type: application/json" -d "{\"username\":\"learner1\",\"password\":\"learner1\"}"
```

You should receive a JSON response with a `token` field.

---

## Step 3: Frontend Setup

Now let's set up the web application.

### 3.1 Navigate to Web Directory

Open a **new terminal window** (keep the backend terminal open):

```bash
cd C:\Users\bweil\BandSmith\web
```

### 3.2 Install Dependencies

```bash
npm install
```

This downloads all required packages. It may take a few minutes.

### 3.3 Configure API Mode

Create a file named `.env.local` in the `web` directory:

**For Windows PowerShell:**
```powershell
cd C:\Users\bweil\BandSmith\web
New-Item -Path .env.local -ItemType File
```

**Then edit `.env.local` and add:**
```env
NEXT_PUBLIC_API_MODE=REAL
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

**What this means:**
- `REAL` mode = Connect to the actual Django backend
- `MOCK` mode = Use fake data (no backend needed)

### 3.4 Start the Frontend

```bash
npm run dev
```

**Expected output:**
```
  ▲ Next.js 14.x.x
  - Local:        http://localhost:3000
  - Ready in 2.3s
```

### 3.5 Open the Application

Open your browser and go to: **http://localhost:3000**

You should see the login page!

---

## Step 4: Understanding the Application

### 4.1 Application Structure

```
BandSmith/
├── api/              # Django backend (Python)
│   ├── bandsmith/    # Django project settings
│   └── speaking/     # Main app (models, views, etc.)
├── web/              # Next.js frontend (TypeScript/React)
│   ├── app/          # Pages (login, runner, results, etc.)
│   └── src/          # Components, API clients, hooks
└── infra/            # Docker Compose configuration
```

### 4.2 User Roles

**ADMIN:**
- Can create and manage topics
- Can create and manage question banks
- Can view all user data
- Access: `/admin` page

**LEARNER:**
- Can take speaking tests
- Can view their own results and statistics
- Cannot access admin features
- Access: `/runner/p1`, `/runs/*/result`

### 4.3 Application Flow

**For Learners:**
1. **Login** → `/login` page
2. **Start Test** → Click "Start Test" → Creates a new run
3. **Record Audio** → `/runner/p1` page
   - Answer questions by recording audio
   - Upload audio to S3/MinIO
   - Submit for evaluation
4. **View Results** → `/runs/{runId}/result` page
   - See IELTS band scores (0-9)
   - Read feedback tips
   - View statistics

**For Admins:**
1. **Login** → `/login` page
2. **Manage Topics** → `/admin` page
   - Create topics (e.g., "Travel", "Education")
   - Edit/delete topics
3. **Manage Question Banks** → `/admin` page
   - Create questions for Part 1, 2, or 3
   - Link questions to topics
   - Publish questions (DRAFT → APPROVED)

### 4.4 Key Features

**Audio Recording:**
- Records audio in browser
- Uploads to S3/MinIO storage
- Processes asynchronously via Celery

**Scoring System:**
- Currently uses a deterministic mock (generates scores based on hash)
- Scores: Fluency & Coherence, Lexical Resource, Grammar, Pronunciation
- Overall score: Average of the four scores
- Provides personalized tips

**Progress Tracking:**
- View all past test runs
- See statistics (average scores, best scores)
- Track improvement over time
- Practice streak calendar

---

## Step 5: Testing the Features

### 5.1 Test as a Learner

1. **Login as Learner:**
   - Go to http://localhost:3000/login
   - Username: `learner1`
   - Password: `learner1`
   - Click "Sign In"

2. **Start a Test:**
   - You should see a "Start Test" button
   - Click it to create a new run

3. **Take Part 1 Test:**
   - You'll see questions (e.g., "What's your name?")
   - Click the record button
   - Speak your answer
   - Click stop when done
   - Answer 3 questions total
   - Click "View Results" when complete

4. **View Results:**
   - See your IELTS band scores
   - Read feedback tips
   - View statistics

### 5.2 Test as an Admin

1. **Login as Admin:**
   - Go to http://localhost:3000/login
   - Username: `admin1`
   - Password: `admin1`
   - Click "Sign In"

2. **Create a Topic:**
   - Navigate to `/admin` (or click "Admin" in navigation)
   - Click "Create Topic"
   - Enter name: "Travel"
   - Enter description (optional): "Questions about travel and tourism"
   - Click "Create"
   - You should see the topic in the list

3. **Create a Question:**
   - Click "Create Bank Item"
   - Select Part: "Part 1"
   - Select Topic: "Travel"
   - Enter Question: "Do you like traveling?"
   - Status: "DRAFT"
   - Click "Create"
   - Click "Publish" to change status to APPROVED

### 5.3 Monitor Backend Activity

**View API logs:**
```bash
docker compose logs -f api
```

**View Celery worker logs (for audio scoring):**
```bash
docker compose logs -f worker
```

**View all logs:**
```bash
docker compose logs -f
```

---

## Troubleshooting

### Problem: Docker containers won't start

**Solution:**
1. Make sure Docker Desktop is running
2. Check if ports are already in use:
   ```bash
   # Windows PowerShell
   netstat -ano | findstr :8000
   netstat -ano | findstr :5432
   ```
3. Stop conflicting services or change ports in `docker-compose.yml`

### Problem: "Connection refused" when accessing API

**Solution:**
1. Check if containers are running:
   ```bash
   docker compose ps
   ```
2. Check container logs:
   ```bash
   docker compose logs api
   ```
3. Restart containers:
   ```bash
   docker compose restart
   ```

### Problem: Frontend shows "Failed to fetch" errors

**Solution:**
1. Make sure backend is running (`docker compose ps`)
2. Check `.env.local` has correct API URL
3. Verify API is accessible: http://localhost:8000/health
4. Check browser console for detailed errors

### Problem: Can't create topic (Forbidden error)

**Solution:**
1. Make sure you're logged in as ADMIN (not LEARNER)
2. Check your token is valid (try logging out and back in)
3. Verify user role in database:
   ```bash
   docker compose exec api python manage.py shell
   ```
   ```python
   from speaking.models import User
   user = User.objects.get(username='admin1')
   print(user.role)  # Should print 'ADMIN'
   ```

### Problem: Audio upload fails

**Solution:**
1. Check MinIO is running:
   ```bash
   docker compose ps minio
   ```
2. Check MinIO logs:
   ```bash
   docker compose logs minio
   ```
3. Verify bucket exists (should be created automatically)

### Problem: Scores not appearing

**Solution:**
1. Check Celery worker is running:
   ```bash
   docker compose ps worker
   ```
2. Check worker logs for errors:
   ```bash
   docker compose logs worker
   ```
3. Verify Redis is running (Celery needs it)

### Problem: Database errors

**Solution:**
1. Run migrations again:
   ```bash
   docker compose exec api python manage.py migrate
   ```
2. Check PostgreSQL is running:
   ```bash
   docker compose ps postgres
   ```

---

## Useful Commands Reference

### Docker Commands

```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# Stop and remove all data (fresh start)
docker compose down -v

# View logs
docker compose logs -f api        # API logs
docker compose logs -f worker      # Worker logs
docker compose logs -f             # All logs

# Restart a service
docker compose restart api

# Check service status
docker compose ps
```

### Django Commands

```bash
# Run migrations
docker compose exec api python manage.py migrate

# Create superuser (for Django admin)
docker compose exec api python manage.py createsuperuser

# Open Django shell
docker compose exec api python manage.py shell

# Run tests
docker compose exec api python manage.py test
```

### Frontend Commands

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Run tests
npm test
```

---

## Next Steps

1. **Explore the code:**
   - Backend: `api/speaking/` - Models, views, serializers
   - Frontend: `web/app/` - Pages and components

2. **Read the documentation:**
   - `docs/API.md` - API endpoints specification
   - `docs/SPEC.md` - Application specification
   - `docs/ARCHITECTURE.md` - System architecture

3. **Customize:**
   - Add more topics and questions
   - Modify scoring algorithm (in `api/speaking/services/responses_api.py`)
   - Customize UI styling

4. **Test:**
   - Run Cypress E2E tests: `npm run cypress:open` (in web directory)
   - Run Django unit tests: `docker compose exec api python manage.py test`

---

## Summary

You now have:
- ✅ Backend running (Docker: PostgreSQL, Redis, MinIO, Django API, Celery)
- ✅ Frontend running (Next.js on http://localhost:3000)
- ✅ Users created (admin1, learner1)
- ✅ Understanding of the application flow

**Happy coding! 🚀**


