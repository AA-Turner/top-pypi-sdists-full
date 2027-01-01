"""Small display summaries from observed calls, without Agent or model heuristics."""

from secrets import token_hex


def attribution(headers):
    """Use existing normalized attribution; never classify prompts or tool names."""
    return {
        "agent_id": headers.get("x-agent-id", headers.get("x-claude-code-agent-id")),
        "parent_agent_id": headers.get("x-parent-agent-id", headers.get("x-claude-code-parent-agent-id")),
        "agent_role": headers.get("x-agent-role", "unknown"),
        "agent_type": headers.get("x-agent-type"),
        "request_type": headers.get("x-request-type", "unknown"),
    }


def answer_text(output):
    """Visible text only; full reasoning, tools and multimodal content stay on generations."""
    if not isinstance(output, list):
        return None
    texts = []
    for item in output:
        if not isinstance(item, dict) or item.get("tool_calls") or item.get("type") == "function_call":
            return None
        if item.get("role") != "assistant":
            continue
        content = item.get("content")
        if isinstance(content, str):
            texts.append(content)
        elif isinstance(content, list):
            if any(part.get("type") == "tool_use" for part in content if isinstance(part, dict)):
                return None
            texts.append("".join(part.get("text", "") for part in content
                                 if isinstance(part, dict) and part.get("type") in {"text", "output_text"}))
    return "\n\n".join(text for text in texts if text) or None


class TurnPresentation:
    """Keep only final preview candidates and observed sub-agent call intervals."""

    def __init__(self):
        self.request_types = set()
        self.candidates = {}
        self.groups = {}

    @property
    def purpose(self):
        return "compact" if self.request_types == {"compaction"} else "execute"

    def group(self, facts, label, started):
        identity, parent = facts["agent_id"], facts["parent_agent_id"]
        # Some agents identify first-level children without a parent ID. Their
        # role and own ID are enough to group calls within this Turn; no parent
        # identity or native Agent lifetime is inferred.
        if facts["agent_role"] != "subagent" or not identity or identity == parent:
            return None
        key = (identity, parent)
        if key not in self.groups:
            agent_type = facts["agent_type"]
            self.groups[key] = {
                "span_id": token_hex(8), "name": label + (" · " + agent_type[:48] if agent_type else ""),
                "started": started, "ended": started, "attempts": 0,
                "metadata": {key: value for key, value in facts.items() if key != "request_type"},
            }
        return self.groups[key]

    def observe(self, record, call_index, output):
        facts, report = attribution(record.hook_headers), record.report
        self.request_types.add(facts["request_type"])
        source = None
        if facts["agent_role"] == "main" and facts["request_type"] in {"agent_loop", "unknown"}:
            source = "main_generation"
        elif facts["request_type"] == "compaction" and facts["agent_role"] in {"main", "unknown"}:
            source = "compaction_generation"
        if source is None or call_index < self.candidates.get(source, (0,))[0]:
            return
        valid = (report.outcome == "succeeded" and report.cleanup == "complete" and report.upstream_complete
                 and len(report.finish_reasons) == 1
                 and report.finish_reasons[0][1] not in {"length", "max_tokens", "max_output_tokens"})
        # A later failed/tool-only request invalidates an earlier answer preview.
        self.candidates[source] = (call_index, report.request_id, answer_text(output) if valid else None)

    def preview(self):
        source = "compaction_generation" if self.purpose == "compact" else "main_generation"
        _, request_id, text = self.candidates.get(source, (0, None, None))
        return text, {"output_source": source, "output_request_id": request_id} if text else {}
