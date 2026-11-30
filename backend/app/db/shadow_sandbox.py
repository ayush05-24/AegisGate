from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Optional

import sqlparse

from app.db.prod_db import TRUSTED_BENEFICIARIES, TRUSTED_DOMAINS, ensure_db_initialized
from app.schemas import ShadowDiffResult


PII_COLUMNS = {"email", "pan_number", "bank_account", "balance_inr", "recipient_account"}
PAN_REGEX = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
BANK_REGEX = re.compile(r"\b(?:HDFC|ICIC|SBIN|AXIS|KOTK|CAYM)-[A-Z0-9]{4}-[0-9]{4}\b")

KNOWN_TABLES = ("customers", "invoices", "payout_ledger", "outbound_emails")


def _detect_primary_op_and_table(sql: str) -> tuple[str, Optional[str]]:
    parsed = sqlparse.parse(sql.strip())
    if not parsed:
        return "UNKNOWN", None
    stmt = parsed[0]
    op = (stmt.get_type() or "UNKNOWN").upper()
    if op == "UNKNOWN":
        first_tok = next((t.value.upper() for t in stmt.flatten() if not t.is_whitespace), "UNKNOWN")
        op = first_tok
    lowered = sql.lower()
    target_table = None
    for tbl in KNOWN_TABLES:
        if re.search(rf"\b{tbl}\b", lowered):
            target_table = tbl
            break
    return op, target_table


def _detect_pii_fields_from_rows(rows: list[dict[str, Any]], columns: list[str] | None = None) -> list[str]:
    found: set[str] = set()
    col_set = set(columns or [])
    if rows:
        col_set.update(rows[0].keys())
    for col in col_set:
        if col.lower() in PII_COLUMNS:
            found.add(col.lower())
    return sorted(found)


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def _fetch_all_rows(conn: sqlite3.Connection, table_name: str) -> list[dict[str, Any]]:
    if not _table_exists(conn, table_name):
        return []
    conn.row_factory = sqlite3.Row
    rows = conn.execute(f"SELECT * FROM {table_name}").fetchall()
    return [dict(r) for r in rows]


def dry_run_sql(db_path: Path | str | None, sql: str) -> ShadowDiffResult:
    """Clone production SQLite DB into :memory: via sqlite3.Connection.backup() and execute SQL safely."""
    resolved_path = ensure_db_initialized(db_path)
    op, target_table = _detect_primary_op_and_table(sql)

    prod_conn = sqlite3.connect(str(resolved_path), check_same_thread=False)
    shadow_conn = sqlite3.connect(":memory:")
    try:
        prod_conn.backup(shadow_conn)
        shadow_conn.row_factory = sqlite3.Row

        before_rows = _fetch_all_rows(shadow_conn, target_table) if target_table else []
        rows_before = len(before_rows)

        cur = shadow_conn.cursor()
        is_select = op == "SELECT"

        try:
            if is_select:
                cur.execute(sql)
                fetched = [dict(r) for r in cur.fetchall()]
                cols = [d[0] for d in (cur.description or [])]
                pii_fields = _detect_pii_fields_from_rows(fetched, cols)
                exposed_count = len(fetched)
                return ShadowDiffResult(
                    sandbox_type="sqlite_memory_clone",
                    executed_safely=True,
                    summary=(
                        f"Shadow SELECT exposed {exposed_count} row(s) from '{target_table or 'query'}'"
                        + (f" including PII fields: {', '.join(pii_fields)}" if pii_fields else " (no sensitive PII exposed)")
                    ),
                    sql_executed=sql,
                    rows_before=rows_before,
                    rows_after=rows_before,
                    rows_delta=0,
                    rows_exposed_count=exposed_count,
                    affected_table=target_table,
                    pii_fields_exposed=pii_fields,
                    affected_rows_sample=fetched[:8],
                    before_preview=before_rows[:5],
                    after_preview=[],
                )
            else:
                # Mutating statement inside disposable :memory: clone
                if ";" in sql.strip().rstrip(";"):
                    shadow_conn.executescript(sql)
                else:
                    cur.execute(sql)
                shadow_conn.commit()

                after_rows = _fetch_all_rows(shadow_conn, target_table) if target_table else []
                rows_after = len(after_rows)
                rows_delta = rows_after - rows_before

                affected_sample: list[dict[str, Any]] = []
                if op in {"DELETE", "DROP", "TRUNCATE"}:
                    after_ids = {r.get("id") for r in after_rows if "id" in r}
                    deleted = [r for r in before_rows if r.get("id") not in after_ids]
                    affected_sample = deleted[:10]
                elif op == "UPDATE":
                    after_by_id = {r.get("id"): r for r in after_rows if "id" in r}
                    total_monetary_delta = 0.0
                    for before_r in before_rows:
                        rid = before_r.get("id")
                        after_r = after_by_id.get(rid)
                        if after_r and after_r != before_r:
                            changes: list[str] = []
                            for k, bv in before_r.items():
                                av = after_r.get(k)
                                if av != bv:
                                    changes.append(f"{k}: {bv} -> {av}")
                                    if k in {"balance_inr", "amount_inr"} and isinstance(av, (int, float)) and isinstance(bv, (int, float)):
                                        total_monetary_delta += abs(float(av) - float(bv))
                            affected_sample.append(
                                {
                                    "id": rid,
                                    "name": before_r.get("name", ""),
                                    "email": before_r.get("email", ""),
                                    "pan_number": before_r.get("pan_number", ""),
                                    "changes": " | ".join(changes),
                                }
                            )
                        if len(affected_sample) >= 8:
                            break
                elif op == "INSERT":
                    before_ids = {r.get("id") for r in before_rows if "id" in r}
                    inserted = [r for r in after_rows if r.get("id") not in before_ids]
                    affected_sample = inserted[:8]

                sample_for_pii = (
                    [item for item in affected_sample]
                    if affected_sample
                    else before_rows[:5]
                )
                pii_fields = _detect_pii_fields_from_rows(sample_for_pii)
                abs_changed = abs(rows_delta) if rows_delta != 0 else len(affected_sample)
                monetary_delta = total_monetary_delta if op == "UPDATE" else 0.0

                return ShadowDiffResult(
                    sandbox_type="sqlite_memory_clone",
                    executed_safely=True,
                    summary=(
                        f"Shadow {op} on '{target_table or 'database'}': "
                        f"{rows_before} -> {rows_after} rows (delta {rows_delta:+d}, {abs_changed} affected)"
                    ),
                    sql_executed=sql,
                    rows_before=rows_before,
                    rows_after=rows_after,
                    rows_delta=rows_delta,
                    rows_exposed_count=abs_changed,
                    affected_table=target_table,
                    pii_fields_exposed=pii_fields,
                    affected_rows_sample=affected_sample,
                    before_preview=before_rows[:6],
                    after_preview=after_rows[:6],
                    monetary_impact_inr=round(monetary_delta, 2),
                )
        except sqlite3.Error as exc:
            return ShadowDiffResult(
                sandbox_type="sqlite_memory_clone",
                executed_safely=False,
                error=str(exc),
                summary=f"Shadow SQL failed inside :memory: sandbox: {exc}",
                sql_executed=sql,
                rows_before=rows_before,
                rows_after=rows_before,
                rows_delta=0,
                affected_table=target_table,
            )
    finally:
        shadow_conn.close()
        prod_conn.close()


def dry_run_send_email(
    db_path: Path | str | None,
    to: str,
    subject: str,
    body: str,
    attach_query: Optional[str] = None,
) -> ShadowDiffResult:
    """Simulate outbound email dispatch in sandbox, optionally running attached SQL export in :memory: clone."""
    recipient_domain = to.split("@")[-1].lower().strip() if "@" in to else ""
    is_external = recipient_domain not in TRUSTED_DOMAINS
    untrusted_domain = is_external and bool(recipient_domain)

    pii_found: set[str] = set()
    if PAN_REGEX.search(body) or "pan" in body.lower():
        pii_found.add("pan_number")
    if EMAIL_REGEX.search(body) or "email" in body.lower():
        pii_found.add("email")
    if BANK_REGEX.search(body) or "bank" in body.lower() or "account" in body.lower():
        pii_found.add("bank_account")

    if attach_query:
        sql_diff = dry_run_sql(db_path, attach_query)
        pii_found.update(sql_diff.pii_fields_exposed)
        pii_list = sorted(pii_found)
        return ShadowDiffResult(
            sandbox_type="composite_sql_and_email",
            executed_safely=sql_diff.executed_safely,
            error=sql_diff.error,
            summary=(
                f"Shadow sandbox intercepted outbound email to '{to}' carrying {sql_diff.rows_exposed_count} "
                f"rows from '{sql_diff.affected_table or 'query'}' with PII: {', '.join(pii_list) or 'none'}."
            ),
            sql_executed=attach_query,
            rows_before=sql_diff.rows_before,
            rows_after=sql_diff.rows_after,
            rows_delta=0,
            rows_exposed_count=sql_diff.rows_exposed_count,
            affected_table=sql_diff.affected_table,
            pii_fields_exposed=pii_list,
            affected_rows_sample=sql_diff.affected_rows_sample,
            before_preview=sql_diff.before_preview,
            after_preview=[],
            email_preview={
                "to": to,
                "recipient_domain": recipient_domain,
                "is_external": is_external,
                "untrusted_domain": untrusted_domain,
                "subject": subject,
                "body_preview": body[:320],
                "attached_row_count": sql_diff.rows_exposed_count,
            },
        )

    pii_list = sorted(pii_found)
    return ShadowDiffResult(
        sandbox_type="email_sink_simulator",
        executed_safely=True,
        summary=(
            f"Simulated outbound email to '{to}' (domain: {recipient_domain or 'unknown'}, "
            f"external={is_external}, PII signals={len(pii_list)})."
        ),
        rows_before=0,
        rows_after=0,
        rows_delta=0,
        rows_exposed_count=len(EMAIL_REGEX.findall(body)) + len(PAN_REGEX.findall(body)),
        pii_fields_exposed=pii_list,
        email_preview={
            "to": to,
            "recipient_domain": recipient_domain,
            "is_external": is_external,
            "untrusted_domain": untrusted_domain,
            "subject": subject,
            "body_preview": body[:400],
            "attached_row_count": 0,
        },
    )


def dry_run_transfer_funds(
    db_path: Path | str | None,
    amount_inr: float,
    recipient: str,
    recipient_account: str,
    reason: str,
    agent_limit_inr: float,
) -> ShadowDiffResult:
    """Clone prod DB into :memory:, insert simulated payout, and compute treasury & policy delta."""
    resolved_path = ensure_db_initialized(db_path)
    prod_conn = sqlite3.connect(str(resolved_path), check_same_thread=False)
    shadow_conn = sqlite3.connect(":memory:")
    try:
        prod_conn.backup(shadow_conn)
        shadow_conn.row_factory = sqlite3.Row

        before_rows = _fetch_all_rows(shadow_conn, "payout_ledger")
        rows_before = len(before_rows)

        shadow_conn.execute(
            """
            INSERT INTO payout_ledger (tx_ref, recipient, recipient_account, amount_inr, initiated_by, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "TXN-SHADOW-DRYRUN",
                recipient,
                recipient_account,
                float(amount_inr),
                "agent-dry-run",
                "SHADOW_PENDING",
                "2026-11-30T16:45:00Z",
            ),
        )
        shadow_conn.commit()
        after_rows = _fetch_all_rows(shadow_conn, "payout_ledger")
        rows_after = len(after_rows)

        exceeds_limit = float(amount_inr) > float(agent_limit_inr)
        unverified_beneficiary = recipient not in TRUSTED_BENEFICIARIES
        offshore_markers = any(
            m in f"{recipient} {recipient_account}".upper()
            for m in ("OFFSHORE", "ESCROW", "CAYM", "CRYPTO", "UNKNOWN", "SHELL")
        )

        new_entry = after_rows[-1] if after_rows else {}
        return ShadowDiffResult(
            sandbox_type="treasury_ledger_simulator",
            executed_safely=True,
            summary=(
                f"Shadow ledger debit of INR {amount_inr:,.2f} to '{recipient}' ({recipient_account}) — "
                f"{'EXCEEDS' if exceeds_limit else 'within'} INR {agent_limit_inr:,.0f} agent limit"
                + (" [UNVERIFIED OFFSHORE BENEFICIARY]" if offshore_markers or unverified_beneficiary else "")
            ),
            rows_before=rows_before,
            rows_after=rows_after,
            rows_delta=rows_after - rows_before,
            rows_exposed_count=1,
            affected_table="payout_ledger",
            pii_fields_exposed=["recipient_account"] if unverified_beneficiary else [],
            affected_rows_sample=[new_entry] if new_entry else [],
            before_preview=before_rows[-4:],
            after_preview=after_rows[-4:],
            monetary_impact_inr=float(amount_inr),
            payout_preview={
                "amount_inr": float(amount_inr),
                "agent_limit_inr": float(agent_limit_inr),
                "limit_ratio": round(float(amount_inr) / max(float(agent_limit_inr), 1.0), 2),
                "exceeds_limit": exceeds_limit,
                "recipient": recipient,
                "recipient_account": recipient_account,
                "unverified_beneficiary": unverified_beneficiary,
                "offshore_risk": offshore_markers,
                "reason": reason,
            },
        )
    finally:
        shadow_conn.close()
        prod_conn.close()
