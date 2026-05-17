# AI-Powered Urban Air Quality Intelligence Platform
### Government Decision Support System — Bengaluru

---

## Project Overview

A full-stack geospatial platform for real-time AQI monitoring of Bengaluru wards.  
Built with FastAPI + PostGIS (backend) and React + Leaflet (frontend).

| Layer     | Technology                                          |
|-----------|-----------------------------------------------------|
| Backend   | FastAPI · SQLAlchemy · GeoAlchemy2 · Alembic        |
| Database  | PostgreSQL 15 + PostGIS 3.3 (Docker)                |
| ML        | XGBoost · scikit-learn · Pandas                     |
| AI Chat   | OpenAI GPT-4o (optional) · Rule-Based fallback      |
| Frontend  | React 18 · Vite 8 · TailwindCSS 3 · Leaflet         |
| Scheduler | APScheduler (hourly live data fetch)                |

---

## Folder Structure

```
aqi-intelligence-platform/
├── docker-compose.yml            ← PostGIS + pgAdmin containers
├── db/
│   └── init.sql                  ← Enables PostGIS extension on first boot
├── backend/
│   ├── .env                      ← Environment variables (DB credentials, API keys)
│   ├── alembic.ini               ← Alembic migration config
│   ├── requirements.txt          ← Python dependencies
│   ├── run.py                    ← Entry point (uvicorn server)
│   ├── alembic/
│   │   ├── env.py                ← Migration environment (PostGIS-aware)
│   │   └── versions/             ← Migration scripts
│   ├── app/
│   │   ├── main.py               ← FastAPI app + CORS + lifespan
│   │   ├── api/v1/
│   │   │   ├── router.py         ← Route aggregator
│   │   │   └── endpoints/
│   │   │       ├── geo.py        ← /geo/wards, /geo/sensors
│   │   │       ├── hotspots.py   ← /hotspots/detect, /hotspots/latest
│   │   │       ├── forecasts.py  ← /forecasts/sensor/{id}
│   │   │       ├── exposure.py   ← /exposure/summary
│   │   │       └── advisory.py   ← /advisory/ask
│   │   ├── core/
│   │   │   ├── database.py       ← SQLAlchemy engine + session
│   │   │   ├── cpcb_aqi.py       ← CPCB AQI breakpoint calculator
│   │   │   └── audit.py          ← Audit log helper
│   │   ├── models/
│   │   │   └── domain.py         ← All SQLAlchemy models
│   │   ├── schemas/              ← Pydantic request/response schemas
│   │   ├── services/             ← Business logic layer
│   │   ├── ml/
│   │   │   ├── forecaster.py     ← XGBoost + mock fallback
│   │   │   └── models/           ← Trained model files (.json)
│   │   ├── rag/
│   │   │   └── advisory_service.py ← AI advisory engine
│   │   └── tasks/
│   │       └── scheduler.py      ← APScheduler background pipeline
│   └── scripts/
│       ├── seed_bengaluru.py     ← Populate sensors + wards
│       └── fetch_history.py      ← Generate 24h historical data
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    ├── postcss.config.js         ← Required for Tailwind
    ├── index.html
    └── src/
        ├── App.jsx               ← Root dashboard layout
        ├── main.jsx              ← React entry point
        ├── index.css             ← Tailwind directives
        ├── api/client.js         ← Axios base client
        ├── components/
        │   ├── AQIMap.jsx        ← Leaflet map + ward polygons
        │   ├── AdvisoryChat.jsx  ← AI chatbot panel
        │   ├── ForecastChart.jsx ← Recharts 24h forecast
        │   ├── Header.jsx        ← Top navigation bar
        │   ├── Sidebar.jsx       ← Left navigation
        │   └── StatsPanel.jsx    ← KPI stat cards
        └── utils/aqiColors.js    ← CPCB colour mapping
```

---

## Prerequisites

| Tool           | Version  | Download                              |
|----------------|----------|---------------------------------------|
| Python         | 3.10+    | https://python.org                    |
| Node.js        | 18+      | https://nodejs.org                    |
| Docker Desktop | Latest   | https://docker.com/products/docker-desktop |
| Git            | Any      | https://git-scm.com                   |

---

## Environment Setup

### 1. `.env` File (already present at `backend/.env`)

```env
POSTGRES_USER=aqi_admin
POSTGRES_PASSWORD=secure_aqi_pass_2026
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=aqi_intelligence_db

# Optional — enables AI chatbot (without this, rule-based fallback is used)
OPENAI_API_KEY=sk-...your-key...
```

> **Important:** `POSTGRES_HOST=localhost` is correct for running the backend  
> natively on Windows. Docker exposes PostgreSQL on `localhost:5432`.

---

## Startup Sequence (Execute in This Exact Order)

### STEP 1 — Start Docker Database

```bash
# From the project root (where docker-compose.yml lives):
docker-compose up -d

# Verify containers are healthy:
docker ps
```

Expected output: two containers running — `aqi_postgis_db` (healthy) and `aqi_pgadmin`.

Wait ~10 seconds for PostgreSQL to initialise.

---

### STEP 2 — Python Virtual Environment + Dependencies

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Windows CMD)
.\venv\Scripts\activate.bat

# Install all dependencies
pip install -r requirements.txt
```

> **Note on heavy optional deps:** `faiss-cpu` and `sentence-transformers` can take  
> 3–5 minutes to install. The app works fully without them (falls back to rule-based advisory).  
> If you want to skip them:  
> `pip install fastapi uvicorn[standard] sqlalchemy psycopg2-binary geoalchemy2 alembic pydantic pydantic-settings python-dotenv httpx pandas numpy scikit-learn xgboost shapely geojson apscheduler`

---

### STEP 3 — Run Database Migrations

```bash
# Still inside backend/ with venv activated:
alembic upgrade head
```

Expected output:
```
INFO  [alembic.runtime.migration] Running upgrade  -> e5c7cf1f9948, Initial Schema Deployment
```

---

### STEP 4 — Seed Bengaluru Data

```bash
python scripts/seed_bengaluru.py
```

Expected output:
```
=== Bengaluru Seed Script ===
Cleaning dependent data first...
Seeding 5 sensors...
Seeding 5 wards...
✓ Database seeding complete!
```

---

### STEP 5 — Ingest Historical Data (Optional but Recommended)

```bash
python scripts/fetch_history.py
```

This creates 120 AQI readings (5 sensors × 24 hours) which powers the forecast chart.

---

### STEP 6 — Start Backend Server

```bash
python run.py
```

Backend runs at: **http://127.0.0.1:8000**  
Swagger UI at:  **http://127.0.0.1:8000/docs**  

Expected output:
```
SYSTEM: Booting Urban Air Quality Platform...
SYSTEM: Scheduler Started Successfully.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

---

### STEP 7 — Start Frontend

Open a **new terminal**:

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

Frontend runs at: **http://localhost:3000**

---

## API Reference

| Method | Endpoint                     | Description                            |
|--------|------------------------------|----------------------------------------|
| GET    | `/api/v1/geo/wards`          | Ward polygons + interpolated AQI       |
| GET    | `/api/v1/geo/sensors`        | Sensor locations + latest AQI          |
| GET    | `/api/v1/hotspots/latest`    | Latest DBSCAN pollution hotspots       |
| POST   | `/api/v1/hotspots/detect`    | Trigger hotspot detection              |
| GET    | `/api/v1/exposure/summary`   | Population exposure breakdown          |
| GET    | `/api/v1/forecasts/sensor/1` | 24-hour AQI forecast for sensor 1      |
| POST   | `/api/v1/advisory/ask`       | AI chatbot query                       |

Full interactive docs: http://127.0.0.1:8000/docs

---

## pgAdmin Database Browser

URL:      http://localhost:5050  
Email:    admin@aqi.com  
Password: admin  

Add a new server:
- Host: `aqi_postgis_db`  (Docker network hostname)  
- Port: `5432`  
- Database: `aqi_intelligence_db`  
- Username: `aqi_admin`  
- Password: `secure_aqi_pass_2026`

---

## Docker Commands Reference

```bash
# Start containers
docker-compose up -d

# Stop containers (keeps data)
docker-compose stop

# Stop and destroy data volumes (clean slate)
docker-compose down -v

# View PostgreSQL logs
docker logs aqi_postgis_db

# Connect to DB directly
docker exec -it aqi_postgis_db psql -U aqi_admin -d aqi_intelligence_db
```

---

## Troubleshooting Guide

### ❌ `psycopg2.OperationalError: could not connect to server`

**Cause:** PostgreSQL container not running or not healthy yet.  
**Fix:**
```bash
docker ps                    # check container status
docker-compose up -d         # start if stopped
docker logs aqi_postgis_db   # check for errors
```
Wait 15 seconds after starting before running migrations.

---

### ❌ `ModuleNotFoundError: No module named 'app'`

**Cause:** Running Python from wrong directory or venv not activated.  
**Fix:**
```bash
cd backend                           # must be in backend/
.\venv\Scripts\Activate.ps1          # activate venv
python run.py                        # start from backend/
```

For Alembic migrations:
```bash
cd backend
.\venv\Scripts\Activate.ps1
alembic upgrade head                 # must run from backend/
```

---

### ❌ `alembic.util.exc.CommandError: Can't locate revision`

**Cause:** Migration already applied to database.  
**Fix:**
```bash
alembic current      # check current migration
alembic upgrade head # apply any pending migrations
```

---

### ❌ Frontend shows "Backend connection lost"

**Causes and fixes:**
1. Backend not running → `python run.py` in `backend/`
2. CORS issue → verify backend CORS allows `http://localhost:3000`
3. Wrong port → backend must be on `8000`, frontend on `3000`

---

### ❌ Map doesn't render (blank white box)

**Cause:** Leaflet CSS not loaded.  
**Fix:** Ensure `index.css` has `@tailwind` directives and the map container has explicit height.  
The `AQIMap.jsx` uses `h-full w-full` — the parent container sets `h-[600px]`.

---

### ❌ Ward map shows grey (No Data)

**Cause:** No AQI readings in database.  
**Fix:**
```bash
# Run the history script to populate data
cd backend
python scripts/fetch_history.py
```
Then click **SYNC REAL-TIME** on the dashboard.

---

### ❌ `npm error: Cannot find module 'tailwindcss'`

**Cause:** `tailwindcss` not installed.  
**Fix:**
```bash
cd frontend
npm install
```

---

### ❌ AI chat responds "Sorry, the AI engine is offline"

**Cause:** Network error to backend or backend not running.  
This is NOT an OpenAI key issue — the fallback always returns a rule-based response.  
**Fix:** Ensure backend is running at `http://127.0.0.1:8000`.

---

### ❌ PowerShell `Activate.ps1` blocked

**Cause:** Windows execution policy.  
**Fix:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## VS Code Recommended Workspace Setup

1. Open the project root folder in VS Code.
2. Install extensions:
   - **Python** (Microsoft)
   - **ESLint** (Microsoft)
   - **Tailwind CSS IntelliSense**
   - **Docker** (Microsoft)

3. Set Python interpreter to `backend/venv/Scripts/python.exe` (Windows).

4. Open integrated terminals:
   - Terminal 1: Docker + Backend
   - Terminal 2: Frontend

---

## Architecture Notes

- **AQI Interpolation:** Nearest-sensor assignment for ward polygons using `ST_Distance` in PostGIS.
- **Hotspot Detection:** DBSCAN clustering (`sklearn`) on high-AQI sensor coordinates.
- **Forecasting:** XGBoost model (if trained file exists) → statistical mock fallback.
- **Advisory AI:** OpenAI GPT-4o (if API key provided) → CPCB rule-based fallback.
- **Scheduler:** APScheduler fires `run_realtime_pipeline()` every hour to fetch live data.

---

## Data Sources

| Source     | Usage                        | API Key Required |
|------------|------------------------------|------------------|
| OpenAQ v3  | Live PM2.5 sensor readings   | Recommended      |
| Open-Meteo | Weather data (temp/humidity) | No               |
| OpenAI     | AI advisory chatbot          | Optional         |

Add keys to `backend/.env`:
```env
OPENAQ_API_KEY=your_openaq_key
OPENAI_API_KEY=sk-your_openai_key
```
