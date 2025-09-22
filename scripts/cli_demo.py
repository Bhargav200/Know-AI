#!/usr/bin/env python
"""CLI demo: run a single query end-to-end using mock modes and print the persisted report.
"""
import os
import time

# Ensure repo root is importable
import sys
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from app.config import DEBUG_USE_MOCK_SEARCH, DEBUG_USE_MOCK_LLM
from app.worker import process_query_background
from app.db import get_report


def run_demo(query: str = "Latest trends in AI education"):
    # Set mock flags for this process
    os.environ['DEBUG_USE_MOCK_SEARCH'] = '1'
    os.environ['DEBUG_USE_MOCK_LLM'] = '1'

    print(f"Running demo query: {query}")
    rid = process_query_background(query)
    print(f"Worker returned report id: {rid}")

    # give a short moment if background tasks were used (worker here is synchronous)
    time.sleep(0.5)

    r = get_report(rid)
    print('\nPersisted report:')
    import json
    print(json.dumps(r, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    run_demo()
