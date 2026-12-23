from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]


def load_env():
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()


def generation_status():
    return {
        "available": bool(os.getenv("GROQ_API_KEY") and os.getenv("GROQ_MODEL")),
        "model": os.getenv("GROQ_MODEL", ""),
    }
