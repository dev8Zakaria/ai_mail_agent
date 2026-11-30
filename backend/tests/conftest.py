"""Stockage temporaire et aucune clé : les tests n'utilisent ni quota ni données réelles."""
import os
import tempfile

os.environ["AGENT_STORAGE"] = tempfile.mkdtemp()
os.environ["GOOGLE_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
