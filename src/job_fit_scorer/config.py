""" Model defaults and configurations """

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv() #--to load the selected environment

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_RESUME_PATH = ROOT_DIR / "data" / "default_resume.md"

STRONG_FIT_THRESHOLD = 75
BORDERLINE_FIT_THRESHOLD = 60


def get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val.strip()
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") | get_secret("GEMINI_API_KEY", "")
VISION_MODEL = os.getenv("GEMINI_VISION_MODEL", "gemini-3.5-flash-lite") | get_secret("GEMINI_VISION_MODEL", "gemini-3.5-flash-lite")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434") | get_secret("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "gemma4") | get_secret("OLLAMA_VISION_MODEL", "qwen3-vl:8b")