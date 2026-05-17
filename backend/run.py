# backend/run.py
import uvicorn
import sys
import os

# Force the current directory into the python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    # Start uvicorn pointing to the app
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)