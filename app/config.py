"""Centralized configuration for the app.
"""
from pathlib import Path
import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables from .env file if it exists
BASE_DIR = Path(__file__).resolve().parents[1]
dotenv_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=dotenv_path, override=True)

# API Configuration
SEARCH_API_PROVIDER = os.getenv("SEARCH_API_PROVIDER", "tavily").lower()  # Options: tavily, serpapi, brave
TAVILY_API_KEY: Optional[str] = None
SERPAPI_API_KEY: Optional[str] = None
BRAVE_API_KEY: Optional[str] = None
OPENAI_API_KEY: Optional[str] = None
DATABASE_URL: str
DEBUG_USE_MOCK_SEARCH: bool
DEBUG_USE_MOCK_LLM: bool
SEARCH_TIMEOUT = 30  # seconds
MAX_RESULTS = 3  # Default number of search results to return

def reload_config():
    """Reload environment variables from .env file."""
    global TAVILY_API_KEY, SERPAPI_API_KEY, BRAVE_API_KEY, OPENAI_API_KEY
    global DATABASE_URL, DEBUG_USE_MOCK_SEARCH, DEBUG_USE_MOCK_LLM, SEARCH_API_PROVIDER
    
    load_dotenv(dotenv_path=dotenv_path, override=True)
    
    # Load search API configuration based on provider
    SEARCH_API_PROVIDER = os.getenv("SEARCH_API_PROVIDER", "tavily").lower()
    
    # Load API keys
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")
    BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")
    
    # Validate required API keys
    if SEARCH_API_PROVIDER == "tavily" and not TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY environment variable is required when using Tavily")
    elif SEARCH_API_PROVIDER == "serpapi" and not SERPAPI_API_KEY:
        raise ValueError("SERPAPI_API_KEY environment variable is required when using SerpAPI")
    elif SEARCH_API_PROVIDER == "brave" and not BRAVE_API_KEY:
        raise ValueError("BRAVE_API_KEY environment variable is required when using Brave Search")
    
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    if not OPENAI_API_KEY:
        print("Warning: OPENAI_API_KEY environment variable is not set")
    
    # Database and debug settings
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'reports.db'}")
    DEBUG_USE_MOCK_SEARCH = os.getenv("DEBUG_USE_MOCK_SEARCH", "0").lower() in ("1", "true")
    DEBUG_USE_MOCK_LLM = os.getenv("DEBUG_USE_MOCK_LLM", "0").lower() in ("1", "true")

# Initial load of configuration
reload_config()

__all__ = [
    "SEARCH_API_PROVIDER",
    "TAVILY_API_KEY",
    "SERPAPI_API_KEY",
    "BRAVE_API_KEY",
    "OPENAI_API_KEY",
    "DATABASE_URL",
    "DEBUG_USE_MOCK_SEARCH",
    "DEBUG_USE_MOCK_LLM",
    "SEARCH_TIMEOUT",
    "MAX_RESULTS",
    "reload_config"
]
