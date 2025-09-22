import sys
from pathlib import Path
# ensure repo root is on sys.path so `app` package can be imported
repo_root = str(Path(__file__).resolve().parents[1])
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from app.search import search_serpapi
import json


if __name__ == '__main__':
    q = "Latest research on AI in education"
    print(f"Query: {q}\n")
    results, raw = search_serpapi(q, num_results=3)
    print("Parsed results:")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print("\nRaw JSON (truncated to 5000 chars):")
    s = json.dumps(raw, indent=2, ensure_ascii=False)
    print(s[:5000])
