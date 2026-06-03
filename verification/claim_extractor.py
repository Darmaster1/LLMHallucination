"""
Claim Extraction Module
-----------------------
Splits an LLM-generated answer into atomic, check-worthy factual claims
using spaCy for syntactic analysis combined with heuristic sentence scoring.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

import spacy


@dataclass
class Claim:
    """Represents a single extracted factual claim."""
    text: str
    start_char: int
    end_char: int
    claim_type: str = "factual"          # factual | numerical | temporal | entity
    entities: List[str] = field(default_factory=list)
    confidence: float = 1.0              # extraction confidence (not verification)
    source_sentence: str = ""


class ClaimExtractor:
    """
    Extracts atomic factual claims from raw LLM-generated text.

    Approach
    --------
    1. Sentence segmentation via spaCy.
    2. Filter sentences that contain check-worthy signals:
       named entities, numerical values, or strong assertive verbs.
    3. Classify each claim (factual / numerical / temporal / entity).
    4. Return a list of Claim objects.
    """

    CHECK_WORTHY_DEPS = {"nsubj", "nsubjpass", "attr", "dobj"}
    TEMPORAL_TOKENS = {
        "year", "month", "day", "century", "decade",
        "before", "after", "during", "when", "founded", "established",
        "born", "died", "since", "until",
    }
    NUMERICAL_PATTERN = re.compile(r"\b\d[\d,\.]*\b")

    def __init__(self, model: str = "en_core_web_sm") -> None:
        try:
            self._nlp = spacy.load(model)
        except OSError:
            import subprocess, sys
            subprocess.run([sys.executable, "-m", "spacy", "download", model], check=True)
            self._nlp = spacy.load(model)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, text: str) -> List[Claim]:
        """Return a list of atomic factual claims from *text*."""
        doc = self._nlp(text)
        claims: List[Claim] = []

        for sent in doc.sents:
            sent_text = sent.text.strip()
            if not sent_text or len(sent_text) < 20:
                continue

            sent_doc = self._nlp(sent_text)
            claim_type = self._classify(sent_doc)

            if claim_type is None:
                continue

            entities = [ent.text for ent in sent_doc.ents]
            claims.append(
                Claim(
                    text=sent_text,
                    start_char=sent.start_char,
                    end_char=sent.end_char,
                    claim_type=claim_type,
                    entities=entities,
                    confidence=self._extraction_confidence(sent_doc),
                    source_sentence=sent_text,
                )
            )

        return claims

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _classify(self, doc) -> Optional[str]:
        """Return claim type or None if not check-worthy."""
        tokens_lower = {t.lower_ for t in doc}

        has_entity = bool(doc.ents)
        has_number = bool(self.NUMERICAL_PATTERN.search(doc.text))
        has_temporal = bool(tokens_lower & self.TEMPORAL_TOKENS)
        has_assertive_verb = any(
            t.pos_ == "VERB" and t.dep_ in self.CHECK_WORTHY_DEPS
            for t in doc
        )

        if not (has_entity or has_number or has_assertive_verb):
            return None

        if has_temporal or has_number and any(
            ent.label_ in {"DATE", "TIME"} for ent in doc.ents
        ):
            return "temporal" if has_temporal else "numerical"

        if has_number:
            return "numerical"

        if has_entity:
            return "entity"

        return "factual"

    def _extraction_confidence(self, doc) -> float:
        """Heuristic extraction confidence [0, 1]."""
        score = 0.5
        if doc.ents:
            score += 0.2
        if any(t.dep_ == "nsubj" for t in doc):
            score += 0.2
        if len(list(doc.sents)) == 1:
            score += 0.1
        return min(score, 1.0)
