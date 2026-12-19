"""API QA isolée sur loopback ; vraie PostgreSQL/Redis/Qdrant, Gemini simulé explicitement."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from multiagent_qa_provider import install

install()
import uvicorn
from app.main import app

uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")
