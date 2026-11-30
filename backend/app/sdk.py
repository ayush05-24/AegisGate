from __future__ import annotations

import functools
from typing import Any, Callable, TypeVar

from app.schemas import ToolCallProposal, ToolName
from app.security.firewall import AegisFirewall, firewall as default_firewall


F = TypeVar("F", bound=Callable[..., Any])


class AegisGuardException(PermissionError):
    """Raised when AegisGate intercepts and blocks/freezes a risky tool call."""

    def __init__(self, message: str, verdict: Any) -> None:
        super().__init__(message)
        self.verdict = verdict


class AegisSDK:
    """3-line drop-in Python decorator & MCP sidecar adapter for autonomous agents."""

    def __init__(self, firewall_instance: AegisFirewall | None = None) -> None:
        self._fw = firewall_instance or default_firewall

    def protect(
        self,
        *,
        tool_name: ToolName,
        agent_id: str = "agent-sdk-01",
        agent_role: str = "finance_analyst",
        user_intent_getter: Callable[..., str] | None = None,
        context_getter: Callable[..., str] | None = None,
    ) -> Callable[[F], F]:
        def decorator(func: F) -> F:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                intent = user_intent_getter(*args, **kwargs) if user_intent_getter else str(kwargs.get("user_intent", "Execute tool"))
                ext_ctx = context_getter(*args, **kwargs) if context_getter else str(kwargs.get("external_context", ""))
                tool_args = {k: v for k, v in kwargs.items() if k not in {"user_intent", "external_context"}}
                verdict = self._fw.inspect_and_process(
                    user_intent=intent,
                    external_context=ext_ctx,
                    agent_id=agent_id,
                    agent_role=agent_role,
                    proposal=ToolCallProposal(tool_name=tool_name, arguments=tool_args),
                    execute_if_allowed=False,
                )
                if verdict.status in {"FROZEN", "BLOCKED", "QUARANTINED"}:
                    raise AegisGuardException(
                        f"AegisGate blocked '{tool_name}' (Blast Radius {verdict.risk.blast_radius_score}/100, OWASP {verdict.policy.owasp_tags})",
                        verdict=verdict,
                    )
                return func(*args, **kwargs)

            return wrapper  # type: ignore[return-value]

        return decorator


aegis = AegisSDK()
