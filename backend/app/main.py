# backend/app/main.py
import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Add parent directory to path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Safety Imports
try:
    from app.api.v1.router import api_router
    from app.tasks.scheduler import start_scheduler
    IMPORT_SUCCESS = True
except ImportError as e:
    print(f"IMPORT ERROR: {e}")
    IMPORT_SUCCESS = False

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("SYSTEM: Booting Urban Air Quality Platform...")
    if IMPORT_SUCCESS:
        try:
            start_scheduler()
            print("SYSTEM: Scheduler Started Successfully.")
        except Exception as e:
            print(f"SYSTEM: Scheduler failed: {e}")
    yield

app = FastAPI(title="AI Urban Air Quality Platform", lifespan=lifespan)

# --- THE FIX: CORS MIDDLEWARE ---
# This allows your React Frontend to talk to this FastAPI Backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"], # Allows GET, POST, etc.
    allow_headers=["*"], # Allows all headers
)

@app.get("/")
async def root():
    return {"status": "online", "imports_resolved": IMPORT_SUCCESS}

if IMPORT_SUCCESS:
    app.include_router(api_router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    # Use 127.0.0.1 specifically to match the frontend client config
    uvicorn.run(app, host="127.0.0.1", port=8000)