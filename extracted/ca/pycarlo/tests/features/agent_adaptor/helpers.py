import json
from typing import Any, Dict

from pycarlo.features.agent_adaptor import TraceBuilder, span_id, text_message, trace_id

BASE = 1_767_225_600_000_000_000  # 2026-01-01T00:00:00Z
SECOND = 1_000_000_000
TRACE_ID = trace_id("cortex", "acct", "conv-1", 0)
CONVERSATION_ID = "cortex:acct:conv-1"


def sid(*parts: Any) -> str:
    return span_id("cortex", "acct", "conv-1", 0, *parts)


def attrs(span: Dict[str, Any]) -> Dict[str, Any]:
    """Attribute values without their OTLP type wrapper."""
    return {a["key"]: next(iter(a["value"].values())) for a in span["attributes"]}


def typed(span: Dict[str, Any]) -> Dict[str, Any]:
    return {a["key"]: a["value"] for a in span["attributes"]}


def messages(span: Dict[str, Any], key: str) -> Any:
    return json.loads(attrs(span)[key])


def builder(**kwargs: Any) -> TraceBuilder:
    options: Dict[str, Any] = {
        "conversation_id": CONVERSATION_ID,
        "source_agent_id": "agent-1",
        "progress_ts": BASE + 10 * SECOND,
    }
    options.update(kwargs)
    return TraceBuilder(TRACE_ID, **options)


def full_turn() -> TraceBuilder:
    """A turn with every span type, added out of time order."""
    b = builder(user_id="user-1", agent_version="v3")
    b.root(
        sid("root"),
        start=BASE,
        end=BASE + 5 * SECOND,
        input_messages=[text_message("user", "Revenue last week?")],
        output_messages=[text_message("assistant", "$1.2M")],
    )
    plan = b.step(sid("plan"), "plan", start=BASE + SECOND, end=BASE + 4 * SECOND)
    b.tool_call(
        sid("tool"),
        tool_name="run_sql",
        call_id="call-1",
        arguments={"sql": "select 1"},
        result={"rows": [[1]]},
        start=BASE + 3 * SECOND,
        end=BASE + 4 * SECOND,
        parent=plan,
    )
    b.llm_call(
        sid("llm"),
        model="claude-sonnet-5-5",
        start=BASE + 2 * SECOND,
        end=BASE + 3 * SECOND,
        input_messages=[text_message("user", "Revenue last week?")],
        output_messages=[text_message("assistant", "$1.2M")],
        system_instructions="Be brief.",
        input_tokens=12,
        output_tokens=0,
        parent=plan,
    )
    b.retrieval(
        sid("search"),
        tool_name="search_docs",
        query="revenue",
        documents=[{"id": "doc-1"}],
        data_source_id="kb-1",
        start=BASE + SECOND,
        end=BASE + 2 * SECOND,
    )
    return b
