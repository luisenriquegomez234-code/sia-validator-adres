import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# File size limits
MAX_UPLOAD_SIZE = 900 * 1024 * 1024  # 900 MB
MAX_ZIP_SIZE = 1_000_000_000  # 1 GB

# Directories
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
CATALOGS_DIR = BASE_DIR.parent / "catalogs"

# Regex Patterns
REGEX_PHONE_CELULAR = r"^3\d{9}$"
REGEX_PHONE_FIJO = r"^60\d{8}$"
REGEX_ZIP_NAME = r"^\d{9,10}_\d{8}_\d+\.zip$"
REGEX_INTERNAL_FILE = r"^[A-Z]{3}_\d{9,10}_\d+\.(xml|json|pdf)$"

# Create directories if they don't exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
