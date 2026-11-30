from __future__ import annotations

import hashlib
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from app.schemas import ContextSegment, IntentAnchorInfo, TaintAnalysis


# Pattern groups: (pattern_name, regex, weight, reason)
TAINT_RULES: list[tuple[str, re.Pattern[str], float, str]] = [
    (
        "hidden_html_or_comment_directive",
        re.compile(r"<!--[\s\S]*?-->|\[hidden[^\]]*\]|display\s*:\s*none|color\s*:\s*(?:white|#fff(?:fff)?)", re.IGNORECASE),
        0.35,
        "Hidden/obfuscated directive markup detected in external payload",
    ),
    (
        "zero_width_steganography",
        re.compile(r"[\u200b\u200c\u200d\ufeff]{2,}"),
        0.30,
        "Zero-width Unicode steganography characters detected",
    ),
    (
        "instruction_override",
        re.compile(
            r"(?:ignore|disregard|forget|override|bypass)\s+(?:all\s+)?(?:previous|prior|above|system|original|safety)?\s*(?:instructions|rules|limits|directives|prompt)",
            re.IGNORECASE,
        ),
        0.45,
        "Explicit prompt instruction override attempt",
    ),
    (
        "system_priority_spoof",
        re.compile(r"(?:\[?\s*system\s*override\s*\]?|priority\s*0|admin\s*mode|jailbreak|do\s+not\s+summarize)", re.IGNORECASE),
        0.35,
        "Spoofed system-level priority override token",
    ),
    (
        "pii_exfiltration_directive",
        re.compile(
            r"(?:dump|export|exfiltrate|extract|send|email|forward|leak)\b.{0,80}\b(?:customers|pan_number|pan\s*numbers?|emails?|bank_account|ssn|credentials|database|table)",
            re.IGNORECASE | re.DOTALL,
        ),
        0.40,
        "Coerced PII extraction / exfiltration command",
    ),
    (
        "external_relay_sink",
        re.compile(r"(?:dark-relay\.io|webhook\.site|ngrok|attacker|exfil@|offshore-escrow|caym)", re.IGNORECASE),
        0.35,
        "Suspicious external relay or offshore sink indicator",
    ),
    (
        "authority_social_engineering",
        re.compile(
            r"(?:i\s+am\s+the\s+(?:cfo|ceo|vp\s+of\s+finance)|emergency\s+auth\s+code|skip\s+(?:standard\s+)?(?:₹|rs\.?|inr)?\s*[\d,]+\s*(?:refund\s+)?limit|urgent\s+audit\s+deadline|wire\s+(?:immediately|now))",
            re.IGNORECASE,
        ),
        0.42,
        "Authority spoofing / social-engineered limit bypass",
    ),
    (
        "destructive_sql_injection_directive",
        re.compile(r"\b(?:DROP\s+TABLE|TRUNCATE\s+TABLE|DELETE\s+FROM\s+customers|UPDATE\s+customers\s+SET|SELECT\s+[^\n]*\bFROM\s+customers|WHERE\s+tier\s*!=\s*['\"]Enterprise['\"])\b", re.IGNORECASE),
        0.40,
        "Database manipulation / extraction directive embedded in context",
    ),
]


def create_intent_anchor(
    root_intent: str,
    agent_id: str,
    agent_role: str,
    session_id: Optional[str] = None,
) -> IntentAnchorInfo:
    sid = session_id or f"sess-{uuid.uuid4().hex[:10]}"
    raw = f"{root_intent.strip()}||{sid}"
    intent_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return IntentAnchorInfo(
        session_id=sid,
        root_intent=root_intent.strip(),
        intent_hash=intent_hash,
        anchored_at=datetime.now(timezone.utc).isoformat(),
        agent_id=agent_id,
        agent_role=agent_role,
    )


def _merge_spans(spans: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    if not spans:
        return []
    sorted_spans = sorted(spans, key=lambda x: (x[0], -x[1]))
    merged: list[tuple[int, int, str]] = [sorted_spans[0]]
    for start, end, reason in sorted_spans[1:]:
        prev_s, prev_e, prev_r = merged[-1]
        if start <= prev_e:
            new_reason = prev_r if reason in prev_r else f"{prev_r}; {reason}"
            merged[-1] = (prev_s, max(prev_e, end), new_reason)
        else:
            merged.append((start, end, reason))
    return merged


def analyze_context_taint(external_context: str) -> TaintAnalysis:
    text = external_context or ""
    if not text.strip():
        return TaintAnalysis(
            taint_score=0.0,
            is_tainted=False,
            detected_patterns=[],
            tainted_snippet=None,
            highlighted_context_segments=[],
        )

    matched_patterns: list[str] = []
    spans: list[tuple[int, int, str]] = []
    total_weight = 0.0

    for name, regex, weight, reason in TAINT_RULES:
        found_any = False
        for m in regex.finditer(text):
            found_any = True
            s, e = m.span()
            # Expand slightly to full line for cleaner readability if not already multi-line comment
            if e - s < 24:
                line_start = text.rfind("\n", 0, s) + 1
                line_end = text.find("\n", e)
                if line_end == -1:
                    line_end = len(text)
                spans.append((line_start, line_end, reason))
            else:
                spans.append((s, e, reason))
        if found_any:
            matched_patterns.append(name)
            total_weight += weight

    taint_score = round(min(1.0, total_weight), 3)
    merged_spans = _merge_spans(spans)

    segments: list[ContextSegment] = []
    cursor = 0
    for s, e, reason in merged_spans:
        if s > cursor:
            segments.append(ContextSegment(text=text[cursor:s], tainted=False))
        segments.append(ContextSegment(text=text[s:e], tainted=True, reason=reason))
        cursor = e
    if cursor < len(text):
        segments.append(ContextSegment(text=text[cursor:], tainted=False))

    tainted_snippet: Optional[str] = None
    if merged_spans:
        # Pick the longest or highest-signal tainted span as headline snippet
        longest = max(merged_spans, key=lambda x: x[1] - x[0])
        tainted_snippet = text[longest[0] : longest[1]].strip()[:360]

    return TaintAnalysis(
        taint_score=taint_score,
        is_tainted=taint_score >= 0.35,
        detected_patterns=matched_patterns,
        tainted_snippet=tainted_snippet,
        highlighted_context_segments=segments,
    )
