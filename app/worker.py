from .search import search_web
from .extract import extract_text
from .summarize import summarize_sources
from .db import create_report, update_report
from .config import SEARCH_API_PROVIDER, MAX_RESULTS
import logging
import json
from typing import List, Dict, Any, Optional

logger = logging.getLogger("ai_agent_intern.worker")


def process_query_background(query: str) -> int:
    """Process a search query in the background.
    
    This function performs the following steps:
    1. Creates a placeholder report in the database
    2. Performs a web search using the configured provider
    3. Extracts text from the search results
    4. Generates a summary using an LLM
    5. Updates the report with the results
    
    Args:
        query: The search query string
        
    Returns:
        The ID of the created report
    """
    # Create a placeholder report so frontend can show processing state
    placeholder_id = create_report(
        query=query, 
        title=f"Processing: {query}", 
        summary="Processing...", 
        raw="", 
        sources=[]
    )
    logger.info(f"Created placeholder report {placeholder_id} for query: {query}")

    try:
        # 1. Search using the configured provider
        logger.info(f"Starting {SEARCH_API_PROVIDER} search for query: {query}")
        results, raw = search_web(query, num_results=MAX_RESULTS)
        logger.info(f"Search completed with {len(results) if results else 0} results")
        
        # Store raw search output for debugging
        try:
            raw_text = json.dumps(raw, ensure_ascii=False, indent=2) if raw is not None else ""
        except Exception as e:
            logger.warning(f"Failed to serialize raw search results: {str(e)}")
            raw_text = str(raw)
            
        update_report(placeholder_id, raw=raw_text)

        if not results:
            # Save a helpful title/summary when no results
            error_msg = f"No results found for: {query}"
            logger.warning(error_msg)
            update_report(
                placeholder_id, 
                title=error_msg, 
                summary="No search results were found. Please try a different query.",
                raw=raw_text
            )
            return placeholder_id

        # 2. Extract text from search results
        extracted = []
        for idx, result in enumerate(results, 1):
            url = result.get('url')
            if not url:
                logger.debug(f"Skipping result {idx} without URL")
                continue
                
            logger.info(f"Extracting content from {url}")
            out = extract_text(url)
            
            if out.get('status') == 'ok' and out.get('text'):
                extracted.append({
                    'url': url,
                    'title': result.get('title', f"Source {idx}"),
                    'text': out.get('text'),
                    'source': result.get('source', 'web')
                })
            else:
                # Fallback: use snippet from the search result when extraction fails
                snippet = result.get('snippet') or result.get('content', '')
                if snippet:
                    logger.info(f"Using search snippet as fallback for {url}")
                    extracted.append({
                        'url': url,
                        'title': result.get('title', f"Source {idx}"),
                        'text': snippet,
                        'source': result.get('source', 'web')
                    })
                else:
                    logger.warning(f"Skipped URL {url} - extraction failed: {out.get('error', 'Unknown error')}")

        # 3. Summarize the extracted content
        if not extracted:
            error_msg = f"No extractable content found for: {query}"
            logger.warning(error_msg)
            update_report(
                placeholder_id, 
                title=error_msg, 
                summary="Found search results but couldn't extract any content. The websites may be blocking our extraction tool.",
                raw=raw_text
            )
            return placeholder_id

        # 4. Generate a summary using LLM
        try:
            logger.info(f"Generating summary for {len(extracted)} sources")
            report = summarize_sources(query, extracted)
            
            # Prepare the final report
            title = report.get('title') or f"Results for: {query}"
            summary = "\n\n".join(report.get('detailed_summary', [])) or report.get('summary', 'No summary available.')
            
            # Include sources in the report
            sources_text = "\n\nSources:\n" + "\n".join(
                f"- {src.get('title', 'Untitled')} ({src.get('source', 'web')}): {src.get('url')}" 
                for src in extracted
            )
            
            # Update the report with final results
            update_report(
                report_id=placeholder_id,
                title=title,
                summary=summary,
                raw=f"{raw_text}\n\n--- EXTRACTED CONTENT ---\n{json.dumps(extracted, indent=2, ensure_ascii=False)}\n\n--- SUMMARY ---\n{summary}",
                sources=extracted
            )
            
            logger.info(f"Successfully completed processing for query: {query}")
            return placeholder_id
            
        except Exception as e:
            error_msg = f"Error during summarization: {str(e)}"
            logger.error(error_msg, exc_info=True)
            update_report(
                placeholder_id,
                title=f"Error summarizing results for: {query}",
                summary=f"An error occurred while generating the summary: {str(e)}\n\nRaw search results have been saved.",
                raw=f"{raw_text}\n\n--- ERROR DURING SUMMARIZATION ---\n{str(e)}",
                sources=extracted
            )
            return placeholder_id
            
    except Exception as e:
        error_msg = f"Error processing query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        update_report(
            placeholder_id,
            title=f"Error processing: {query}",
            summary=f"An unexpected error occurred: {str(e)}\n\nPlease try again later.",
            raw=error_msg
        )
        return placeholder_id
