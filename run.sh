#!/bin/bash

# Exit on error
set -e

# Default values
PORT=8000
HOST=0.0.0.0
WORKERS=1
LOG_LEVEL=info

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    key="$1"
    case $key in
        --port)
            PORT="$2"
            shift 2
            ;;
        --host)
            HOST="$2"
            shift 2
            ;;
        --workers)
            WORKERS="$2"
            shift 2
            ;;
        --log-level)
            LOG_LEVEL="$2"
            shift 2
            ;;
        --dev)
            export FLASK_ENV=development
            export DEBUG=1
            LOG_LEVEL=debug
            WORKERS=1
            shift
            ;;
        --help)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --port PORT         Port to run the server on (default: 8000)"
            echo "  --host HOST         Host to bind to (default: 0.0.0.0)"
            echo "  --workers WORKERS   Number of worker processes (default: 1)"
            echo "  --log-level LEVEL   Logging level (default: info)"
            echo "  --dev               Run in development mode"
            echo "  --help              Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Export environment variables
export PORT=$PORT
export HOST=$HOST
export LOG_LEVEL=$LOG_LEVEL

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Creating from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "Created .env file from .env.example"
        echo "Please update the .env file with your API keys and configuration"
    else
        echo "Error: .env.example file not found"
        exit 1
    fi
fi

# Load environment variables from .env file
set -a
source .env
set +a

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python -m venv .venv
    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source .venv/bin/activate
fi

# Initialize the database
if [ ! -f "reports.db" ] || [ "$1" = "--init-db" ]; then
    echo "Initializing database..."
    python -c "from app.db import init_db; init_db()"
fi

# Run migrations if needed
# python -m alembic upgrade head

# Run the application
echo "Starting server on http://$HOST:$PORT"
echo "Press Ctrl+C to stop"

if [ "$FLASK_ENV" = "development" ] || [ "$DEBUG" = "1" ]; then
    # Development mode with auto-reload
    uvicorn app.main:app \
        --host $HOST \
        --port $PORT \
        --reload \
        --log-level $LOG_LEVEL \
        --reload-dir app \
        --reload-dir .env
else
    # Production mode with multiple workers
    uvicorn app.main:app \
        --host $HOST \
        --port $PORT \
        --workers $WORKERS \
        --log-level $LOG_LEVEL \
        --no-access-log
fi
