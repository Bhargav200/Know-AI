httpx = None
from typing import Optional
trafilatura = None
PdfReader = None


def _ensure_deps():
    global httpx, trafilatura, PdfReader
    if httpx is None:
        try:
            import httpx as _httpx
            httpx = _httpx
        except Exception:
            httpx = None
    if trafilatura is None:
        try:
            import trafilatura as _tr
            trafilatura = _tr
        except Exception:
            trafilatura = None
    if PdfReader is None:
        try:
            from pypdf import PdfReader as _PdfReader
            PdfReader = _PdfReader
        except Exception:
            PdfReader = None
from io import BytesIO
from urllib.parse import urlparse


def extract_pdf_bytes(content: bytes) -> str:
    try:
        stream = BytesIO(content)
        reader = PdfReader(stream)
        texts = []
        for page in reader.pages:
            texts.append(page.extract_text() or "")
        return "\n\n".join(texts)
    except Exception:
        return ""


def extract_text(url: str, timeout: int = 10) -> dict:
    headers = {"User-Agent": "AI-Agent-Intern/1.0 (+https://example)"}
    _ensure_deps()
    if httpx is None:
        return {"url": url, "title": None, "text": None, "status": "error", "error": "httpx not installed"}
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(url, headers=headers)
            status = resp.status_code
            if status in (403, 429):
                return {"url": url, "title": None, "text": None, "status": "blocked", "error": f"HTTP {status}"}
            content_type = resp.headers.get("content-type", "").lower()
            if (PdfReader is not None) and ("application/pdf" in content_type or url.lower().endswith('.pdf')):
                text = extract_pdf_bytes(resp.content)
                return {"url": url, "title": None, "text": text, "status": "ok", "error": None}
            else:
                if trafilatura is None:
                    text = resp.text
                else:
                    downloaded = trafilatura.fetch_url(url)
                    if not downloaded:
                        text = resp.text
                    else:
                        text = trafilatura.extract(downloaded) or resp.text
                return {"url": url, "title": None, "text": text, "status": "ok", "error": None}
    except Exception as e:
        return {"url": url, "title": None, "text": None, "status": "error", "error": str(e)}
