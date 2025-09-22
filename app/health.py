"""
Health check endpoints for the AI Agent application.

This module provides endpoints to check the health status of the application
and its dependencies.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
import logging
import os
import sys
import time
from datetime import datetime

from .config import (
    SEARCH_API_PROVIDER,
    TAVILY_API_KEY,
    SERPAPI_API_KEY,
    BRAVE_API_KEY,
    OPENAI_API_KEY,
    DATABASE_URL,
    DEBUG_USE_MOCK_SEARCH,
    DEBUG_USE_MOCK_LLM,
)
from .db import get_db_session, Report

logger = logging.getLogger("ai_agent_intern.health")

router = APIRouter()


def check_database() -> Dict[str, Any]:
    """Check if the database is accessible."""
    start_time = time.time()
    try:
        # Try to execute a simple query
        db = next(get_db_session())
        report_count = db.query(Report).count()
        return {
            "status": "healthy",
            "details": {
                "report_count": report_count,
                "connection_string": DATABASE_URL.split("@")[-1] if "@" in DATABASE_URL else DATABASE_URL,
            },
            "duration_ms": int((time.time() - start_time) * 1000),
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "details": {
                "connection_string": DATABASE_URL.split("@")[-1] if "@" in DATABASE_URL else DATABASE_URL,
            },
            "duration_ms": int((time.time() - start_time) * 1000),
        }


def check_search_provider() -> Dict[str, Any]:
    """Check if the search provider is configured correctly."""
    start_time = time.time()
    
    if DEBUG_USE_MOCK_SEARCH:
        return {
            "status": "healthy",
            "provider": "mock",
            "details": "Using mock search provider for testing",
            "duration_ms": int((time.time() - start_time) * 1000),
        }
    
    provider = SEARCH_API_PROVIDER.lower()
    api_key = None
    
    if provider == "tavily":
        api_key = TAVILY_API_KEY
    elif provider == "serpapi":
        api_key = SERPAPI_API_KEY
    elif provider == "brave":
        api_key = BRAVE_API_KEY
    
    if not api_key or api_key.startswith("your_"):
        return {
            "status": "unhealthy",
            "provider": provider,
            "error": f"Missing or invalid API key for {provider}",
            "duration_ms": int((time.time() - start_time) * 1000),
        }
    
    return {
        "status": "healthy",
        "provider": provider,
        "details": f"Using {provider} search provider",
        "duration_ms": int((time.time() - start_time) * 1000),
    }


def check_openai() -> Dict[str, Any]:
    """Check if OpenAI API is configured correctly."""
    start_time = time.time()
    
    if DEBUG_USE_MOCK_LLM:
        return {
            "status": "healthy",
            "provider": "mock",
            "details": "Using mock LLM for testing",
            "duration_ms": int((time.time() - start_time) * 1000),
        }
    
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your_"):
        return {
            "status": "unhealthy",
            "provider": "openai",
            "error": "Missing or invalid OpenAI API key",
            "duration_ms": int((time.time() - start_time) * 1000),
        }
    
    return {
        "status": "healthy",
        "provider": "openai",
        "details": "OpenAI API key is configured",
        "duration_ms": int((time.time() - start_time) * 1000),
    }


def get_system_info() -> Dict[str, Any]:
    """Get system information."""
    import platform
    import psutil
    
    return {
        "python_version": platform.python_version(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": psutil.cpu_count(),
        "memory_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 1),
        "memory_available_gb": round(psutil.virtual_memory().available / (1024 ** 3), 1),
        "disk_usage": {
            "total_gb": round(psutil.disk_usage("/").total / (1024 ** 3), 1),
            "used_gb": round(psutil.disk_usage("/").used / (1024 ** 3), 1),
            "free_gb": round(psutil.disk_usage("/").free / (1024 ** 3), 1),
            "percent": psutil.disk_usage("/").percent,
        },
        "process": {
            "pid": os.getpid(),
            "name": psutil.Process().name(),
            "status": psutil.Process().status(),
            "cpu_percent": psutil.Process().cpu_percent(interval=0.1),
            "memory_percent": psutil.Process().memory_percent(),
            "create_time": datetime.fromtimestamp(psutil.Process().create_time()).isoformat(),
        },
    }


@router.get("/health", tags=["health"])
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Dict containing the health status of the application and its dependencies.
    """
    start_time = time.time()
    
    # Run all health checks in parallel
    db_status = check_database()
    search_status = check_search_provider()
    openai_status = check_openai()
    
    # Determine overall status
    all_healthy = all([
        db_status["status"] == "healthy",
        search_status["status"] == "healthy",
        openai_status["status"] == "healthy",
    ])
    
    status_code = 200 if all_healthy else 503
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "version": os.getenv("APP_VERSION", "dev"),
        "environment": os.getenv("ENVIRONMENT", "development"),
        "checks": {
            "database": db_status,
            "search_provider": search_status,
            "openai": openai_status,
        },
        "system": get_system_info(),
        "duration_ms": int((time.time() - start_time) * 1000),
    }


@router.get("/health/ready", tags=["health"])
async def readiness_probe() -> Dict[str, Any]:
    """
    Readiness probe for Kubernetes.
    
    Returns:
        Dict with a simple status message.
    """
    return {"status": "ready"}


@router.get("/health/live", tags=["health"])
async def liveness_probe() -> Dict[str, Any]:
    """
    Liveness probe for Kubernetes.
    
    Returns:
        Dict with a simple status message.
    """
    return {"status": "alive"}


@router.get("/health/version", tags=["health"])
async def version_info() -> Dict[str, Any]:
    """
    Get version information about the application.
    
    Returns:
        Dict containing version information.
    """
    return {
        "name": "AI Agent",
        "version": os.getenv("APP_VERSION", "dev"),
        "environment": os.getenv("ENVIRONMENT", "development"),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "dependencies": {
            "search_provider": SEARCH_API_PROVIDER,
            "database": DATABASE_URL.split("://")[0] if DATABASE_URL else None,
            "openai_configured": bool(OPENAI_API_KEY and not OPENAI_API_KEY.startswith("your_")),
        },
    }
