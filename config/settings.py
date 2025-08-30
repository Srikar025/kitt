"""
Configuration settings for Kitchen Talk Recorder application.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).parent.parent

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.corpus.swecha.org")

# Application settings
APP_NAME = "Kitchen Talk Recorder"
APP_VERSION = "1.0.0"

# Audio settings
SAMPLE_RATE = 16000  # Standard sample rate for speech
CHUNK_SIZE = 1024 * 1024  # 1MB chunks for file upload
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB max file size

# Supported audio formats
SUPPORTED_AUDIO_FORMATS = ["wav", "mp3", "m4a", "flac", "webm"]

# Session timeout (in seconds)
SESSION_TIMEOUT = 3600  # 1 hour

# Debug mode
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# File storage
TEMP_DIR = BASE_DIR / "temp"
TEMP_DIR.mkdir(exist_ok=True)

# Default language
DEFAULT_LANGUAGE = "telugu"

# UI Configuration
PAGE_TITLE = "Kitchen Talk Recorder – Telugu"
PAGE_ICON = "🎙️"
LAYOUT = "centered"
