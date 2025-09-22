# AI Agent - Web Research Assistant

An intelligent AI agent that can search the web, extract content, and generate comprehensive summaries on any topic.

## Features

- **Multi-Provider Search**: Supports Tavily, SerpAPI, and Brave Search APIs
- **Content Extraction**: Automatically extracts main content from web pages
- **AI-Powered Summarization**: Generates concise, accurate summaries using OpenAI's GPT models
- **Web Interface**: User-friendly interface for submitting queries and viewing results
- **RESTful API**: Fully documented API for integration with other applications
- **Docker Support**: Easy deployment with Docker and Docker Compose
- **Asynchronous Processing**: Non-blocking architecture for better performance

## Prerequisites

- Python 3.10 or higher
- [Poetry](https://python-poetry.org/) (recommended) or pip
- API keys for at least one search provider (Tavily, SerpAPI, or Brave)
- OpenAI API key for summarization

## Quick Start

### 1. Clone the repository
1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ai-agent-intern.git
   cd ai-agent-intern
   ```

2. **Set up a virtual environment**
   ```bash
   # Windows
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   
   # macOS/Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Copy the example .env file
   cp .env.example .env
   ```
   
   Edit the `.env` file and add your API keys:
   - `TAVILY_API_KEY` (recommended) or `SERPAPI_API_KEY` or `BRAVE_API_KEY`
   - `OPENAI_API_KEY` (required for summarization)

5. **Run the application**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

6. **Access the web interface**
   Open your browser and go to: [http://localhost:8000](http://localhost:8000)

## Configuration

### Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `SEARCH_API_PROVIDER` | No | Search provider to use (`tavily`, `serpapi`, or `brave`) | `tavily` |
| `TAVILY_API_KEY` | Yes* | API key for Tavily Search | - |
| `SERPAPI_API_KEY` | Yes* | API key for SerpAPI | - |
| `BRAVE_API_KEY` | Yes* | API key for Brave Search | - |
| `OPENAI_API_KEY` | Yes | API key for OpenAI (used for summarization) | - |
| `DATABASE_URL` | No | Database connection URL | `sqlite:///reports.db` |
| `DEBUG_USE_MOCK_SEARCH` | No | Enable mock search mode (for testing) | `0` |
| `DEBUG_USE_MOCK_LLM` | No | Enable mock LLM mode (for testing without OpenAI) | `0` |
| `LOG_LEVEL` | No | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) | `INFO` |

*At least one search provider API key is required.

### Search Providers

1. **Tavily (Recommended)**
   - Fast, reliable, and designed for AI applications
   - Get an API key at [Tavily AI](https://tavily.com/)
   - Set `SEARCH_API_PROVIDER=tavily` and `TAVILY_API_KEY=your_key`

2. **SerpAPI**
   - Provides Google search results
   - Get an API key at [SerpAPI](https://serpapi.com/)
   - Set `SEARCH_API_PROVIDER=serpapi` and `SERPAPI_API_KEY=your_key`

3. **Brave Search**
   - Privacy-focused search engine
   - Get an API key at [Brave Search API](https://api.search.brave.com/)
   - Set `SEARCH_API_PROVIDER=brave` and `BRAVE_API_KEY=your_key`

## Development

### Debug Mode

To run in debug mode with mock data (no API keys required):

```bash
# Enable mock search and LLM
$Env:DEBUG_USE_MOCK_SEARCH = "1"
$Env:DEBUG_USE_MOCK_LLM = "1"

# Start the server
uvicorn app.main:app --reload --port 8000
```

### Running Tests

```bash
pytest
```

### Project Structure

```
.
├── app/                    # Backend application code
│   ├── __init__.py
│   ├── config.py           # Configuration and environment variables
│   ├── db.py               # Database models and operations
│   ├── extract.py          # Content extraction from web pages and PDFs
│   ├── main.py             # FastAPI application and routes
│   ├── models.py           # Pydantic models
│   ├── search.py           # Search provider implementations
│   ├── summarize.py        # AI-powered summarization
│   └── worker.py           # Background task processing
├── frontend/               # Static web interface
│   ├── index.html
│   ├── main.js
│   └── styles.css
├── tests/                  # Test files
├── .env.example            # Example environment variables
├── Dockerfile              # Production container configuration
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Deployment

### Docker

1. Build the Docker image:
   ```bash
   docker build -t ai-agent-intern .
   ```

2. Run the container:
   ```bash
   docker run -p 8000:8000 --env-file .env ai-agent-intern
   ```

### Cloud Deployment

The application can be deployed to any cloud platform that supports Python applications or Docker containers, such as:

- **Vercel**
- **Google Cloud Run**
- **AWS Elastic Beanstalk**
- **Heroku**
- **Railway**

## License

MIT
