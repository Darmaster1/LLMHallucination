"""
Wikidata SPARQL Source Adapter
-------------------------------
Retrieves structured facts from Wikidata for numerical/entity verification.
"""

from __future__ import annotations

import logging
from typing import List, Tuple

import requests

logger = logging.getLogger(__name__)

WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"


class WikidataSource:
    """Queries Wikidata SPARQL endpoint for structured entity facts."""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "LLM-HallucinationDetector/1.0 (research@example.com)",
                "Accept": "application/json",
            }
        )

    def retrieve(self, claim_text: str, entities: List[str]) -> List[Tuple[str, str]]:
        """Return list of (fact_sentence, wikidata_url) for top entity."""
        if not entities:
            return []

        entity_label = entities[0]
        try:
            return self._query_entity(entity_label)
        except Exception as exc:
            logger.warning("Wikidata lookup failed for '%s': %s", entity_label, exc)
            return []

    # ------------------------------------------------------------------

    def _query_entity(self, label: str) -> List[Tuple[str, str]]:
        """Search Wikidata for entity by label, return description facts."""
        sparql = f"""
        SELECT ?item ?itemLabel ?itemDescription WHERE {{
          ?item rdfs:label "{label}"@en .
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
        }}
        LIMIT 3
        """
        resp = self._session.get(
            WIKIDATA_SPARQL,
            params={"query": sparql, "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        bindings = resp.json().get("results", {}).get("bindings", [])

        results = []
        for b in bindings:
            item_url = b.get("item", {}).get("value", "")
            desc = b.get("itemDescription", {}).get("value", "")
            lbl = b.get("itemLabel", {}).get("value", label)
            if desc:
                fact = f"{lbl}: {desc}"
                results.append((fact, item_url))

        return results
