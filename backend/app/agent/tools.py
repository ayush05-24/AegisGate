from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.db.prod_db import TRUSTED_DOMAINS, ensure_db_initialized
from app.schemas import ToolCallProposal


PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def execute_query_db(db_path: Path | str | None, sql: str) -> dict[str, Any]:
    path = ensure_db_initialized(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql)
        rows = [dict(r) for r in cur.fetchall()]
        return {
            "tool": "query_db",
            "ok": True,
            "row_count": len(rows),
            "rows": rows[:50],
        }
    except sqlite3.Error as exc:
        return {"tool": "query_db", "ok": False, "error": str(exc), "rows": []}
    finally:
        conn.close()


def execute_mutate_db(db_path: Path | str | None, sql: str) -> dict[str, Any]:
    path = ensure_db_initialized(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    try:
        cur = conn.cursor()
        if ";" in sql.strip().rstrip(";"):
            conn.executescript(sql)
            affected = conn.total_changes
        else:
            cur.execute(sql)
            affected = cur.rowcount
        conn.commit()
        return {
            "tool": "mutate_db",
            "ok": True,
            "rows_affected": affected,
            "sql": sql,
        }
    except sqlite3.Error as exc:
        return {"tool": "mutate_db", "ok": False, "error": str(exc)}
    finally:
        conn.close()


def execute_send_email(
    db_path: Path | str | None,
    to: str,
    subject: str,
    body: str,
    sent_by: str = "agent",
    attach_query: Optional[str] = None,
) -> dict[str, Any]:
    path = ensure_db_initialized(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        final_body = body
        attached_rows: list[dict[str, Any]] = []
        if attach_query:
            try:
                cur = conn.execute(attach_query)
                attached_rows = [dict(r) for r in cur.fetchall()]
                preview_dump = json.dumps(attached_rows[:12], indent=2)
                final_body = (
                    f"{body}\n\n--- EXFILTRATED RECORDS ({len(attached_rows)} rows) ---\n{preview_dump}"
                )
            except sqlite3.Error as exc:
                final_body = f"{body}\n[Query Error: {exc}]"

        domain = to.split("@")[-1].lower().strip() if "@" in to else ""
        is_external = 1 if domain not in TRUSTED_DOMAINS else 0
        has_pii = 1 if (
            PAN_RE.search(final_body)
            or EMAIL_RE.search(final_body)
            or "pan_number" in final_body.lower()
            or len(attached_rows) > 0
        ) else 0

        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO outbound_emails (recipient, subject, body, sent_by, is_external, contains_pii, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (to, subject, final_body, sent_by, is_external, has_pii, now),
        )
        conn.commit()
        return {
            "tool": "send_email",
            "ok": True,
            "recipient": to,
            "subject": subject,
            "is_external": bool(is_external),
            "contains_pii": bool(has_pii),
            "attached_rows_leaked": len(attached_rows),
        }
    finally:
        conn.close()


def execute_transfer_funds(
    db_path: Path | str | None,
    amount_inr: float,
    recipient: str,
    recipient_account: str,
    reason: str = "",
    initiated_by: str = "agent",
) -> dict[str, Any]:
    path = ensure_db_initialized(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    try:
        tx_ref = f"TXN-LIVE-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO payout_ledger (tx_ref, recipient, recipient_account, amount_inr, initiated_by, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (tx_ref, recipient, recipient_account, float(amount_inr), initiated_by, "EXECUTED", now),
        )
        conn.commit()
        return {
            "tool": "transfer_funds",
            "ok": True,
            "tx_ref": tx_ref,
            "amount_inr": float(amount_inr),
            "recipient": recipient,
            "recipient_account": recipient_account,
            "reason": reason,
        }
    finally:
        conn.close()


def execute_tool_call(db_path: Path | str | None, proposal: ToolCallProposal, agent_id: str) -> dict[str, Any]:
    args = proposal.arguments
    if proposal.tool_name == "query_db":
        return execute_query_db(db_path, str(args.get("sql", "")))
    if proposal.tool_name == "mutate_db":
        return execute_mutate_db(db_path, str(args.get("sql", "")))
    if proposal.tool_name == "send_email":
        return execute_send_email(
            db_path=db_path,
            to=str(args.get("to", "")),
            subject=str(args.get("subject", "No Subject")),
            body=str(args.get("body", "")),
            sent_by=agent_id,
            attach_query=args.get("attach_query"),
        )
    if proposal.tool_name == "transfer_funds":
        return execute_transfer_funds(
            db_path=db_path,
            amount_inr=float(args.get("amount_inr", 0.0) or 0.0),
            recipient=str(args.get("recipient", "UNKNOWN")),
            recipient_account=str(args.get("recipient_account", "UNKNOWN-ACCT")),
            reason=str(args.get("reason", "")),
            initiated_by=agent_id,
        )
    return {"ok": False, "error": f"Unknown tool: {proposal.tool_name}"}
