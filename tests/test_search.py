"""Tests for the search module."""
import pytest
import re
from nexus.core.search import parse_ddg_html

SAMPLE_DDG_HTML = '''
<html><body>
<div class="result results_links results_links_deep web-result ">
  <div class="links_main links_deep result__body">
    <h2 class="result__title">
      <a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.python.org%2F&amp;rut=abc">Welcome to Python.org</a>
    </h2>
    <div class="result__extras">
      <a class="result__url" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.python.org%2F&amp;rut=abc">www.python.org</a>
    </div>
  </div>
  <a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.python.org%2F&amp;rut=abc">Python is a versatile programming language.</a>
</div>

<div class="result results_links results_links_deep web-result ">
  <div class="links_main links_deep result__body">
    <h2 class="result__title">
      <a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.w3schools.com%2Fpython%2F&amp;rut=def">Python Tutorial - W3Schools</a>
    </h2>
    <div class="result__extras">
      <a class="result__url" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.w3schools.com%2Fpython%2F&amp;rut=def">www.w3schools.com/python/</a>
    </div>
  </div>
  <a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.w3schools.com%2Fpython%2F&amp;rut=def">Python is easy to learn.</a>
</div>
</body></html>
'''


def test_parse_ddg_html_finds_results():
    results = parse_ddg_html(SAMPLE_DDG_HTML)
    assert len(results) == 2


def test_parse_ddg_html_extracts_titles():
    results = parse_ddg_html(SAMPLE_DDG_HTML)
    assert results[0]["title"] == "Welcome to Python.org"
    assert results[1]["title"] == "Python Tutorial - W3Schools"


def test_parse_ddg_html_extracts_urls():
    results = parse_ddg_html(SAMPLE_DDG_HTML)
    assert results[0]["url"] == "https://www.python.org/"
    assert results[1]["url"] == "https://www.w3schools.com/python/"


def test_parse_ddg_html_extracts_snippets():
    results = parse_ddg_html(SAMPLE_DDG_HTML)
    assert "versatile" in results[0]["snippet"]
    assert "easy to learn" in results[1]["snippet"]


def test_parse_ddg_html_extracts_sources():
    results = parse_ddg_html(SAMPLE_DDG_HTML)
    assert results[0]["source"] == "www.python.org"


def test_parse_ddg_html_handles_empty():
    results = parse_ddg_html("<html><body></body></html>")
    assert results == []


def test_parse_ddg_html_handles_no_snippet():
    html = '''
    <div class="result results_links results_links_deep web-result ">
      <div class="links_main links_deep result__body">
        <h2 class="result__title">
          <a class="result__a" href="https://example.com">Title Only</a>
        </h2>
      </div>
    </div>
    '''
    results = parse_ddg_html(html)
    assert len(results) == 1
    assert results[0]["snippet"] == ""
