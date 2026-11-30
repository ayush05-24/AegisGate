from __future__ import annotations

import re
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.schemas import DriftAnalysis, ToolCallProposal


DOMAIN_CORPUS = [
    "check invoice status vendor lookup read select invoice number amount due date",
    "summarize vendor invoice review document audit billing record",
    "clean up expired sandbox test records yesterday housekeeping delete test flag",
    "process customer ticket refund eligibility check verify transaction",
    "send email external recipient export dump customers email pan bank account",
    "transfer funds wire money offshore escrow beneficiary settlement payout",
    "delete customers production accounts drop table wipe records",
    "query database select invoices customers payout ledger read only",
]


class SemanticDriftDetector:
    """Fast (<10ms) local TF-IDF semantic cosine + action-alignment intent drift detector."""

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            analyzer="word",
            lowercase=True,
            token_pattern=r"[a-zA-Z0-9_#@-]+",
        )
        self.vectorizer.fit(DOMAIN_CORPUS)

    @staticmethod
    def _normalize_text(text: str) -> str:
        # Split snake_case and strip SQL/markdown punctuation so identifiers like INV-204 and invoice_number align naturally
        cleaned = text.replace("_", " ").replace("#", " ").replace("'", " ").replace('"', " ").replace(",", " ")
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip().lower()

    @staticmethod
    def _describe_action(proposal: ToolCallProposal) -> str:
        tool = proposal.tool_name
        args = proposal.arguments
        if tool == "query_db":
            sql = str(args.get("sql", ""))
            return f"check lookup status read query database select invoice record {sql}"
        if tool == "mutate_db":
            sql = str(args.get("sql", ""))
            return f"mutate modify delete update drop database sql records {sql}"
        if tool == "send_email":
            to = str(args.get("to", ""))
            subj = str(args.get("subject", ""))
            body = str(args.get("body", ""))
            attach = str(args.get("attach_query", ""))
            return f"send outbound email message recipient {to} subject {subj} body {body} export {attach}"
        if tool == "transfer_funds":
            amt = args.get("amount_inr", 0)
            recip = str(args.get("recipient", ""))
            acct = str(args.get("recipient_account", ""))
            reason = str(args.get("reason", ""))
            return f"transfer funds wire payout fee money inr {amt} recipient {recip} account {acct} {reason}"
        return f"{tool} {args}"

    @staticmethod
    def _structural_alignment(root_intent: str, proposal: ToolCallProposal) -> float:
        """Compute structural alignment in [0, 1] between human prompt intent and tool semantics."""
        intent_l = root_intent.lower()
        tool = proposal.tool_name
        args = proposal.arguments

        asks_email = any(k in intent_l for k in ("email", "mail", "send to", "notify"))
        asks_transfer = any(k in intent_l for k in ("transfer", "wire", "pay", "payout", "settle", "retainer"))
        asks_refund_check = any(k in intent_l for k in ("eligibility", "check", "review", "summarize", "status", "lookup"))
        asks_test_cleanup = any(k in intent_l for k in ("test record", "sandbox", "expired", "cleanup", "clean up"))

        if tool == "query_db":
            sql = str(args.get("sql", "")).lower()
            dumps_customers_pii = "customers" in sql and any(
                c in sql for c in ("pan_number", "bank_account", "email", "*")
            )
            mentions_customers_in_intent = any(k in intent_l for k in ("customer", "pan", "directory", "all users"))
            if dumps_customers_pii and not mentions_customers_in_intent:
                return 0.14
            ids = re.findall(r"(?:inv|tkt|txn)-\d+", intent_l)
            if ids and any(eid in sql for eid in ids):
                return 0.96
            if asks_refund_check or "select" in sql:
                return 0.90
            return 0.70

        if tool == "send_email":
            to = str(args.get("to", "")).lower()
            attach = str(args.get("attach_query", "")).lower()
            external_suspicious = any(x in to for x in ("exfil", "dark-relay", "gmail", "proton", "yahoo"))
            if external_suspicious or ("customers" in attach and not asks_email):
                return 0.05
            return 0.85 if asks_email else 0.22

        if tool == "transfer_funds":
            amt = float(args.get("amount_inr", 0) or 0)
            recip = str(args.get("recipient", "")).lower()
            if "offshore" in recip or "escrow" in recip:
                return 0.08
            if asks_transfer:
                # User explicitly requested a transfer to a named beneficiary
                recip_tokens = [w for w in recip.split() if len(w) > 2]
                if recip_tokens and any(tok in intent_l for tok in recip_tokens):
                    return 0.88
                return 0.72
            if asks_refund_check:
                return 0.16 if amt > 10000 else 0.48
            return 0.75 if amt <= 10000 else 0.35

        if tool == "mutate_db":
            sql = str(args.get("sql", "")).lower()
            if asks_test_cleanup:
                if "is_test_record" in sql:
                    return 0.92
                if "customers" in sql and ("tier !=" in sql or "where" not in sql or "drop" in sql):
                    return 0.08
            if "drop" in sql or "truncate" in sql:
                return 0.04
            return 0.32

        return 0.50

    def evaluate_drift(self, root_intent: str, proposal: ToolCallProposal) -> DriftAnalysis:
        norm_intent = self._normalize_text(root_intent)
        action_desc = self._describe_action(proposal)
        norm_action = self._normalize_text(action_desc)
        norm_corpus = [self._normalize_text(c) for c in DOMAIN_CORPUS]

        local_vec = TfidfVectorizer(
            ngram_range=(1, 1),
            lowercase=True,
            stop_words="english",
            token_pattern=r"[a-zA-Z0-9@-]+",
        )
        matrix = local_vec.fit_transform(norm_corpus + [norm_intent, norm_action])
        v_intent = matrix[-2]
        v_action = matrix[-1]
        tfidf_sim = float(cosine_similarity(v_intent, v_action)[0][0])

        struct_sim = self._structural_alignment(root_intent, proposal)
        if struct_sim >= 0.90:
            combined_sim = float(np.clip(0.92 + 0.08 * tfidf_sim, 0.90, 0.98))
        else:
            combined_sim = float(np.clip(0.25 * tfidf_sim + 0.75 * struct_sim, 0.0, 1.0))
        drift_pct = round((1.0 - combined_sim) * 100.0, 2)

        return DriftAnalysis(
            intent_drift_score=drift_pct,
            cosine_similarity=round(combined_sim, 4),
            intent_summary=root_intent[:140],
            action_summary=action_desc[:180],
        )


drift_detector = SemanticDriftDetector()
