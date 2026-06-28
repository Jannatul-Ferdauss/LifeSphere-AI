# LifeSphere AI — Complete Backend Build Guide
## From Zero to Deployed in 5–6 Hours

---

## Before You Start — Prerequisites (Do These NOW)

Open **4 browser tabs** before touching any code:

1. **Google AI Studio** → https://aistudio.google.com/app/apikey  
   Create a Gemini API key. Copy it. Keep tab open.

2. **Firebase Console** → https://console.firebase.google.com  
   Create a project (or use existing). Enable Firestore + Authentication.

3. **Google Cloud Console** → https://console.cloud.google.com  
   Make sure billing is enabled on the same project.

4. **This guide** — keep it open.

---

## PHASE 1: Local Setup (45 minutes)

### Step 1.1 — Create Project Structure

```bash
# Create your project folder
mkdir lifesphere-ai && cd lifesphere-ai
mkdir backend && cd backend

# Create a Python virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate        # Mac/Linux
# or: venv\Scripts\activate     # Windows
```

### Step 1.2 — Install Dependencies

```bash
# Install all Python packages
pip install fastapi uvicorn[standard] pydantic pydantic-settings \
    google-generativeai google-cloud-firestore python-dotenv httpx \
    python-multipart pytest

# Verify FastAPI installed
python -c "import fastapi; print('FastAPI:', fastapi.__version__)"
python -c "import google.generativeai; print('Gemini SDK: OK')"
```

### Step 1.3 — Create Folder Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app entry point
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # All env var settings
│   │   └── exceptions.py        # Custom exceptions
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py           # All Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── gemini_service.py    # Gemini API client
│   │   ├── firestore_service.py # Firestore operations
│   │   └── orchestrator.py     # Agent coordinator
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── context_analyzer.py  # Agent 1
│   │   ├── planner.py          # Agent 2
│   │   ├── wellness_advisor.py  # Agent 3
│   │   └── moderator.py        # Agent 4
│   └── routes/
│       ├── __init__.py
│       ├── analyze.py           # POST /api/analyze
│       ├── history.py           # GET /api/history
│       └── health.py            # GET /health
├── tests/
│   ├── __init__.py
│   └── test_backend.py
├── requirements.txt
├── Dockerfile
├── deploy.sh
├── .env.example
└── .gitignore
```

**Create the directories:**
```bash
mkdir -p app/{agents,services,models,routes,core} tests
```

### Step 1.4 — Create .env File

```bash
cp .env.example .env
```

Now edit `.env` and fill in:
```
GEMINI_API_KEY=AIza...your_key_here...
FIREBASE_PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=./firebase-service-account.json
ENVIRONMENT=development
```

### Step 1.5 — Get Firebase Service Account Key

1. Firebase Console → Project Settings (gear icon)
2. Click "Service Accounts" tab
3. Click "Generate New Private Key"
4. Save the downloaded JSON file as `firebase-service-account.json` in your `backend/` folder
5. **Add to .gitignore** — NEVER commit this file

---

## PHASE 2: Write the Code (60 minutes)

All files are already provided in the project. Copy them in this order:

### Order of files to create:

| # | File | What it does |
|---|------|-------------|
| 1 | `app/core/config.py` | Loads env vars — must exist before anything else |
| 2 | `app/core/exceptions.py` | Custom errors |
| 3 | `app/models/schemas.py` | All data types (Pydantic) |
| 4 | `app/services/gemini_service.py` | Gemini client |
| 5 | `app/services/firestore_service.py` | Database operations |
| 6 | `app/agents/context_analyzer.py` | Agent 1 |
| 7 | `app/agents/planner.py` | Agent 2 |
| 8 | `app/agents/wellness_advisor.py` | Agent 3 |
| 9 | `app/agents/moderator.py` | Agent 4 |
| 10 | `app/services/orchestrator.py` | Coordinates all 4 agents |
| 11 | `app/routes/health.py` | Health check |
| 12 | `app/routes/analyze.py` | Main API endpoint |
| 13 | `app/routes/history.py` | History endpoints |
| 14 | `app/main.py` | FastAPI app entry |

**Create all `__init__.py` files** in every folder:
```bash
touch app/__init__.py app/core/__init__.py app/models/__init__.py \
      app/services/__init__.py app/agents/__init__.py app/routes/__init__.py \
      tests/__init__.py
```

---

## PHASE 3: Test Locally (45 minutes)

### Step 3.1 — Start the Server

```bash
# Make sure venv is active and you're in backend/
uvicorn app.main:app --reload --port 8000
```

You should see:
```
INFO:     LifeSphere AI backend starting up...
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Step 3.2 — Test the Health Check

```bash
curl http://localhost:8000/health
```

Expected:
```json
{"status": "healthy", "timestamp": "...", "gemini_model": "gemini-1.5-flash"}
```

### Step 3.3 — Open the Interactive Docs

Go to: **http://localhost:8000/docs**

This is FastAPI's auto-generated Swagger UI. You can test every endpoint here.

### Step 3.4 — Test the Main Endpoint

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "I have my exam tomorrow, I have not studied at all, I am really stressed and don not know where to start.",
    "user_id": "test-user-001"
  }'
```

**Expected behavior:**
- Should take 15–30 seconds (4 Gemini API calls)
- Returns JSON with `context`, `plan`, `wellness`, `final` keys
- Check terminal for agent progress logs

### Step 3.5 — Run Tests

```bash
pytest tests/ -v
```

All tests should pass. If any fail, check the error carefully — most will be import errors from missing `__init__.py` files.

### Step 3.6 — Common Issues & Fixes

**Problem:** `GEMINI_API_KEY is not set`  
**Fix:** Make sure `.env` exists and `GEMINI_API_KEY` is filled in. Check `python-dotenv` is installed.

**Problem:** `ModuleNotFoundError: No module named 'app'`  
**Fix:** Run uvicorn from the `backend/` directory, not from inside `app/`.

**Problem:** `google.api_core.exceptions.PermissionDenied` (Firestore)  
**Fix:** Check `GOOGLE_APPLICATION_CREDENTIALS` path is correct and the file exists.

**Problem:** Gemini returns a response but JSON parsing fails  
**Fix:** The `_parse_json_response` method in `gemini_service.py` handles markdown-wrapped JSON. Check if Gemini output starts with ` ```json `.

**Problem:** CORS error from frontend  
**Fix:** Add `http://localhost:5173` to `ALLOWED_ORIGINS` in `config.py`.

---

## PHASE 4: Extra Features (45 minutes — builds during free time)

These are quick wins that significantly improve the demo:

### Extra Feature 1: Rate Limit Header (10 min)

Add to `app/routes/analyze.py` — tells frontend how many requests remain:
```python
from fastapi import Response

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest, response: Response):
    result = orchestrator.run(...)
    response.headers["X-Processing-Time"] = str(result.processing_time_seconds)
    return result
```

### Extra Feature 2: Anonymous Mode (15 min)

Already supported — just pass `user_id=null` in the request. Firestore save is skipped for anonymous users but analysis still works. Frontend can detect this and prompt login after seeing results.

### Extra Feature 3: Prompt Templates Endpoint (20 min)

Add `GET /api/templates` that returns example prompts. Helps users who don't know what to type:

```python
@router.get("/templates")
async def get_templates():
    return {
        "templates": [
            {
                "category": "Academic",
                "icon": "📚",
                "prompt": "I have my exam tomorrow, I haven't studied, I'm stressed and don't know where to start.",
            },
            {
                "category": "Career",
                "icon": "💼",
                "prompt": "I just got laid off unexpectedly. I have 3 months of savings. I don't know what to do next.",
            },
            {
                "category": "Health",
                "icon": "🏃",
                "prompt": "I've been trying to get fit for 2 years but keep failing. I'm overweight and lack motivation.",
            },
            {
                "category": "Relationships",
                "icon": "💬",
                "prompt": "I had a big fight with my best friend and haven't spoken in 2 weeks. I miss them but don't know how to fix it.",
            },
            {
                "category": "Finance",
                "icon": "💰",
                "prompt": "I have $10,000 in credit card debt, earning minimum wage, and no savings. I feel hopeless about money.",
            },
        ]
    }
```

---

## PHASE 5: Firebase Firestore Setup (20 minutes)

### Step 5.1 — Create Firestore Database

1. Firebase Console → Your Project → Firestore Database
2. Click "Create Database"
3. Choose "Start in production mode"
4. Select a region close to you (e.g., `us-central`)

### Step 5.2 — Set Firestore Security Rules

Go to Firestore → Rules tab → paste these rules:

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    
    // analyses collection — readable only by the session owner
    match /analyses/{sessionId} {
      allow read: if request.auth != null && 
                     resource.data.user_id == request.auth.uid;
      allow write: if false; // Only backend writes (service account)
    }
    
    // user history — readable only by the user themselves
    match /users/{userId}/history/{sessionId} {
      allow read: if request.auth != null && 
                     request.auth.uid == userId;
      allow write: if false;
    }
  }
}
```

Click "Publish".

### Step 5.3 — Create Firestore Indexes

For the history query (order by timestamp + filter by user), add a composite index:

Firebase Console → Firestore → Indexes → Create Index:
- Collection: `users/{userId}/history`
- Fields: `created_at` (Descending)

---

## PHASE 6: Deploy to Cloud Run (60 minutes)

### Step 6.1 — Install Google Cloud CLI

```bash
# Mac
brew install google-cloud-sdk

# Or download from:
# https://cloud.google.com/sdk/docs/install
```

```bash
# Authenticate
gcloud auth login

# Set your project
gcloud config set project YOUR_PROJECT_ID

# Enable required APIs
gcloud services enable run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    containerregistry.googleapis.com
```

### Step 6.2 — Store Secrets in Secret Manager

**Never put API keys in environment variables on Cloud Run directly.**  
Use Secret Manager (it's free for small usage):

```bash
# Create secrets
echo -n "YOUR_GEMINI_API_KEY" | gcloud secrets create lifesphere-gemini-key \
    --data-file=- \
    --project=YOUR_PROJECT_ID

echo -n "YOUR_FIREBASE_PROJECT_ID" | gcloud secrets create lifesphere-firebase-project \
    --data-file=- \
    --project=YOUR_PROJECT_ID
```

### Step 6.3 — Build and Deploy

```bash
# Make sure you're in backend/
chmod +x deploy.sh

# Edit deploy.sh — fill in PROJECT_ID
nano deploy.sh

# Run deployment
./deploy.sh
```

**What happens:**
1. `gcloud builds submit` — uploads your code and builds the Docker image in the cloud (no local Docker needed)
2. `gcloud run deploy` — deploys the image to Cloud Run with the specified config
3. You get a live HTTPS URL at the end

### Step 6.4 — Verify Deployment

```bash
# Get your Cloud Run URL
gcloud run services describe lifesphere-ai-backend \
    --region us-central1 \
    --format 'value(status.url)'

# Test the deployed API
curl https://YOUR_CLOUD_RUN_URL/health
```

### Step 6.5 — Update CORS for Production

After deployment, update `ALLOWED_ORIGINS` in `config.py` to include your Cloud Run URL and Firebase Hosting URL:

```python
ALLOWED_ORIGINS: List[str] = [
    "http://localhost:5173",
    "https://lifesphere-ai.web.app",          # Firebase Hosting
    "https://lifesphere-ai-xxxx.run.app",     # Cloud Run (if needed)
]
```

Then redeploy.

---

## PHASE 7: Final Verification Checklist

Before submitting the hackathon project, verify:

### Backend Checklist:
- [ ] `GET /health` returns 200 from Cloud Run URL
- [ ] `POST /api/analyze` returns full 4-agent response (test with curl)
- [ ] All 4 agents log completion in Cloud Run logs
- [ ] Firestore shows documents appearing after each analysis
- [ ] History endpoint returns results for a user with past sessions
- [ ] Response time is under 60 seconds (usually 15–30s)

### Cloud Run Console Checks:
- [ ] Service shows "Running" status (green)
- [ ] No errors in Logs tab
- [ ] Memory usage under 256Mi (well within 512Mi limit)
- [ ] Request count shows in Metrics

### Firestore Console Checks:
- [ ] `analyses` collection has documents
- [ ] `users/{uid}/history` sub-collection has documents
- [ ] Each document has all expected fields

---

## Hour-by-Hour Schedule

| Hour | What to Do |
|------|-----------|
| **Hour 1** | Phase 1 (setup) + create all files in order |
| **Hour 2** | Phase 2 (remaining files) + Phase 3 step 3.1–3.3 |
| **Hour 3** | Phase 3 step 3.4–3.6 (test + fix bugs) |
| **Hour 4** | Phase 4 (extra features) + Phase 5 (Firestore setup) |
| **Hour 5** | Phase 6 (Cloud Run deployment) |
| **Hour 5.5** | Phase 7 (verification + bug fixes) |
| **Hour 6** | Buffer — fix any deployment issues, polish code, write README |

---

## Architecture Summary (for your submission)

```
User Prompt
     │
     ▼
POST /api/analyze (FastAPI on Cloud Run)
     │
     ▼
Orchestrator (app/services/orchestrator.py)
     │
     ├──▶ Agent 1: Context Analyzer ──▶ Gemini 1.5 Flash
     │         ↓ ContextAnalysis JSON
     │
     ├──▶ Agent 2: Planner ──────────▶ Gemini 1.5 Flash
     │         ↓ ActionPlan JSON
     │
     ├──▶ Agent 3: Wellness Advisor ─▶ Gemini 1.5 Flash
     │         ↓ WellnessReport JSON
     │
     └──▶ Agent 4: Moderator ────────▶ Gemini 1.5 Flash
               ↓ FinalResponse JSON
               │
               ▼
         Firestore Save
               │
               ▼
     AnalyzeResponse → Frontend
```

**Services used (for "Best App on Google Cloud" submission):**
- Google Cloud Run (backend hosting)
- Google Cloud Build (container builds)
- Google Secret Manager (API key storage)
- Firebase Firestore (database)
- Firebase Authentication (user auth — frontend)
- Firebase Hosting (frontend hosting)
- Gemini API (all 4 agents)
