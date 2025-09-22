try:
    from fastapi import FastAPI, BackgroundTasks, HTTPException
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel, Field
    FASTAPI_AVAILABLE = True
except Exception:
    # Allow importing the module even when FastAPI is not installed; raise at runtime when used.
    FASTAPI_AVAILABLE = False

    def FastAPI(*args, **kwargs):
        raise RuntimeError("fastapi is not installed. Install dependencies with: pip install -r requirements.txt")

    class BackgroundTasks:
        def add_task(self, *a, **k):
            raise RuntimeError("fastapi is not installed; background tasks unavailable")

    class HTTPException(Exception):
        pass

    def FileResponse(path):
        raise RuntimeError("fastapi is not installed. FileResponse unavailable")

    class StaticFiles:
        def __init__(self, *a, **k):
            raise RuntimeError("fastapi is not installed. StaticFiles unavailable")
try:
    from pydantic import BaseModel
except Exception:
    # fallback minimal BaseModel for import-time only; runtime will require pydantic for FastAPI usage
    class BaseModel:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
from typing import Optional, List, Dict, Any
import os
from .config import reload_config
from .worker import process_query_background
from .db import init_db, get_reports, get_report
from .db import get_report as _get_report

if FASTAPI_AVAILABLE:
    app = FastAPI(title="AI Agent Intern")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # minimal stub app to allow module import and decorator usage in environments without FastAPI
    class _StubApp:
        def __init__(self):
            self._routes = {}

        def add_middleware(self, *a, **k):
            return None

        def mount(self, *a, **k):
            return None

        def get(self, path):
            def _dec(f):
                self._routes[f.__name__] = ("GET", path)
                return f
            return _dec

        def post(self, path, **k):
            def _dec(f):
                self._routes[f.__name__] = ("POST", path)
                return f
            return _dec

        def on_event(self, name):
            def _dec(f):
                return f
            return _dec

    app = _StubApp()


class QueryRequest(BaseModel):
    """Request model for submitting a new search query."""
    query: str = Field(..., min_length=1, max_length=1000, description="The search query")
    max_results: Optional[int] = Field(
        default=None, 
        ge=1, 
        le=10, 
        description="Maximum number of results to return"
    )
    search_domains: Optional[List[str]] = Field(
        default=None,
        description="List of domains to limit the search to"
    )

@app.on_event("startup")
async def startup():
    # Reload configuration and initialize database
    reload_config()
    init_db()

# Mount frontend as static files (only when FastAPI is available)
# Commented out to prevent errors - frontend directory does not exist
# frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
# if FASTAPI_AVAILABLE and os.path.isdir(frontend_dir):
#     app.mount("/frontend", StaticFiles(directory=frontend_dir), name="frontend")


# API Routes with /api prefix
@app.post("/api/query", status_code=202)
def submit_query(req: QueryRequest, background_tasks: BackgroundTasks):
    if not req.query or len(req.query.strip()) < 3:
        raise HTTPException(status_code=400, detail="Query too short")
    background_tasks.add_task(process_query_background, req.query)
    return {"status": "processing"}


@app.get("/api/reports")
def list_reports():
    return get_reports()


@app.get("/api/reports/{report_id}")
def read_report(report_id: int):
    report = get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@app.get("/api/debug/raw/{report_id}")
def debug_raw(report_id: int):
    r = _get_report(report_id)
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"id": r["id"], "raw": r.get("raw")}

# Frontend routes
@app.get("/")
def index():
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html"))
    return FileResponse(path)


@app.get("/health")
def health():
    return {"status": "ok"}

# Import application modules
from .config import reload_config, DEBUG_USE_MOCK_SEARCH, DEBUG_USE_MOCK_LLM, SEARCH_API_PROVIDER
from .worker import process_query_background
from .db import init_db, get_reports, get_report, get_db_session, SQLModel, engine
from .health import router as health_router

# Configure logging
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ai_agent_intern")

# Define the FastAPI app
app.include_router(health_router, tags=["health"])

# Custom exception handlers
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return {"detail": exc.detail}

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return {"detail": exc.errors()}

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return {"detail": exc.detail}

@app.exception_handler(500)
async def server_error_handler(request: Request, exc: Exception):
    logger.error(f"Server error: {str(exc)}", exc_info=True)
    return {"detail": "Internal server error"}

# Custom OpenAPI schema
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version="0.1.0",
        description="AI Agent API",
        routes=app.routes,
    )
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Custom docs endpoints
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - Swagger UI",
    )

@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - ReDoc",
    )

# Database models
class QueryRequest(BaseModel):
    """Request model for submitting a new search query."""
    query: str = Field(..., min_length=1, max_length=1000, description="The search query")
    max_results: Optional[int] = Field(
        default=None, 
        ge=1, 
        le=10, 
        description="Maximum number of results to return"
    )
    search_domains: Optional[List[str]] = Field(
        default=None,
        description="List of domains to limit the search to"
    )

class ReportResponse(BaseModel):
    """Response model for a generated report."""
    id: int
    query: str
    title: str
    summary: str
    status: str
    created_at: str
    updated_at: str
    
    class Config:
        orm_mode = True

# Initialize database on startup
@app.on_event("startup")
async def startup():
    """Initialize the application on startup."""
    # Initialize the database
    init_db()
    
    # Create database tables
    SQLModel.metadata.create_all(bind=engine)
    
    # Reload configuration
    reload_config()
    
    logger.info("Application startup complete")
    logger.info(f"Search provider: {SEARCH_API_PROVIDER}")
    logger.info(f"Mock search: {'enabled' if DEBUG_USE_MOCK_SEARCH else 'disabled'}")
    logger.info(f"Mock LLM: {'enabled' if DEBUG_USE_MOCK_LLM else 'disabled'}")

# Mount frontend static files - commented out to prevent errors
# frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
# if os.path.isdir(frontend_dir):
#     app.mount(
#         "/static", 
#         StaticFiles(directory=os.path.join(frontend_dir, "static")), 
#         name="static"
#     )
    
#     # Serve frontend files
#     @app.get("/", response_class=FileResponse, include_in_schema=False)
#     async def serve_frontend():
#         """Serve the frontend application."""
#         index_path = os.path.join(frontend_dir, "index.html")
#         if os.path.exists(index_path):
#             return FileResponse(index_path)
#         return {
#             "message": "Welcome to AI Agent API",
#             "docs": "/docs",
#             "openapi_schema": "/openapi.json"
#         }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint that provides basic information about the API."""
    return {
        "message": "Welcome to AI Agent API",
        "docs": "/docs",
        "openapi_schema": "/openapi.json"
    }

# API endpoints
@app.post(
    "/api/search", 
    response_model=Dict[str, Any],
    summary="Submit a new search query",
    description="Submit a query to be processed by the AI Agent. The search will run asynchronously.",
    responses={
        202: {"description": "Query accepted for processing"},
        400: {"description": "Invalid request"},
        500: {"description": "Internal server error"}
    }
)
async def submit_query(
    request: QueryRequest, 
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Submit a new search query to be processed by the AI Agent.
    
    The search will be performed asynchronously, and the results will be available
    via the `/api/reports/{report_id}` endpoint once complete.
    
    Args:
        request: The search query and options
        
    Returns:
        Dict containing the report ID and status
    """
    try:
        # Process the query in the background
        report_id = process_query_background(
            query=request.query,
            max_results=request.max_results,
            search_domains=request.search_domains
        )
        
        return {
            "status": "processing",
            "message": "Query submitted successfully",
            "report_id": report_id,
            "links": {
                "report": f"/api/reports/{report_id}",
                "status": f"/api/reports/{report_id}/status"
            }
        }
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request"
        )

@app.get(
    "/api/reports",
    response_model=List[ReportResponse],
    summary="List all reports",
    description="Get a list of all generated reports, sorted by creation date (newest first)."
)
async def list_reports(
    limit: int = 10,
    offset: int = 0,
    status: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Get a list of all reports.
    
    Args:
        limit: Maximum number of reports to return
        offset: Number of reports to skip
        status: Filter reports by status (e.g., 'completed', 'processing', 'failed')
        
    Returns:
        List of report summaries
    """
    try:
        reports = get_reports(limit=limit, offset=offset, status=status)
        return reports
    except Exception as e:
        logger.error(f"Error listing reports: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while retrieving reports"
        )

@app.get(
    "/api/reports/{report_id}",
    response_model=Dict[str, Any],
    summary="Get a report by ID",
    responses={
        200: {"description": "Report found"},
        404: {"description": "Report not found"}
    }
)
async def get_report_by_id(report_id: int) -> Dict[str, Any]:
    """
    Get a specific report by its ID.
    
    Args:
        report_id: The ID of the report to retrieve
        
    Returns:
        The complete report data
    """
    report = get_report(report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report with ID {report_id} not found"
        )
    return report

@app.get(
    "/api/reports/{report_id}/status",
    response_model=Dict[str, Any],
    summary="Get report status",
    responses={
        200: {"description": "Status information"},
        404: {"description": "Report not found"}
    }
)
async def get_report_status(report_id: int) -> Dict[str, Any]:
    """
    Get the status of a specific report.
    
    Args:
        report_id: The ID of the report
        
    Returns:
        Status information including the current state and progress
    """
    report = get_report(report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report with ID {report_id} not found"
        )
    
    return {
        "report_id": report_id,
        "status": report.get("status", "unknown"),
        "created_at": report.get("created_at"),
        "updated_at": report.get("updated_at"),
        "progress": report.get("progress", 0)
    }

# Debug endpoints (only available in development)
if os.getenv("ENVIRONMENT") == "development":
    @app.get(
        "/api/debug/raw/{report_id}",
        include_in_schema=False,
        response_model=Dict[str, Any]
    )
    async def debug_raw(report_id: int):
        """Get raw data for debugging purposes."""
        report = get_report(report_id)
        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report with ID {report_id} not found"
            )
        return report.get("raw", {})

# Command-line interface
import uvicorn
def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI application."""
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
        workers=int(os.getenv("WORKERS", "1")),
        ssl_keyfile=os.getenv("SSL_KEYFILE"),
        ssl_certfile=os.getenv("SSL_CERTFILE"),
    )


if __name__ == "__main__":
    run_server(reload=True)
