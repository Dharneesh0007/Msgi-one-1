# MSGI One — Local Pitch Demo Runbook

**Environment**: Local Windows Development (`PostgreSQL 17.12` + FastAPI `uvicorn` + Expo Web + Live Gemini `gemini-3.1-flash-lite`)

---

## 1. Local Service URLs & Ports
- **PostgreSQL 17.12**: `127.0.0.1:5433` (Database: `msgi_phase16_test`)
- **FastAPI Backend & Swagger Docs**: `http://127.0.0.1:8000` (`http://127.0.0.1:8000/docs`, `http://127.0.0.1:8000/health`)
- **Expo Web Application**: `http://localhost:8081`
- **Local Supabase Studio / Mailpit**: Not available on this host (Docker and Supabase CLI are not installed).

---

## 2. Starting Local Services

### A. Start FastAPI Backend (with Live Gemini + PostgreSQL Checkpoints)
```powershell
cd services/api
$env:PATH = "C:\Users\kalyaanasundar.a\AppData\Local\PostgreSQL\17\pgsql\bin;$env:PATH"
$env:PSYCOPG_IMPL = "python"
# Load LOCAL_PG_PASSWORD from .env.local_pg and GEMINI_API_KEY from .env
$env:ENVIRONMENT = "development"
$env:DEBUG = "true"
$env:USE_IN_MEMORY_FALLBACK = "false"
$env:AI_PROVIDER = "gemini"
$env:GEMINI_MODEL = "gemini-3.1-flash-lite"
$env:LANGGRAPH_CHECKPOINT_MODE = "postgres"
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

### B. Start Expo Web Frontend (Local Demo Mode)
```powershell
cd apps/mobile
$env:EXPO_PUBLIC_SUPABASE_URL = "https://placeholder-project.supabase.co"
$env:EXPO_PUBLIC_SUPABASE_ANON_KEY = "placeholder-anon-key"
$env:EXPO_PUBLIC_API_URL = "http://127.0.0.1:8000"
npx expo start --web --port 8081
```

---

## 3. Live Pitch Demonstration Sequence
1. **Open Browser**: Navigate to `http://localhost:8081`.
2. **New User Registration**: Click **Create Account**, enter Full Name (e.g., `Maya Lin`), Email (`maya.lin@example.msgi.edu`), Password (`MsgiDemo2026!`), Confirm Password, select **Student**, and click **Create Account**.
3. **Dashboard & 12 Modules**: Explore Home, Network (Alumni, Global Connect, MentorMatch, Communities), Opportunities (CareerBridge, Events, Projects, Startups, Learning, Impact), and Profile.
4. **Live Gemini AI Command Centre**: Open the **AI** tab, ask *"Analyze my skill gap for AI Engineer and recommend learning courses"*, and observe the live `gemini-3.1-flash-lite` + LangGraph response and PostgreSQL checkpoint persistence.
5. **Session Persistence & Logout**: Refresh the browser to confirm the session restores automatically, then click **Sign Out** on the Profile tab.
6. **Returning User**: On the Login screen, sign back in with the registered account or use the Quick Synthetic Demo buttons (`Student`, `Alumni`, `Admin`).

---

## 4. Stopping Local Services
Press `Ctrl+C` in the Expo Web and Uvicorn terminals (do not stop PostgreSQL if you wish to keep local demo data persisted).
