
import os
from pathlib import Path

from dotenv import load_dotenv

# Locate the project root, regardless of the current terminal directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

# Load environment variables from the root .env file.
load_dotenv(ENV_FILE)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError(
        f"GROQ_API_KEY was not found. Check {ENV_FILE}"
    )
