import os
import logging
from typing import List, Dict
import json

logger = logging.getLogger("ai_agent_intern.summarize")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
try:
    import openai
    if OPENAI_API_KEY:
        openai.api_key = OPENAI_API_KEY
    # leave openai as module even if key missing; we'll guard at call time
except Exception:
    openai = None
from .config import DEBUG_USE_MOCK_LLM


def _safe_parse_json(text: str):
    """Attempt to parse JSON from text returned by LLM. Try simple repair strategies."""
    try:
        return json.loads(text)
    except Exception:
        # Heuristic: find first '{' and last '}' and attempt to parse substring
        try:
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1 and end > start:
                return json.loads(text[start:end+1])
        except Exception:
            pass
    return None


def call_llm(prompt: str, max_tokens: int = 500) -> str:
    if DEBUG_USE_MOCK_LLM:
        logger.info("DEBUG mock LLM enabled — returning canned summary")
        title = "Mock Summary"
        top_findings = ["Key point 1: mock", "Key point 2: mock", "Key point 3: mock"]
        detailed = ["This is a mock detailed paragraph based on provided sources.", "Second mock paragraph.", "Third mock paragraph."]
        return json.dumps({"title": title, "top_findings": top_findings, "detailed_summary": detailed, "sources": []})

    if openai is None or not OPENAI_API_KEY:
        logger.warning("OpenAI client or API key not available; returning fallback report")
        return json.dumps({"title": "Fallback report", "top_findings": [], "detailed_summary": [prompt], "sources": []})

    try:
        # Use ChatCompletion for more stable outputs
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini" if hasattr(openai, 'ChatCompletion') else 'gpt-3.5-turbo',
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.2,
        )
        # Extract text
        if isinstance(resp, dict):
            # some OpenAI libs return dict-like objects
            text = resp['choices'][0]['message']['content']
        else:
            text = resp.choices[0].message.content
        return text.strip()
    except Exception as e:
        logger.exception("LLM call failed")
        return json.dumps({"title": "LLM Error", "top_findings": [], "detailed_summary": [str(e)], "sources": []})


CONCISE_TEMPLATE = """
You are a concise scientific summarizer. Given a user query and a list of sources (url + text), produce a JSON object with keys: title (one line), top_findings (array of 3-6 bullets), detailed_summary (array of 3 paragraphs), sources (array of {{url,title,snippet}}).
User query: {query}
Sources: {sources}
Return only valid JSON.
"""


def build_summarization_prompt(query: str, sources: List[Dict]) -> str:
    sources_text = []
    for s in sources:
        snippet = (s.get('text') or '')[:2000]
        sources_text.append(f"URL: {s.get('url')}\nText: {snippet}")
    payload = "\n\n".join(sources_text)
    prompt = CONCISE_TEMPLATE.format(query=query, sources=payload)
    return prompt


def summarize_sources(query: str, extracted_list: List[Dict]) -> Dict:
    prompt = build_summarization_prompt(query, extracted_list)
    raw = call_llm(prompt, max_tokens=600)
    parsed = _safe_parse_json(raw)
    if parsed is not None:
        return parsed
    # Fallback: try to return a structured object
    try:
        return json.loads(raw)
    except Exception:
        return {"title": query, "top_findings": [], "detailed_summary": [raw], "sources": []}
