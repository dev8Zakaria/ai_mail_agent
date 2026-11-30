"""Chemins et paramètres. Les clés API sont lues uniquement ici, depuis .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / "data"
STORAGE = Path(os.getenv("AGENT_STORAGE", BACKEND / "storage"))
STORAGE.mkdir(parents=True, exist_ok=True)

load_dotenv(BACKEND.parent / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

MAX_EMAIL_CHARS = 8000
MAX_STEPS = 6      # appels LLM par email
MAX_SEARCHES = 3   # recherches dans le règlement par email
INTENTS = ["attestation", "notes", "absence", "inscription", "reclamation", "question"]
