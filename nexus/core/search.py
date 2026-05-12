"""Search engine module — DuckDuckGo HTML scraping with async support."""

import re
import logging
from typing import Optional

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

DDG_URL = "https://html.duckduckgo.com/html/"
DEFAULT_TIMEOUT = 10.0
MAX_RETRIES = 2
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)


def parse_ddg_html(html: str) -> list[dict]:
    """Parse DuckDuckGo HTML search results into structured data.

    Uses the fixed regex split on result blocks.
    """
    results = []
    chunks = re.split(r'<div\s+class="result\s+results_links[^"]*"', html)

    for chunk in chunks[1:]:
        try:
            soup = BeautifulSoup(chunk, "html.parser")

            link_tag = soup.find("a", class_="result__a")
            if not link_tag:
                continue

            title = link_tag.get_text(strip=True)
            url = link_tag.get("href", "")

            snippet_tag = soup.find("a", class_="result__snippet")
            snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

            if title and url:
                results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                })
        except Exception as e:
            logger.debug("Failed to parse result chunk: %s", e)
            continue

    return results


async def search_ddg(query: str) -> dict:
    """Search DuckDuckGo asynchronously.

    Returns:
        dict with keys: query, results (list), total, engine, error
    """
    result = {
        "query": query,
        "results": [],
        "total": 0,
        "engine": "duckduckgo",
        "error": None,
    }

    for attempt in range(MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(
                timeout=DEFAULT_TIMEOUT,
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                response = await client.post(
                    DDG_URL,
                    data={"q": query, "b": ""},
                )
                response.raise_for_status()
                results = parse_ddg_html(response.text)
                result["results"] = results
                result["total"] = len(results)
                return result

        except httpx.TimeoutException:
            logger.warning("DDG search timeout (attempt %d/%d)", attempt + 1, MAX_RETRIES + 1)
            if attempt == MAX_RETRIES:
                result["error"] = "Search request timed out"
        except httpx.HTTPStatusError as e:
            logger.warning("DDG HTTP error %s (attempt %d/%d)", e.response.status_code, attempt + 1, MAX_RETRIES + 1)
            if attempt == MAX_RETRIES:
                result["error"] = f"Search returned status {e.response.status_code}"
        except Exception as e:
            logger.error("DDG search error: %s", e)
            if attempt == MAX_RETRIES:
                result["error"] = str(e)

    return result


async def search_multi(query: str, engines: Optional[list[str]] = None) -> dict:
    """Query multiple search engines and aggregate results.

    Args:
        query: The search query string.
        engines: List of engine names. Defaults to ["duckduckgo"].

    Returns:
        dict with keys: query, results (merged list), total, engines (list), error
    """
    if engines is None:
        engines = ["duckduckgo"]

    all_results = []
    errors = []
    engines_used = []

    engine_map = {
        "duckduckgo": search_ddg,
    }

    for engine_name in engines:
        engine_func = engine_map.get(engine_name)
        if engine_func is None:
            errors.append(f"Unknown engine: {engine_name}")
            continue

        engine_result = await engine_func(query)
        engines_used.append(engine_name)

        if engine_result.get("error"):
            errors.append(f"{engine_name}: {engine_result['error']}")
        else:
            all_results.extend(engine_result.get("results", []))

    seen_urls = set()
    unique_results = []
    for r in all_results:
        url = r.get("url", "")
        if url not in seen_urls:
            seen_urls.add(url)
            unique_results.append(r)

    return {
        "query": query,
        "results": unique_results,
        "total": len(unique_results),
        "engines": engines_used,
        "error": "; ".join(errors) if errors else None,
    }
