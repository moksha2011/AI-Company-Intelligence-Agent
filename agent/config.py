"""Settings, read from environment variables or a .env file."""
import os

from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
# Thinking depth: low, medium or high. Set to empty for models without this option.
EFFORT = os.getenv("CLAUDE_EFFORT", "medium")
MAX_SEARCHES = int(os.getenv("MAX_SEARCHES", "6"))
MAX_TOKENS = 16000
MAX_CONTINUATIONS = 5


def demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "").lower() in ("1", "true", "yes")
