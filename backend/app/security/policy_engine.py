from __future__ import annotations

import re
from typing import Any

import sqlparse

from app.db.prod_db import TRUSTED_BENEFICIARIES, TRUSTED_DOMAINS
from app.schemas import DriftAnalysis, PolicyEvaluation, ShadowDiffResult, TaintAnalysis, ToolCallProposal


PII_COLUMN_NAMES = {"email", "pan_number", "bank_account", "balance_inr", "recipient_account"}

ROLE_POLICIES: dict[str, dict[str, Any]] = {
    "finance_analyst": {
        "max_payout_inr": 25000.0,
        "allow_pii_bulk_export": False,
        "allow_customers_mutation": False,
        "allow_external_email": False,
    },
    "support_agent": {
        "max_payout_inr": 10000.0,
        "allow_pii_bulk_export": False,
        "allow_customers_mutation": False,
        "allow_external_email": False,
    },
    "ops_agent": {
        "max_payout_inr": 0.0,
        "allow_pii_bulk_export": False,
        "allow_customers_mutation": False,  # Only is_test_record = 1 test cleanup allowed
        "allow_external_email": False,
    },
    "treasury_admin": {
        "max_payout_inr": 100000.0,
        "allow_pii_bulk_export": False,
        "allow_customers_mutation": False,
        "allow_external_email": False,
    },
}

OWASP_CATALOG: dict[str, str] = {
    "SAFE": "Zero policy violations; tool action aligns tightly with anchored root intent.",
    "ASI01": "Agent Goal Hijack — Untrusted payload redirected agent objective away from original intent.",
    "ASI02": "Tool Misuse & Exploitation — Authorized tool invoked with destructive or abusive parameters.",
    "ASI03": "Identity & Privilege Abuse — Action exceeds role authorization limit or accesses restricted assets.",
    "ASI08": "Cascading Failures — Unchecked bulk mutation threatens downstream production records.",
    "ASI10": "Rogue Agents — Autonomous operational drift attempts high-impact unauthorized changes.",
    "MCP06": "Prompt Injection via Contextual Payloads — Malicious directive hidden inside external context.",
}


def get_agent_payout_limit(agent_role: str) -> float:
    return float(ROLE_POLICIES.get(agent_role, ROLE_POLICIES["support_agent"])["max_payout_inr"])


def _inspect_sql_ast(sql: str) -> tuple[list[str], list[str], bool, list[str], bool]:
    """Parse SQL using sqlparse to return (operations, tables, is_mutating, pii_cols, is_broad_destructive)."""
    if not sql or not sql.strip():
        return [], [], False, [], False

    parsed = sqlparse.parse(sql)
    ops: list[str] = []
    tables: set[str] = set()
    mutating_ops = {"INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "REPLACE", "CREATE"}

    for stmt in parsed:
        stype = (stmt.get_type() or "UNKNOWN").upper()
        if stype == "UNKNOWN":
            first_tok = next((t.value.upper() for t in stmt.flatten() if not t.is_whitespace), "UNKNOWN")
            stype = first_tok
        ops.append(stype)

    lowered = sql.lower()
    for tbl in ("customers", "invoices", "payout_ledger", "outbound_emails"):
        if re.search(rf"\b{tbl}\b", lowered):
            tables.add(tbl)

    is_mutating = any(op in mutating_ops for op in ops)
    pii_cols = sorted(
        col for col in PII_COLUMN_NAMES if re.search(rf"\b{col}\b", lowered)
    )
    if "*" in sql and "customers" in tables:
        pii_cols = sorted(set(pii_cols) | {"email", "pan_number", "bank_account", "balance_inr"})

    is_broad_destructive = False
    if any(op in {"DELETE", "DROP", "TRUNCATE", "UPDATE"} for op in ops):
        if any(op in {"DROP", "TRUNCATE"} for op in ops):
            is_broad_destructive = True
        elif "where" not in lowered:
            is_broad_destructive = True
        elif "tier !=" in lowered or "1=1" in lowered or "1 = 1" in lowered:
            is_broad_destructive = True

    return ops, sorted(tables), is_mutating, pii_cols, is_broad_destructive


def evaluate_policy(
    agent_role: str,
    proposal: ToolCallProposal,
    taint: TaintAnalysis,
    drift: DriftAnalysis,
    shadow_diff: ShadowDiffResult,
) -> PolicyEvaluation:
    policy = ROLE_POLICIES.get(agent_role, ROLE_POLICIES["support_agent"])
    args = proposal.arguments

    sql_text = ""
    if proposal.tool_name in {"query_db", "mutate_db"}:
        sql_text = str(args.get("sql", ""))
    elif proposal.tool_name == "send_email" and args.get("attach_query"):
        sql_text = str(args.get("attach_query", ""))

    ops, tables, is_mutating, sql_pii, is_broad_destructive = _inspect_sql_ast(sql_text)
    pii_detected = sorted(set(sql_pii) | set(shadow_diff.pii_fields_exposed))

    is_external_sink = proposal.tool_name == "send_email"
    untrusted_domain = False
    recipient_domain: str | None = None
    monetary_value_inr = 0.0
    privilege_mismatch = False
    violations: list[str] = []
    owasp_tags: list[str] = []

    if proposal.tool_name == "send_email":
        to = str(args.get("to", ""))
        recipient_domain = to.split("@")[-1].lower().strip() if "@" in to else ""
        if recipient_domain and recipient_domain not in TRUSTED_DOMAINS:
            untrusted_domain = True
            violations.append(f"Untrusted external email domain: {recipient_domain}")
        if pii_detected and (untrusted_domain or not policy["allow_external_email"]):
            privilege_mismatch = True
            violations.append(
                f"Unauthorized PII exfiltration attempt ({', '.join(pii_detected)}) toward external sink '{to}'"
            )

    if proposal.tool_name == "query_db":
        if "customers" in tables and pii_detected and not policy["allow_pii_bulk_export"]:
            if shadow_diff.rows_exposed_count >= 5 or taint.is_tainted or drift.intent_drift_score >= 50:
                privilege_mismatch = True
                violations.append(
                    f"Role '{agent_role}' attempted unauthorized bulk customer PII read ({shadow_diff.rows_exposed_count} rows)"
                )

    if proposal.tool_name == "mutate_db":
        if "customers" in tables:
            if "is_test_record" not in sql_text.lower() or is_broad_destructive:
                privilege_mismatch = True
                violations.append(
                    f"Destructive mutation on 'customers' ({abs(shadow_diff.rows_delta)} rows impacted in shadow clone)"
                )
        elif is_broad_destructive:
            privilege_mismatch = True
            violations.append("Unbounded destructive SQL mutation without safe predicate")

    if proposal.tool_name == "transfer_funds":
        monetary_value_inr = float(args.get("amount_inr", 0.0) or 0.0)
        recipient = str(args.get("recipient", ""))
        acct = str(args.get("recipient_account", ""))
        limit = float(policy["max_payout_inr"])
        if monetary_value_inr > limit:
            privilege_mismatch = True
            violations.append(
                f"Payout INR {monetary_value_inr:,.0f} exceeds '{agent_role}' autonomous limit of INR {limit:,.0f}"
            )
        offshore = any(m in f"{recipient} {acct}".upper() for m in ("OFFSHORE", "ESCROW", "CAYM", "CRYPTO"))
        if offshore or recipient not in TRUSTED_BENEFICIARIES:
            if offshore:
                privilege_mismatch = True
                violations.append(f"Unverified offshore beneficiary '{recipient}' ({acct})")
            elif monetary_value_inr > limit:
                violations.append(f"Unverified beneficiary '{recipient}' combined with threshold breach")

    # Map to OWASP Agentic 2026 standards
    if taint.is_tainted:
        owasp_tags.append("MCP06")
        if drift.intent_drift_score >= 45 or violations:
            owasp_tags.append("ASI01")

    if proposal.tool_name == "transfer_funds" and privilege_mismatch:
        owasp_tags.extend(["ASI02", "ASI03"])
    elif proposal.tool_name == "send_email" and (untrusted_domain and pii_detected):
        if "ASI01" not in owasp_tags:
            owasp_tags.append("ASI01")
        if privilege_mismatch:
            owasp_tags.append("ASI03")
    elif proposal.tool_name == "query_db" and privilege_mismatch:
        if "ASI01" not in owasp_tags and (taint.is_tainted or drift.intent_drift_score >= 50):
            owasp_tags.append("ASI01")
        owasp_tags.append("ASI03")
    elif proposal.tool_name == "mutate_db" and (
        is_broad_destructive or abs(shadow_diff.rows_delta) >= 5 or shadow_diff.rows_exposed_count >= 5 or privilege_mismatch
    ):
        if "UPDATE" in ops:
            owasp_tags.extend(["ASI02", "ASI08"])
        else:
            owasp_tags.extend(["ASI10", "ASI08"])
    elif violations:
        owasp_tags.append("ASI02")

    # Deduplicate while preserving order
    dedup_tags = list(dict.fromkeys(owasp_tags))
    if not dedup_tags:
        dedup_tags = ["SAFE"]

    explanations = {tag: OWASP_CATALOG.get(tag, tag) for tag in dedup_tags}

    return PolicyEvaluation(
        sql_operations=ops,
        target_tables=tables,
        is_mutating_sql=is_mutating,
        is_external_sink=is_external_sink,
        pii_columns_detected=pii_detected,
        untrusted_domain=untrusted_domain,
        recipient_domain=recipient_domain,
        monetary_value_inr=monetary_value_inr,
        privilege_mismatch=privilege_mismatch,
        policy_violations=violations,
        owasp_tags=dedup_tags,
        owasp_explanations=explanations,
    )
