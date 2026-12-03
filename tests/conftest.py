"""Ensure services/api is on sys.path when running root tests."""
import sys
from pathlib import Path

API_DIR = str(Path(__file__).resolve().parent.parent / "services" / "api")
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)
