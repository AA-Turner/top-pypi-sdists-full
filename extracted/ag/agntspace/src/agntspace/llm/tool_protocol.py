"""Repair narrated tool calls through the provider protocol, never execute prose."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

log = logging.getLogger(__name__)


def load_tool_policy(skill: str, filename: str, loader: Any = None) -> dict:
    """Owner policy first; a newly shipped file works before defaults sync."""
    if loader is not None:
        try:
            policy = loader.load_skill_config_file(skill, filename)
            if isinstance(policy, dict):
                return policy
        except Exception:
            log.debug("Owner tool policy unavailable", exc_info=True)
    try:
        import yaml

        from agntspace.setup.init import _find_defaults_dir

        path = _find_defaults_dir() / "skills" / "_meta" / skill / "config" / filename
        policy = yaml.safe_load(path.read_text(encoding="utf-8"))
        return policy if isinstance(policy, dict) else {}
    except Exception:
        log.warning("Tool policy unavailable: %s/%s", skill, filename, exc_info=True)
        return {}


def has_narrated_tool_call(text: str, tool_names: set[str]) -> bool:
    """Structural signal only: a named available tool plus a JSON object.

    This is NOT authority to dispatch anything. Even valid JSON is returned to
    the model for a real protocol call; quoted examples remain reference data.
    Tool names and JSON syntax are language-independent technical identifiers.
    """
    if not isinstance(text, str) or not tool_names:
        return False
    names = set(re.findall(r"(?<![\w])([a-z][a-z0-9_]+)(?![\w])", text))
    if not names.intersection(tool_names):
        return False
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _ = decoder.raw_decode(text[match.start():])
        except ValueError:
            continue
        if isinstance(value, dict) and value:
            return True
    return False


class ToolProtocolRepair:
    """A per-turn retry budget shared by streaming and non-streaming chat."""

    def __init__(self, loader: Any = None):
        self.policy = load_tool_policy("chat-recovery", "tool_protocol.yaml", loader)
        self.attempts = 0

    @property
    def instruction(self) -> str:
        return str(self.policy.get("instruction") or "")

    async def review_completion_claim(self, llm: Any, request: str, reply: str, **model_kwargs: Any):
        """Classify a zero-tool reply; no authority or executable text is returned.

        Only used when the turn has attempted NO tools, so repairing a rejected
        reply cannot duplicate an already completed mutation. The same selected
        model reviews the reply; this never silently upgrades a free turn.
        """
        from agntspace.llm.base import Message

        config = self.policy.get("completion_claim_review") or {}
        response = None
        try:
            response = await llm.complete(
                messages=[Message(role="user", content=json.dumps({"request": request, "reply": reply}, ensure_ascii=False))],
                system=str(config["system"]), max_tokens=int(config["max_tokens"]),
                temperature=0, **model_kwargs,
            )
            raw = response.content.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            value = json.loads(raw).get("claims_completed_change")
            if isinstance(value, bool):
                return value, response
        except Exception:
            log.warning("Could not verify zero-tool module reply", exc_info=True)
        # An unparseable verdict is not proof of a completed action. The caller
        # uses the bounded repair budget and eventually an honest failure notice.
        return True, response

    def retry(
        self, text: str, tool_names: set[str], *, narrated: bool = False,
        execution_pending: bool = False,
    ) -> bool | None:
        """None = ordinary answer; True = repair; False = stop honestly."""
        if not execution_pending and not narrated and not has_narrated_tool_call(text, tool_names):
            return None
        limit = max(0, int(self.policy.get("max_retries") or 0))
        if self.attempts >= limit or not self.instruction:
            return False
        self.attempts += 1
        return True


def protocol_failure_message() -> str:
    from agntspace.infra import i18n

    key = "agent.tool_protocol_failed"
    value = i18n.t(key)
    if value == key:
        i18n.init(i18n.get_locale())
        value = i18n.t(key)
    return value
