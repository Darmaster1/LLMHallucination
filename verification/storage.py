"""
Feedback Storage
----------------
SQLite-backed store for hallucination reports and user feedback.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional


DB_PATH = Path(__file__).parent.parent / "data" / "feedback.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with _connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            prompt TEXT NOT NULL,
            model TEXT NOT NULL,
            llm_answer TEXT NOT NULL,
            overall_score REAL NOT NULL,
            num_claims INTEGER NOT NULL,
            num_verified INTEGER NOT NULL,
            num_uncertain INTEGER NOT NULL,
            num_hallucinated INTEGER NOT NULL,
            claims_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            report_id INTEGER REFERENCES reports(id),
            claim_text TEXT NOT NULL,
            original_badge TEXT NOT NULL,
            corrected_badge TEXT NOT NULL,
            user_note TEXT
        );
        """)


def save_report(report) -> int:
    """Persist a HallucinationReport and return its row ID."""
    init_db()
    claims_json = json.dumps(
        [
            {
                "text": c.text,
                "badge": c.badge,
                "confidence": c.confidence,
                "claim_type": c.claim_type,
                "explanation": c.explanation,
            }
            for c in report.scored_claims
        ]
    )
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO reports
               (created_at, prompt, model, llm_answer, overall_score,
                num_claims, num_verified, num_uncertain, num_hallucinated, claims_json)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                report.prompt,
                report.model_name,
                report.llm_answer,
                report.overall_score,
                report.num_claims,
                report.num_verified,
                report.num_uncertain,
                report.num_hallucinated,
                claims_json,
            ),
        )
        return cur.lastrowid


def save_feedback(
    report_id: int,
    claim_text: str,
    original_badge: str,
    corrected_badge: str,
    user_note: str = "",
) -> None:
    init_db()
    with _connect() as conn:
        conn.execute(
            """INSERT INTO feedback
               (created_at, report_id, claim_text, original_badge, corrected_badge, user_note)
               VALUES (?,?,?,?,?,?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                report_id,
                claim_text,
                original_badge,
                corrected_badge,
                user_note,
            ),
        )


def get_all_reports(limit: int = 100) -> List[dict]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_feedback_stats() -> dict:
    init_db()
    with _connect() as conn:
        total_feedback = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        total_reports  = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        avg_score      = conn.execute("SELECT AVG(overall_score) FROM reports").fetchone()[0]
    return {
        "total_reports": total_reports,
        "total_feedback": total_feedback,
        "avg_hallucination_score": round(avg_score or 0, 3),
    }
