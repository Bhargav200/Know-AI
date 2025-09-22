import os
import json
from app.db import get_report
from app.worker import process_query_background


def test_cli_demo_flow():
    # Ensure mock modes enabled for deterministic behavior
    os.environ['DEBUG_USE_MOCK_SEARCH'] = '1'
    os.environ['DEBUG_USE_MOCK_LLM'] = '1'

    q = "Integration test: AI in education"
    rid = process_query_background(q)
    assert isinstance(rid, int)

    r = get_report(rid)
    assert r is not None
    assert r['query'] == q
    assert 'title' in r
    assert 'summary' in r
    assert isinstance(r.get('sources'), list)
    # summary should not be empty for mock LLM
    assert r.get('summary')
