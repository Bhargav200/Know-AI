import os
import sys
import uvicorn
import logging
from pathlib import Path
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log')
    ]
)
logger = logging.getLogger(__name__)

# Add the current directory to the Python path
sys.path.append(str(Path(__file__).parent))

# Load environment variables from .env file if it exists
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# Set default environment variables if not set
os.environ.setdefault("DATABASE_URL", "sqlite:///reports.db")

# Log environment variables (but mask sensitive values)
logger.info("Environment variables loaded:")
for key in ["DATABASE_URL", "SERPAPI_API_KEY", "OPENAI_API_KEY"]:
    value = os.getenv(key)
    if value:
        logger.info(f"  {key} = {'*' * 8 + value[-4:] if key.endswith('_KEY') else value}")
    else:
        logger.warning(f"  {key} is not set")

# Import SQLModel after setting environment variables
from sqlmodel import SQLModel, create_engine

# Initialize the database
def init_db():
    try:
        db_url = os.getenv("DATABASE_URL", "sqlite:///reports.db")
        engine = create_engine(db_url, echo=True)
        SQLModel.metadata.create_all(engine)
        print("✅ Database tables created successfully!")
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        raise

if __name__ == "__main__":
    print("🚀 Starting server...")
    print(f"📂 Current working directory: {os.getcwd()}")
    print(f"🐍 Python version: {sys.version}")
    
    # Initialize the database
    try:
        init_db()
    except Exception as e:
        print(f"❌ Failed to initialize database: {e}")
        sys.exit(1)
    
    # Start the server
    try:
        logger.info("🌐 Starting Uvicorn server...")
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=int(os.getenv("PORT", "8000")),
            log_level="debug",
            reload=True,
            reload_dirs=["./app"],
            reload_excludes=["*.db", "*.sqlite", "*.log"],
            log_config={
                "version": 1,
                "disable_existing_loggers": False,
                "formatters": {
                    "default": {
                        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                    }
                },
                "handlers": {
                    "console": {
                        "class": "logging.StreamHandler",
                        "formatter": "default",
                    },
                    "file": {
                        "class": "logging.FileHandler",
                        "filename": "app.log",
                        "formatter": "default",
                    }
                },
                "loggers": {
                    "": {
                        "handlers": ["console", "file"],
                        "level": "DEBUG",
                        "propagate": True
                    }
                }
            },
        )
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)
