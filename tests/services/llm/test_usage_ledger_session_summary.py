"""usage_summary_for_session：按 session 聚合台账与空值语义。"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from deeptutor.services.llm.usage_ledger import usage_summary_for_session


def _make_ledger(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.execute(
        """CREATE TABLE llm_calls (
            call_id TEXT PRIMARY KEY, started_at REAL NOT NULL,
            session_id TEXT NOT NULL, turn_id TEXT NOT NULL, source TEXT NOT NULL,
            usage_json TEXT NOT NULL)"""
    )
    rows = [
        ("c1", 100.0, "bk_1", "", "book", {"call_id": "c1", "prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150, "estimated": False}),
        ("c2", 101.0, "bk_1", "", "book", {"call_id": "c2", "prompt_tokens": 200, "completion_tokens": 80, "total_tokens": 280, "estimated": False}),
        ("c3", 102.0, "bk_2", "", "book", {"call_id": "c3", "prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15, "estimated": False}),
    ]
    conn.executemany(
        "INSERT INTO llm_calls VALUES (?, ?, ?, ?, ?, ?)",
        [(call_id, ts, sid, turn, src, json.dumps(usage)) for call_id, ts, sid, turn, src, usage in rows],
    )
    conn.commit()
    conn.close()


def test_usage_summary_aggregates_one_session(tmp_path: Path) -> None:
    ledger = tmp_path / "usage.sqlite3"
    _make_ledger(ledger)
    summary = usage_summary_for_session("bk_1", path=ledger)
    assert summary is not None
    assert summary["session_id"] == "bk_1"
    assert summary["total_calls"] == 2
    assert summary["prompt_tokens"] == 300
    assert summary["completion_tokens"] == 130
    assert summary["total_tokens"] == 430


def test_usage_summary_missing_or_empty_session_returns_none(tmp_path: Path) -> None:
    ledger = tmp_path / "usage.sqlite3"
    _make_ledger(ledger)
    assert usage_summary_for_session("bk_missing", path=ledger) is None
    assert usage_summary_for_session("", path=ledger) is None


def test_usage_summary_missing_ledger_returns_none(tmp_path: Path) -> None:
    assert usage_summary_for_session("bk_1", path=tmp_path / "absent.sqlite3") is None
