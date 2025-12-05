# BandSmith - First Time User Guide

Welcome to BandSmith! This guide will help you get started with the IELTS Speaking Test practice application.

## Table of Contents

1. [System Overview](#system-overview)
2. [Prerequisites](#prerequisites)
3. [Initial Setup](#initial-setup)
4. [Accessing the Application](#accessing-the-application)
5. [Taking Your First Test](#taking-your-first-test)
6. [Viewing Results](#viewing-results)
7. [Admin Features](#admin-features-optional)
8. [Troubleshooting](#troubleshooting)

---

## System Overview

BandSmith is an IELTS Speaking Test practice application that:

- ✅ Provides complete IELTS Speaking test practice (Parts 1, 2, and 3)
- ✅ Uses AI-powered evaluation (Azure Pronunciation Assessment)
- ✅ Provides IELTS band scores for all 4 criteria:
  - **Fluency & Coherence**
  - **Lexical Resource** (Vocabulary)
  - **Grammatical Range & Accuracy**
  - **Pronunciation**
- ✅ Generates detailed, personalized feedback with specific examples
- ✅ Tracks your progress over time

---

## Prerequisites

Before you begin, ensure you have:

- ✅ **Docker Desktop** installed and running
  - Download from: https://www.docker.com/products/docker-desktop
  - Make sure Docker Desktop is running (you should see the Docker icon in your system tray)
- ✅ **Node.js** version 18 or higher
  - Download from: https://nodejs.org/
  - Verify installation: Open terminal/command prompt and run `node --version`
- ✅ **A modern web browser** (Chrome, Firefox, Edge, or Safari)
- ✅ **Microphone access** enabled in your browser (required for recording)

---

## Initial Setup

### Step 1: Start Backend Services

1. Open a terminal/command prompt
2. Navigate to the project's `infra` directory:
   ```bash
   cd BandSmith/infra
   ```
3. Start all backend services:
   ```bash
   docker compose up -d
   ```
   This will start:
   - PostgreSQL database
   - Redis (for task processing)
   - MinIO (for audio storage)
   - Django API server
   - Celery worker (for audio processing)

4. Wait 30-60 seconds for all services to start

5. Run database migrations:
   ```bash
   docker compose exec api python manage.py migrate
   ```

### Step 2: Create Test Users

1. Open Django shell:
   ```bash
   docker compose exec api python manage.py shell
   ```

2. Copy and paste the following code to create test users:
   ```python
   from speaking.models import User
   
   # Create ADMIN user
   User.objects.create_user(username='admin1', password='admin1', role='ADMIN')
   
   # Create LEARNER user
   User.objects.create_user(username='learner1', password='learner1', role='LEARNER')
   
   print("Users created successfully!")
   exit()
   ```

3. You should see "Users created successfully!" message

### Step 3: Start Frontend

1. Open a **new** terminal/command prompt window
2. Navigate to the project's `web` directory:
   ```bash
   cd BandSmith/web
   ```
3. Install dependencies (first time only):
   ```bash
   npm install
   ```
   This may take 2-3 minutes.

4. Create environment file:
   - Create a file named `.env.local` in the `web` directory
   - Add the following content:
     ```
     NEXT_PUBLIC_API_MODE=REAL
     NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
     ```

5. Start the frontend development server:
   ```bash
   npm run dev
   ```

6. You should see:
   ```
   ✓ Ready in X seconds
   ○ Local:        http://localhost:3000
   ```

---

## Accessing the Application

### Step 1: Open the Application

1. Open your web browser
2. Navigate to: **http://localhost:3000**

### Step 2: Login

You have two options:

#### Option A: Login as Learner (Recommended for Testing)

1. On the login page, enter:
   - **Username**: `learner1`
   - **Password**: `learner1`
2. Click **"Sign In"**
3. You will be redirected to the test runner page

#### Option B: Register a New Account

1. Click **"Sign Up"** on the login page
2. Enter:
   - **Username**: (choose any username)
   - **Password**: (choose a password)
   - **Confirm Password**: (re-enter your password)
3. Click **"Create Account"**
4. You will be automatically logged in and redirected to the test runner

---

## Taking Your First Test

### Overview

The IELTS Speaking Test consists of 3 parts:

- **Part 1**: Introduction and interview (4-5 minutes)
  - Personal questions about familiar topics
  - Example: "Do you like reading books?"
  
- **Part 2**: Long turn (3-4 minutes)
  - You receive a cue card with a topic
  - 1 minute to prepare
  - 2 minutes to speak
  
- **Part 3**: Discussion (4-5 minutes)
  - Abstract discussion related to Part 2 topic
  - More complex questions

### Step-by-Step: Taking a Test

#### Step 1: Start a New Test

1. On the test runner page, click **"Start New Test"**
2. A new test session will be created

#### Step 2: Part 1 - Introduction and Interview

1. You will see 3 questions displayed
2. **Allow microphone access** when prompted by your browser
3. Click the **"Start Recording"** button
4. Answer each question naturally:
   - Speak clearly and at a normal pace
   - Aim for 2-3 sentences per answer
   - Don't worry about perfection - speak naturally!
5. Click **"Stop Recording"** when finished
6. Your audio will be uploaded automatically
7. Click **"Next"** to proceed to Part 2

**Tips for Part 1:**
- Answer directly and concisely
- Provide brief reasons or examples
- Don't memorize answers - speak naturally

#### Step 3: Part 2 - Long Turn

1. You will see a **cue card** with a topic and bullet points
2. You have **1 minute** to prepare (timer will count down)
3. Use this time to:
   - Think about what to say
   - Note key points
   - Plan your response
4. After 1 minute, click **"Start Recording"**
5. Speak for **2 minutes** about the topic:
   - Cover all bullet points on the cue card
   - Speak continuously
   - Use the full 2 minutes if possible
6. Click **"Stop Recording"** when finished
7. Click **"Next"** to proceed to Part 3

**Tips for Part 2:**
- Use the full 2 minutes
- Cover all bullet points
- Speak at a natural pace
- Use examples and details

#### Step 4: Part 3 - Discussion

1. You will see 3 discussion questions
2. Click **"Start Recording"** for the first question
3. Answer each question:
   - Provide detailed answers
   - Give reasons and examples
   - Express opinions
   - Aim for 1-2 minutes per answer
4. Click **"Stop Recording"** after each answer
5. Click **"Next"** to move to the next question
6. After all 3 questions, click **"Finish Test"**

**Tips for Part 3:**
- Think before you speak
- Provide detailed, thoughtful answers
- Use complex sentence structures
- Express and justify opinions

#### Step 5: Processing

1. After finishing the test, you will see a "Processing..." message
2. The system is now:
   - Analyzing your audio recordings
   - Generating scores for each part
   - Creating detailed feedback
3. This typically takes **30-60 seconds** per part
4. The page will automatically refresh when results are ready

---

## Viewing Results

### Step 1: Access Results Page

1. After processing completes, you will be automatically redirected to the results page
2. Alternatively, you can:
   - Go to your **Profile** page
   - Click on any test from your history
   - Click **"View Results"**

### Step 2: Understanding Your Scores

The results page shows:

#### Overall Band Score
- Your average IELTS band score (0.0 - 9.0)
- Example: **6.5** means you scored 6.5 overall

#### Criterion Scores
For each criterion, you'll see:
- **Fluency & Coherence**: How smoothly you speak
- **Lexical Resource**: Your vocabulary range and accuracy
- **Grammatical Range & Accuracy**: Your grammar and sentence structures
- **Pronunciation**: How clearly you pronounce words

Each criterion shows:
- Your band score (0.0 - 9.0)
- Specific issues identified (if any)
- Strengths highlighted

#### Part-by-Part Breakdown

For each part (1, 2, 3), you'll see:
- **Band Scores**: Individual scores for each criterion
- **Statistics**: 
  - Duration (how long you spoke)
  - Word count
  - Words per minute
- **Feedback**: Detailed, personalized feedback with:
  - What you did well
  - Areas for improvement
  - Specific examples from your speech
  - Actionable suggestions

#### Overall Feedback

At the bottom, you'll see:
- **Overall Comment**: Summary of your performance across all parts
- **Top Suggestions**: 4-5 most important areas to improve
- **Encouragement**: Positive reinforcement

### Step 3: Interpreting Your Scores

**Band Score Guide:**
- **9.0**: Expert user (native-like)
- **7.0-8.5**: Good user (fluent with minor errors)
- **6.0-6.5**: Competent user (effective communication)
- **5.0-5.5**: Modest user (basic communication)
- **4.0-4.5**: Limited user (frequent problems)
- **Below 4.0**: Extremely limited user

**What to Focus On:**
- If any criterion is below 6.0, prioritize improving that area
- Read the detailed feedback for specific suggestions
- Practice the suggested corrections

---

## Admin Features (Optional)

If you need to test admin features, login with:
- **Username**: `admin1`
- **Password**: `admin1`

### Admin Dashboard

1. After logging in as admin, you'll see the **Question Bank** page
2. Here you can:
   - View all IELTS questions
   - Add new questions
   - Edit existing questions
   - Approve or archive questions
   - Use AI to generate questions

### Key Admin Features

#### Viewing Questions
- Questions are organized by **Part** (Part 1, Part 2, Part 3)
- Filter by **Status** (DRAFT, APPROVED, ARCHIVED)
- Filter by **Topic**
- Search for specific questions

#### Adding Questions
1. Click **"Add New Question"**
2. Select:
   - **Part**: Part 1, 2, or 3
   - **Type**: Question type
   - **Topic**: Topic category
   - **Text**: Question text
3. Click **"Save"**

#### AI Question Generation
1. Click **"AI Generate Questions"** button
2. Configure:
   - **Part**: Part 1, 2, or 3
   - **Topic**: Select a topic
   - **Count**: Number of questions (1-10)
   - **Creativity**: Safe, Balanced, or Creative
3. Click **"Generate"**
4. Generated questions will appear with status "DRAFT"

#### Batch Operations
1. Select multiple questions using checkboxes
2. Choose an action:
   - **Batch Approve**: Approve selected questions
   - **Batch Archive**: Archive selected questions

---

## Troubleshooting

### Problem: "Connection refused" or "Cannot connect to API"

**Solution:**
1. Check that Docker Desktop is running
2. Verify backend services are up:
   ```bash
   cd infra
   docker compose ps
   ```
   All services should show "Up"
3. Wait 30-60 seconds and try again
4. Check API health: http://localhost:8000/health

### Problem: "Login failed" or "Invalid credentials"

**Solution:**
1. Verify you're using the correct username and password
2. Check that users were created successfully (see Step 2 in Initial Setup)
3. Try creating a new account via registration

### Problem: Microphone not working

**Solution:**
1. Check browser permissions:
   - Chrome: Click the lock icon in address bar → Site settings → Microphone → Allow
   - Firefox: Click the lock icon → Permissions → Microphone → Allow
2. Check system microphone settings
3. Try a different browser
4. Refresh the page and try again

### Problem: Audio upload fails

**Solution:**
1. Check MinIO is running:
   ```bash
   cd infra
   docker compose ps minio
   ```
2. Verify MinIO console is accessible: http://localhost:9001
3. Check worker logs:
   ```bash
   docker compose logs worker
   ```

### Problem: Results not appearing

**Solution:**
1. Wait 1-2 minutes (processing takes time)
2. Check worker logs for errors:
   ```bash
   cd infra
   docker compose logs -f worker
   ```
3. Refresh the results page
4. Check that all 3 parts were completed

### Problem: Frontend won't start

**Solution:**
1. Verify Node.js is installed: `node --version`
2. Check `.env.local` file exists in `web` directory
3. Try deleting `node_modules` and reinstalling:
   ```bash
   cd web
   rm -rf node_modules
   npm install
   ```

### Problem: Docker containers won't start

**Solution:**
1. Check Docker Desktop is running
2. Check ports are available:
   - 5432 (PostgreSQL)
   - 6379 (Redis)
   - 8000 (API)
   - 9000, 9001 (MinIO)
3. Try restarting Docker Desktop
4. Check Docker logs:
   ```bash
   cd infra
   docker compose logs
   ```

---

## Quick Reference

### Default Credentials

- **Admin**: `admin1` / `admin1`
- **Learner**: `learner1` / `learner1`

### Important URLs

- **Frontend**: http://localhost:3000
- **API Health**: http://localhost:8000/health
- **Django Admin**: http://localhost:8000/admin
- **MinIO Console**: http://localhost:9001
  - Username: `minioadmin`
  - Password: `minioadmin`

### Useful Commands

```bash
# Start services
cd infra
docker compose up -d

# Stop services
docker compose down

# View logs
docker compose logs -f api      # API logs
docker compose logs -f worker  # Worker logs

# Check status
docker compose ps

# Restart services
docker compose restart
```

---

## Next Steps

After completing your first test:

1. **Review Your Results**: Carefully read the feedback for each part
2. **Identify Weak Areas**: Note which criteria scored below 6.0
3. **Practice Regularly**: Take more tests to track improvement
4. **Focus on Feedback**: Work on the specific suggestions provided
5. **Monitor Progress**: Check your profile page to see improvement over time

---

## Support

If you encounter issues not covered in this guide:

1. Check the **Troubleshooting** section above
2. Review Docker logs for error messages
3. Verify all prerequisites are installed correctly
4. Contact the development team for assistance

---

## Tips for Best Results

1. **Speak Naturally**: Don't memorize answers - speak as you would in a real conversation
2. **Use Full Time**: Especially in Part 2, use the full 2 minutes
3. **Provide Details**: Give examples and reasons, not just yes/no answers
4. **Practice Regularly**: Take multiple tests to see improvement
5. **Review Feedback**: Pay attention to specific suggestions in your results
6. **Focus on Weak Areas**: If one criterion is consistently low, prioritize improving it

---

**Good luck with your IELTS Speaking practice! 🎤📚**

