"""
Multi-Source Verifier
---------------------
Orchestrates claim verification across Wikipedia and Wikidata,
computes semantic similarity using Sentence Transformers,
and returns a confidence score per claim.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import numpy as np

logger = logging.getLogger(__name__)

# Lazy import to avoid loading the model at import time
_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


class Verifier:
    """
    Verifies a list of claims against multiple knowledge sources.

    Parameters
    ----------
    sources : list
        Source adapters (WikipediaSource, WikidataSource, …).
        Each must implement .retrieve(claim_text, entities) → list[(snippet, url)].
    similarity_threshold : float
        Cosine similarity above which evidence is considered "matching".
    """

    def __init__(
        self,
        sources: Optional[List] = None,
        similarity_threshold: float = 0.40,
    ) -> None:
        if sources is None:
            from .sources import WikipediaSource, WikidataSource
            sources = [WikipediaSource(), WikidataSource()]
        self.sources = sources
        self.similarity_threshold = similarity_threshold

    def verify_claims(self, claims) -> List[dict]:
        """
        Verify each Claim and return a list of result dicts with:
          - text, claim_type, confidence, evidence_snippets, evidence_urls
        """
        results = []
        for claim in claims:
            result = self._verify_one(claim)
            results.append(result)
        return results

    # ------------------------------------------------------------------

    def _verify_one(self, claim) -> dict:
        evidence_snippets: List[str] = []
        evidence_urls: List[str] = []

        # Gather evidence from all sources
        for source in self.sources:
            try:
                pairs = source.retrieve(claim.text, claim.entities)
                for snippet, url in pairs:
                    if snippet:
                        evidence_snippets.append(snippet)
                        evidence_urls.append(url)
            except Exception as exc:
                logger.warning("Source %s failed: %s", type(source).__name__, exc)

        confidence = self._compute_confidence(claim.text, evidence_snippets)

        return {
            "text": claim.text,
            "claim_type": claim.claim_type,
            "confidence": confidence,
            "evidence_snippets": evidence_snippets[:3],
            "evidence_urls": evidence_urls[:3],
        }

    def _compute_confidence(self, claim_text: str, snippets: List[str]) -> float:
        """
        Compute maximum cosine similarity between the claim and any evidence snippet.
        Falls back to 0.1 if no evidence found.
        """
        if not snippets:
            return 0.10

        try:
            embedder = _get_embedder()
            claim_emb = embedder.encode([claim_text], normalize_embeddings=True)
            snippet_embs = embedder.encode(
                [s[:512] for s in snippets], normalize_embeddings=True
            )
            similarities = np.dot(snippet_embs, claim_emb.T).flatten()
            # Use max similarity + slight boost for multiple corroborating sources
            max_sim = float(similarities.max())
            source_boost = min(len(snippets) * 0.02, 0.10)
            confidence = min(max_sim + source_boost, 1.0)
            return round(confidence, 4)
        except Exception as exc:
            logger.error("Embedding computation failed: %s", exc)
            return 0.20
