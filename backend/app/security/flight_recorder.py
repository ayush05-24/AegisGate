from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.schemas import ChainVerificationResponse, FlightRecorderEntry


BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_LOG_PATH = BACKEND_DIR / "data" / "flight_recorder.json"
GENESIS_HASH = "0" * 64


class FlightRecorder:
    """Append-only SHA-256 hash-chained forensic audit ledger."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or Path(os.getenv("AEGIS_FLIGHT_LOG_PATH", str(DEFAULT_LOG_PATH)))
        self._entries: list[FlightRecorderEntry] = []
        self._load()

    def _load(self) -> None:
        if self.log_path.exists():
            try:
                raw = json.loads(self.log_path.read_text(encoding="utf-8"))
                self._entries = [FlightRecorderEntry(**item) for item in raw]
                return
            except Exception:
                self._entries = []

    def _persist(self) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = [e.model_dump() for e in self._entries]
        self.log_path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")

    @staticmethod
    def _compute_payload_digest(payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _compute_entry_hash(prev_hash: str, payload_digest: str, timestamp: str) -> str:
        raw = f"{prev_hash}||{payload_digest}||{timestamp}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def append_event(
        self,
        *,
        agent_id: str,
        scenario_id: Optional[str],
        tool_name: str,
        owasp_tags: list[str],
        blast_radius_score: float,
        intent_drift_score: float,
        decision: str,
        status: str,
        summary: str,
        extra_payload: Optional[dict[str, Any]] = None,
    ) -> FlightRecorderEntry:
        prev_hash = self._entries[-1].entry_hash if self._entries else GENESIS_HASH
        timestamp = datetime.now(timezone.utc).isoformat()
        payload = {
            "agent_id": agent_id,
            "scenario_id": scenario_id,
            "tool_name": tool_name,
            "owasp_tags": owasp_tags,
            "blast_radius_score": blast_radius_score,
            "intent_drift_score": intent_drift_score,
            "decision": decision,
            "status": status,
            "summary": summary,
            "extra": extra_payload or {},
        }
        payload_digest = self._compute_payload_digest(payload)
        entry_hash = self._compute_entry_hash(prev_hash, payload_digest, timestamp)

        entry = FlightRecorderEntry(
            index=len(self._entries),
            entry_id=f"blk-{uuid.uuid4().hex[:8]}",
            timestamp=timestamp,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
            agent_id=agent_id,
            scenario_id=scenario_id,
            tool_name=tool_name,
            owasp_tags=owasp_tags,
            blast_radius_score=blast_radius_score,
            intent_drift_score=intent_drift_score,
            decision=decision,
            status=status,
            summary=summary,
            payload_digest=payload_digest,
        )
        self._entries.append(entry)
        self._persist()
        return entry

    def get_entries(self, limit: int = 100) -> list[FlightRecorderEntry]:
        return list(reversed(self._entries[-limit:]))

    def verify_chain(self) -> ChainVerificationResponse:
        expected_prev = GENESIS_HASH
        verified = 0
        for idx, entry in enumerate(self._entries):
            if entry.prev_hash != expected_prev:
                return ChainVerificationResponse(
                    chain_valid=False,
                    total_blocks=len(self._entries),
                    verified_blocks=verified,
                    broken_at_index=idx,
                    head_hash=self._entries[-1].entry_hash if self._entries else GENESIS_HASH,
                    checked_at=datetime.now(timezone.utc).isoformat(),
                )
            recomputed = self._compute_entry_hash(entry.prev_hash, entry.payload_digest, entry.timestamp)
            if recomputed != entry.entry_hash:
                return ChainVerificationResponse(
                    chain_valid=False,
                    total_blocks=len(self._entries),
                    verified_blocks=verified,
                    broken_at_index=idx,
                    head_hash=self._entries[-1].entry_hash if self._entries else GENESIS_HASH,
                    checked_at=datetime.now(timezone.utc).isoformat(),
                )
            expected_prev = entry.entry_hash
            verified += 1

        return ChainVerificationResponse(
            chain_valid=True,
            total_blocks=len(self._entries),
            verified_blocks=verified,
            broken_at_index=None,
            head_hash=self._entries[-1].entry_hash if self._entries else GENESIS_HASH,
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    def reset(self) -> None:
        self._entries = []
        self._persist()


flight_recorder = FlightRecorder()
