import os
import sys
from pathlib import Path

# Add the current directory to the Python path
sys.path.append(str(Path(__file__).parent))

# Load environment variables from .env if available and rely on environment for secrets.
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # dotenv not installed; continue — environment variables may be set externally
    pass

# Recommended environment variables:
# - DATABASE_URL (e.g. sqlite:///reports.db)
# - SERPAPI_API_KEY
# - OPENAI_API_KEY
# The script will use values from the environment. Do NOT hard-code secrets in source files.
os.environ.setdefault("DATABASE_URL", "sqlite:///reports.db")

# Import SQLModel after setting environment variables
from sqlmodel import SQLModel, create_engine
from app.models import Report, Source

def init_db():
    # Create database URL
    db_url = os.getenv("DATABASE_URL", "sqlite:///reports.db")
    
    # Create engine
    engine = create_engine(db_url, echo=True)
    
    # Create all tables
    print("Creating database tables...")
    SQLModel.metadata.create_all(engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    # Delete existing database file if it exists
    db_file = Path("reports.db")
    if db_file.exists():
        print(f"Removing existing database file: {db_file}")
        db_file.unlink()
    
    # Initialize the database
    init_db()
