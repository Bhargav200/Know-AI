from app.db import init_db, engine
from sqlmodel import SQLModel

def initialize_database():
    print("Creating database tables...")
    SQLModel.metadata.create_all(engine)
    print("Database initialized successfully!")

if __name__ == "__main__":
    initialize_database()
