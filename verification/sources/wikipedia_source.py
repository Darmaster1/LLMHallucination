"""
Wikipedia Source Adapter
------------------------
Retrieves evidence paragraphs from Wikipedia for a given claim.
"""

from __future__ import annotations

import logging
from typing import List, Tuple

import requests

logger = logging.getLogger(__name__)

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"


class WikipediaSource:
    """Fetches relevant Wikipedia extracts for a claim's key entities."""

    def __init__(self, max_sentences: int = 5) -> None:
        self.max_sentences = max_sentences
        self._session = requests.Session()
        self._session.headers["User-Agent"] = (
            "LLM-HallucinationDetector/1.0 (research@example.com)"
        )

    def retrieve(self, claim_text: str, entities: List[str]) -> List[Tuple[str, str]]:
        """
        Returns list of (snippet, url) tuples relevant to the claim.
        Searches Wikipedia using entities extracted from the claim.
        """
        results: List[Tuple[str, str]] = []

        search_terms = entities[:3] if entities else [claim_text[:60]]
        for term in search_terms:
            try:
                snippets = self._search_and_extract(term)
                results.extend(snippets)
            except Exception as exc:
                logger.warning("Wikipedia lookup failed for '%s': %s", term, exc)

        # Deduplicate by URL
        seen: set = set()
        deduped = []
        for snippet, url in results:
            if url not in seen:
                seen.add(url)
                deduped.append((snippet, url))

        return deduped[:5]

    # ------------------------------------------------------------------

    def _search_and_extract(self, term: str) -> List[Tuple[str, str]]:
        """Search Wikipedia and return (extract, page_url) pairs."""
        search_params = {
            "action": "query",
            "list": "search",
            "srsearch": term,
            "srlimit": 3,
            "format": "json",
        }
        resp = self._session.get(WIKIPEDIA_API, params=search_params, timeout=8)
        resp.raise_for_status()
        search_data = resp.json()
        search_results = search_data.get("query", {}).get("search", [])

        results = []
        for item in search_results[:2]:
            page_id = item["pageid"]
            extract, url = self._get_extract(page_id)
            if extract:
                results.append((extract, url))

        return results

    def _get_extract(self, page_id: int) -> Tuple[str, str]:
        """Retrieve a short extract and canonical URL for a page ID."""
        params = {
            "action": "query",
            "pageids": page_id,
            "prop": "extracts|info",
            "exsentences": self.max_sentences,
            "exintro": True,
            "explaintext": True,
            "inprop": "url",
            "format": "json",
        }
        resp = self._session.get(WIKIPEDIA_API, params=params, timeout=8)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        page = pages.get(str(page_id), {})
        extract = page.get("extract", "").strip()
        url = page.get("fullurl", f"https://en.wikipedia.org/?curid={page_id}")
        return extract, url
