try:
    import requests
except Exception:
    requests = None

try:
    from tavily import TavilyClient
except ImportError:
    TavilyClient = None

import json
import logging
from typing import List, Dict, Any, Optional, Tuple, Union

from .config import (
    SEARCH_API_PROVIDER,
    TAVILY_API_KEY,
    SERPAPI_API_KEY,
    BRAVE_API_KEY,
    DEBUG_USE_MOCK_SEARCH,
    SEARCH_TIMEOUT,
    MAX_RESULTS
)

logger = logging.getLogger("ai_agent_intern.search")

# Constants
SERPAPI_URL = "https://serpapi.com/search.json"
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"

def _normalize_item(item: Dict[str, Any]) -> Dict[str, str]:
    """Normalize search result items from different providers to a common format.
    
    Args:
        item: Raw search result item from any provider
        
    Returns:
        Dict with normalized keys: title, url, snippet, source
    """
    # Handle Tavily format
    if "title" in item and "url" in item and "content" in item:
        return {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("content", ""),
            "source": item.get("source", "web")
        }
    
    # Handle SerpAPI format
    if "link" in item and "snippet" in item:
        return {
            "title": item.get("title", ""),
            "url": item.get("link", item.get("url", "")),
            "snippet": item.get("snippet", item.get("snippet_text", "")),
            "source": item.get("source", item.get("displayed_link", "web"))
        }
    
    # Handle Brave format
    if "url" in item and "description" in item:
        return {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("description", ""),
            "source": item.get("source", item.get("domain", "web"))
        }
    
    # Fallback to generic mapping
    return {
        "title": item.get("title") or item.get("headline", ""),
        "url": item.get("url") or item.get("link") or item.get("url_with_baseline", ""),
        "snippet": item.get("snippet") or item.get("snippet_text") or 
                  item.get("snippet_highlighted_words") or item.get("content", ""),
        "source": item.get("source") or item.get("displayed_link") or "web",
    }


def search_tavily(query: str, num_results: int = MAX_RESULTS) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    """Search using Tavily API.
    
    Args:
        query: The search query string
        num_results: Maximum number of results to return
        
    Returns:
        Tuple of (normalized_results, raw_response)
    """
    if DEBUG_USE_MOCK_SEARCH:
        logger.info("DEBUG mock search enabled — returning canned results")
        sample = {
            "results": [
                {
                    "title": "AI in Schools: Pros and Cons",
                    "url": "https://education.illinois.edu/about/news-events/news/article/2024/10/24/ai-in-schools--pros-and-cons",
                    "content": "AI can be used to inspire and foster creativity in students...",
                    "source": "education.illinois.edu"
                },
                {
                    "title": "Artificial intelligence in education",
                    "url": "https://www.unesco.org/en/digital-education/artificial-intelligence",
                    "content": "AI has the potential to address some of the biggest challenges in education...",
                    "source": "unesco.org"
                },
                {
                    "title": "Artificial Intelligence and the Future of Teaching and Learning",
                    "url": "https://www.ed.gov/sites/ed/files/documents/ai-report/ai-report.pdf",
                    "content": "Rising Interest in AI in Education...",
                    "source": "ed.gov"
                }
            ]
        }
        results = [_normalize_item(i) for i in sample.get("results", [])[:num_results]]
        return results, sample
    
    if not TAVILY_API_KEY:
        error_msg = "TAVILY_API_KEY is not properly configured. Please check your .env file."
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    if TavilyClient is None:
        error_msg = "Tavily client is not available. Install with: pip install tavily-python"
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    try:
        logger.info(f"Making request to Tavily API with query: {query}")
        client = TavilyClient(api_key=TAVILY_API_KEY)
        
        # Search with Tavily
        response = client.search(
            query=query,
            search_depth="basic",
            include_answer=True,
            include_raw_content=True,
            max_results=num_results,
            include_domains=[],
            exclude_domains=[],
        )
        
        # Extract and normalize results
        results = [_normalize_item(item) for item in response.get("results", [])[:num_results]]
        
        # Include answer if available
        if "answer" in response and response["answer"]:
            results.insert(0, {
                "title": f"Answer: {query}",
                "url": "",
                "snippet": response["answer"],
                "source": "tavily_ai"
            })
        
        logger.debug(f"Received {len(results)} results from Tavily")
        return results, response
        
    except Exception as e:
        error_msg = f"Error calling Tavily API: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}


def search_serpapi(query: str, num_results: int = MAX_RESULTS) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    """Search using SerpAPI.
    
    Args:
        query: The search query string
        num_results: Maximum number of results to return
        
    Returns:
        Tuple of (normalized_results, raw_response)
    """
    if DEBUG_USE_MOCK_SEARCH:
        logger.info("DEBUG mock search enabled — returning canned results")
        sample = {
            "organic_results": [
                {"title": "AI in Schools: Pros and Cons", "link": "https://education.illinois.edu/about/news-events/news/article/2024/10/24/ai-in-schools--pros-and-cons", "snippet": "AI can be used to inspire and foster creativity...", "source": "College of Education | Illinois"},
                {"title": "Artificial intelligence in education", "link": "https://www.unesco.org/en/digital-education/artificial-intelligence", "snippet": "AI has the potential to address some of the biggest challenges...", "source": "UNESCO"},
                {"title": "Artificial Intelligence and the Future of Teaching and ...", "link": "https://www.ed.gov/sites/ed/files/documents/ai-report/ai-report.pdf", "snippet": "Rising Interest in AI in Education...", "source": "U.S. Department of Education (.gov)"}
            ]
        }
        results = [_normalize_item(i) for i in sample.get("organic_results", [])[:num_results]]
        return results, sample
    
    if not SERPAPI_API_KEY or SERPAPI_API_KEY == "SERPAPI_API_KEY":
        error_msg = "SERPAPI_API_KEY is not properly configured. Please check your .env file."
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    if requests is None:
        error_msg = "requests package not installed. Install requirements to enable live search."
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    params = {
        "q": query,
        "api_key": SERPAPI_API_KEY,
        "engine": "google",
        "num": num_results,
    }
    
    logger.debug(f"Sending request to SerpAPI with params: {params}")
    
    try:
        logger.info(f"Making request to SerpAPI with query: {query}")
        resp = requests.get(SERPAPI_URL, params=params, timeout=SEARCH_TIMEOUT)
        logger.debug(f"Response status code: {resp.status_code}")
        
        # Check for rate limiting or other HTTP errors
        if resp.status_code == 429:
            error_msg = "Rate limit exceeded for SerpAPI. Please try again later."
            logger.error(error_msg)
            return [], {"error": error_msg}
            
        resp.raise_for_status()
        
        data = resp.json()
        logger.debug(f"Received response from SerpAPI: {json.dumps(data, indent=2)[:500]}...")  # Log first 500 chars
        
        results: List[Dict[str, str]] = []

        # Prefer organic_results
        organic = data.get("organic_results") or []
        if organic:
            for item in organic[:num_results]:
                results.append(_normalize_item(item))
        else:
            # fallback to top_stories, videos, or scholarly articles
            for block in (data.get("top_stories") or [])[:num_results]:
                results.append(_normalize_item(block))
            if not results:
                for v in (data.get("videos") or [])[:num_results]:
                    results.append(_normalize_item(v))

        if not results:
            logger.debug("SerpAPI returned no primary results for query=%s; returning raw for debugging", query)

        return results, data
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while calling SerpAPI: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}
    except json.JSONDecodeError as e:
        error_msg = f"Failed to parse JSON response from SerpAPI: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}


def search_brave(query: str, num_results: int = MAX_RESULTS) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    """Search using Brave Search API.
    
    Args:
        query: The search query string
        num_results: Maximum number of results to return
        
    Returns:
        Tuple of (normalized_results, raw_response)
    """
    if DEBUG_USE_MOCK_SEARCH:
        logger.info("DEBUG mock search enabled — returning canned results")
        sample = {
            "web": {
                "results": [
                    {
                        "title": "AI in Schools: Pros and Cons",
                        "url": "https://education.illinois.edu/about/news-events/news/article/2024/10/24/ai-in-schools--pros-and-cons",
                        "description": "AI can be used to inspire and foster creativity...",
                        "page_age": "2024-10-24T00:00:00Z"
                    },
                    {
                        "title": "Artificial intelligence in education",
                        "url": "https://www.unesco.org/en/digital-education/artificial-intelligence",
                        "description": "AI has the potential to address some of the biggest challenges...",
                        "page_age": "2024-09-15T00:00:00Z"
                    },
                    {
                        "title": "Artificial Intelligence and the Future of Teaching and Learning",
                        "url": "https://www.ed.gov/sites/ed/files/documents/ai-report/ai-report.pdf",
                        "description": "Rising Interest in AI in Education...",
                        "page_age": "2024-08-01T00:00:00Z"
                    }
                ]
            }
        }
        results = [_normalize_item(i) for i in sample.get("web", {}).get("results", [])[:num_results]]
        return results, sample
    
    if not BRAVE_API_KEY or BRAVE_API_KEY == "BRAVE_API_KEY":
        error_msg = "BRAVE_API_KEY is not properly configured. Please check your .env file."
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    if requests is None:
        error_msg = "requests package not installed. Install requirements to enable live search."
        logger.error(error_msg)
        return [], {"error": error_msg}
    
    headers = {
        "X-Subscription-Token": BRAVE_API_KEY,
        "Accept": "application/json",
    }
    
    params = {
        "q": query,
        "count": num_results,
    }
    
    logger.debug(f"Sending request to Brave Search API with params: {params}")
    
    try:
        logger.info(f"Making request to Brave Search API with query: {query}")
        resp = requests.get(
            BRAVE_SEARCH_URL,
            headers=headers,
            params=params,
            timeout=SEARCH_TIMEOUT
        )
        
        logger.debug(f"Response status code: {resp.status_code}")
        
        # Check for rate limiting or other HTTP errors
        if resp.status_code == 429:
            error_msg = "Rate limit exceeded for Brave Search API. Please try again later."
            logger.error(error_msg)
            return [], {"error": error_msg}
            
        resp.raise_for_status()
        
        data = resp.json()
        logger.debug(f"Received response from Brave Search API: {json.dumps(data, indent=2)[:500]}...")
        
        # Extract and normalize results
        results = [_normalize_item(item) for item in data.get("web", {}).get("results", [])[:num_results]]
        
        return results, data
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while calling Brave Search API: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}
    except json.JSONDecodeError as e:
        error_msg = f"Failed to parse JSON response from Brave Search API: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}


def search_web(query: str, num_results: int = MAX_RESULTS) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    """Search the web using the configured search provider.
    
    Args:
        query: The search query string
        num_results: Maximum number of results to return
        
    Returns:
        Tuple of (normalized_results, raw_response)
    """
    try:
        logger.info(f"Searching web for: {query}")
        
        # Select the appropriate search function based on the configured provider
        if SEARCH_API_PROVIDER == "tavily":
            return search_tavily(query, num_results)
        elif SEARCH_API_PROVIDER == "serpapi":
            return search_serpapi(query, num_results)
        elif SEARCH_API_PROVIDER == "brave":
            return search_brave(query, num_results)
        else:
            error_msg = f"Unsupported search provider: {SEARCH_API_PROVIDER}"
            logger.error(error_msg)
            return [], {"error": error_msg}
    except Exception as e:
        error_msg = f"Unexpected error in search_web: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return [], {"error": error_msg}
