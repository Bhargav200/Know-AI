#!/usr/bin/env python3
"""
Test script for the search functionality.

This script tests the search functionality with different providers
and displays the results in a formatted way.
"""
import os
import sys
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple

# Add the project root to the Python path
project_root = str(Path(__file__).parent.parent)
sys.path.insert(0, project_root)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("test_search")

# Import the search functions after setting up the path
from app.search import search_web, search_tavily, search_serpapi, search_brave
from app.config import (
    SEARCH_API_PROVIDER,
    TAVILY_API_KEY,
    SERPAPI_API_KEY,
    BRAVE_API_KEY,
    DEBUG_USE_MOCK_SEARCH
)

def print_result(result: Dict[str, Any], index: int) -> None:
    """Print a single search result in a formatted way."""
    print(f"\n{'='*80}")
    print(f"Result {index+1}")
    print(f"{'='*80}")
    print(f"Title: {result.get('title', 'No title')}")
    print(f"URL: {result.get('url', 'No URL')}")
    print(f"Source: {result.get('source', 'Unknown')}")
    print("\nSnippet:")
    print("-" * 40)
    print(result.get('snippet', 'No snippet available'))
    print("-" * 40)

def test_search_provider(provider: str, query: str, num_results: int = 3) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Test a specific search provider."""
    logger.info(f"Testing {provider} with query: {query}")
    
    try:
        if provider == 'tavily':
            results, raw = search_tavily(query, num_results)
        elif provider == 'serpapi':
            results, raw = search_serpapi(query, num_results)
        elif provider == 'brave':
            results, raw = search_brave(query, num_results)
        else:
            logger.error(f"Unknown provider: {provider}")
            return [], {}
            
        logger.info(f"Found {len(results)} results from {provider}")
        return results, raw
        
    except Exception as e:
        logger.error(f"Error testing {provider}: {str(e)}", exc_info=True)
        return [], {}

def main():
    """Main function to test search functionality."""
    # Check if we have the required API keys
    if not any([TAVILY_API_KEY, SERPAPI_API_KEY, BRAVE_API_KEY]):
        logger.warning("No API keys found in environment variables. Using mock mode.")
        os.environ['DEBUG_USE_MOCK_SEARCH'] = '1'
    
    # Default query or use command line argument
    query = sys.argv[1] if len(sys.argv) > 1 else "latest developments in AI"
    
    print(f"\n{'*'*80}")
    print(f"Testing search with query: {query}")
    print(f"Current provider: {SEARCH_API_PROVIDER}")
    print(f"Mock mode: {'ENABLED' if DEBUG_USE_MOCK_SEARCH else 'DISABLED'}")
    print(f"{'*'*80}\n")
    
    # Test the default provider first
    results, raw = search_web(query)
    
    print(f"\n{'*'*40}")
    print(f"RESULTS FROM {SEARCH_API_PROVIDER.upper()} (DEFAULT)")
    print(f"{'*'*40}")
    
    if not results:
        print("No results found or an error occurred.")
        if 'error' in raw:
            print(f"Error: {raw['error']}")
    else:
        for i, result in enumerate(results):
            print_result(result, i)
    
    # If we have multiple providers, test them all
    providers = []
    if TAVILY_API_KEY and TAVILY_API_KEY != "your_tavily_api_key_here":
        providers.append('tavily')
    if SERPAPI_API_KEY and SERPAPI_API_KEY != "your_serpapi_api_key_here":
        providers.append('serpapi')
    if BRAVE_API_KEY and BRAVE_API_KEY != "your_brave_api_key_here":
        providers.append('brave')
    
    # Remove the default provider from the list to avoid testing it twice
    if SEARCH_API_PROVIDER in providers:
        providers.remove(SEARCH_API_PROVIDER)
    
    # Test other available providers
    for provider in providers:
        print(f"\n{'*'*40}")
        print(f"TESTING PROVIDER: {provider.upper()}")
        print(f"{'*'*40}")
        
        results, raw = test_search_provider(provider, query)
        
        if not results:
            print(f"No results from {provider} or an error occurred.")
            if isinstance(raw, dict) and 'error' in raw:
                print(f"Error: {raw['error']}")
        else:
            for i, result in enumerate(results):
                print_result(result, i)
    
    print("\nTest completed!")

if __name__ == "__main__":
    main()
