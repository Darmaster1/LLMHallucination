"""
Hallucination Scorer
--------------------
Aggregates per-claim verdicts into an overall hallucination score
and assigns human-readable badges to each claim.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Literal

Badge = Literal["VERIFIED", "UNCERTAIN", "HALLUCINATION"]


@dataclass
class ScoredClaim:
    """Claim enriched with a verification verdict and badge."""
    text: str
    claim_type: str
    confidence: float          # 0–1, higher = more likely verified
    badge: Badge
    evidence_snippets: List[str]
    evidence_urls: List[str]
    explanation: str


@dataclass
class HallucinationReport:
    """Full report for one LLM response."""
    prompt: str
    llm_answer: str
    model_name: str
    overall_score: float       # 0 = no hallucinations, 1 = all hallucinated
    num_claims: int
    num_verified: int
    num_uncertain: int
    num_hallucinated: int
    scored_claims: List[ScoredClaim]

    @property
    def risk_level(self) -> str:
        if self.overall_score < 0.2:
            return "LOW"
        if self.overall_score < 0.5:
            return "MEDIUM"
        return "HIGH"


class HallucinationScorer:
    """
    Produces a HallucinationReport from per-claim verification results.

    Parameters
    ----------
    verified_threshold : float
        Confidence at or above this value → VERIFIED.
    uncertain_threshold : float
        Confidence below this value → HALLUCINATION; between → UNCERTAIN.
    """

    def __init__(
        self,
        verified_threshold: float = 0.65,
        uncertain_threshold: float = 0.35,
    ) -> None:
        self.verified_threshold = verified_threshold
        self.uncertain_threshold = uncertain_threshold

    def score(
        self,
        prompt: str,
        llm_answer: str,
        model_name: str,
        claim_verification_results: List[dict],
    ) -> HallucinationReport:
        """
        Parameters
        ----------
        claim_verification_results : list of dicts with keys:
            - text: str
            - claim_type: str
            - confidence: float
            - evidence_snippets: list[str]
            - evidence_urls: list[str]
        """
        scored: List[ScoredClaim] = []
        for res in claim_verification_results:
            conf = float(res.get("confidence", 0.5))
            badge = self._badge(conf)
            scored.append(
                ScoredClaim(
                    text=res["text"],
                    claim_type=res.get("claim_type", "factual"),
                    confidence=round(conf, 3),
                    badge=badge,
                    evidence_snippets=res.get("evidence_snippets", []),
                    evidence_urls=res.get("evidence_urls", []),
                    explanation=self._explain(badge, conf, res.get("evidence_snippets", [])),
                )
            )

        num_verified = sum(1 for s in scored if s.badge == "VERIFIED")
        num_uncertain = sum(1 for s in scored if s.badge == "UNCERTAIN")
        num_hallucinated = sum(1 for s in scored if s.badge == "HALLUCINATION")
        n = len(scored) or 1

        # Overall score: weighted average of (1 - confidence)
        weights = {"HALLUCINATION": 1.0, "UNCERTAIN": 0.5, "VERIFIED": 0.0}
        overall_score = sum(weights[s.badge] * (1 - s.confidence) for s in scored) / n

        return HallucinationReport(
            prompt=prompt,
            llm_answer=llm_answer,
            model_name=model_name,
            overall_score=round(overall_score, 3),
            num_claims=n,
            num_verified=num_verified,
            num_uncertain=num_uncertain,
            num_hallucinated=num_hallucinated,
            scored_claims=scored,
        )

    # ------------------------------------------------------------------

    def _badge(self, confidence: float) -> Badge:
        if confidence >= self.verified_threshold:
            return "VERIFIED"
        if confidence < self.uncertain_threshold:
            return "HALLUCINATION"
        return "UNCERTAIN"

    @staticmethod
    def _explain(badge: Badge, confidence: float, snippets: List[str]) -> str:
        if badge == "VERIFIED":
            src = f' Matching evidence: "{snippets[0][:120]}..."' if snippets else ""
            return f"Claim supported with {confidence:.0%} confidence.{src}"
        if badge == "UNCERTAIN":
            return (
                f"Partial or ambiguous evidence found (confidence {confidence:.0%}). "
                "Could not conclusively verify or refute."
            )
        return (
            f"No reliable evidence found to support this claim "
            f"(confidence {confidence:.0%}). Likely hallucination."
        )
