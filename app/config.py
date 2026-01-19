"""
Configuration settings for ResumeGPT LaTeX Editor
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")

RESUME_DIR = BASE_DIR / "app" / "resume"
PROMPTS_DIR = BASE_DIR / "app" / "prompts"

# Resume paths
# Source: The stable base resume that GPT analyzes (og-version.tex)
# Output: Where the modified resume is written (resume.tex)
SOURCE_RESUME_PATH = RESUME_DIR / "og-version.tex"
OUTPUT_RESUME_PATH = RESUME_DIR / "resume.tex"
# Legacy - for backwards compatibility
DEFAULT_RESUME_PATH = SOURCE_RESUME_PATH

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # Default to gpt-4o-mini
OPENAI_TEMPERATURE = 0.2
# Single-pass approach: all analysis and rewrites in one call
max_completion_tokens = 10000

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 1.0

# Section markers
SECTION_MARKERS = {
    "summary": ("% === SUMMARY START ===", "% === SUMMARY END ==="),
    "skills": ("% === SKILLS START ===", "% === SKILLS END ==="),
    "experience": ("% === EXPERIENCE START ===", "% === EXPERIENCE END ==="),
    "projects": ("% === PROJECTS START ===", "% === PROJECTS END ==="),
}

# CORS origins for local development
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
