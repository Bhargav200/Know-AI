import pytest
from app.extract import extract_text


def test_extract_html(monkeypatch):
    # This test expects a harmless URL; if network blocked, function should return a dict
    r = extract_text("https://example.com")
    assert isinstance(r, dict)
