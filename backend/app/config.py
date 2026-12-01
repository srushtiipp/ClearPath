"""Central settings. Values come from environment variables / backend/.env."""
import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")

DATA_DIR = Path(os.getenv("CLEARPATH_DATA_DIR", ROOT_DIR / "data"))
DB_PATH = os.getenv("CLEARPATH_DB", str(BACKEND_DIR / "data" / "clearpath.db"))
UPLOADS_DIR = Path(os.getenv("CLEARPATH_UPLOADS_DIR", BACKEND_DIR / "data" / "uploads"))
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
# Production mode ignores rules not yet verified by a person against an official source.
STRICT_VERIFIED = os.getenv("CLEARPATH_STRICT_VERIFIED", "false").lower() == "true"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "60"))
