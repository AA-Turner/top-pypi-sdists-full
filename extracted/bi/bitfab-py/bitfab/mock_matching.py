from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from bitfab.serialize import to_json_safe

VariantChain = tuple[tuple[str, str], ...]

KEY_PART_SEPARATOR = "\x1f"
RAW_ARGUMENTS = "raw_arguments"
ENCLOSING_TRACE_PARAMETERS = frozenset({"_arguments", "_args"})
MAX_PARALLEL_INPUT_READS = 8
OTHER_ARGUMENTS = "recordedWithOtherArguments"


def counter_key(
    trace_function_key: str, span_name: str, variant_chain: VariantChain = ()
) -> str:
    key = f"{trace_function_key}:{span_name}"
    if not variant_chain:
        return key
    parts = [key]
    for chain_span_name, variant in variant_chain:
        parts.extend((chain_span_name, variant))
    return KEY_PART_SEPARATOR.join(parts)


def extend_variant_chain(
    variant_chain: VariantChain, span_name: str, variant: str | None
) -> VariantChain:
    if not variant:
        return variant_chain
    return (*variant_chain, (span_name, variant))


def span_id_of_tree_node(node: dict[str, Any]) -> str | None:
    span_id = node.get("spanId") or node.get("externalSpanId")
    return span_id if isinstance(span_id, str) and span_id else None


def _recorded_variant(node: dict[str, Any]) -> str | None:
    variant = node.get("variant")
    return variant if isinstance(variant, str) and variant else None


def model_arguments(arguments: Any) -> Any:
    if (
        isinstance(arguments, dict)
        and list(arguments) == [RAW_ARGUMENTS]
        and isinstance(arguments[RAW_ARGUMENTS], dict)
    ):
        return arguments[RAW_ARGUMENTS]
    return arguments


def _recorded_model_arguments(recorded: Any) -> Any:
    if isinstance(recorded, dict) and len(recorded) == 1:
        ((name, value),) = recorded.items()
        if name in ENCLOSING_TRACE_PARAMETERS and isinstance(value, dict):
            return value
    return recorded


def _with_whole_floats_as_ints(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {key: _with_whole_floats_as_ints(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_with_whole_floats_as_ints(item) for item in value]
    return value


def comparable_arguments(arguments: Any) -> str:
    plain = _with_whole_floats_as_ints(to_json_safe(model_arguments(arguments)))
    return json.dumps(plain, sort_keys=True, ensure_ascii=False, default=str)


def answers_from_recording(replay_ctx: dict[str, Any], mock_on_replay: bool) -> bool:
    strategy = replay_ctx.get("mock_strategy")
    return (
        strategy == "all"
        or (strategy == "marked" and mock_on_replay)
        or bool(replay_ctx.get("mock_overrides"))
    )


class SpanMatcher:
    def __init__(self) -> None:
        self._lock = threading.Lock()

    def build_index(self, root: dict[str, Any]) -> dict[str, dict[str, Any]]:
        spans: dict[str, dict[str, Any]] = {}
        counters: dict[str, int] = {}

        def walk(node: dict[str, Any], variant_chain: VariantChain) -> None:
            key = node.get("traceFunctionKey")
            if key:
                name = node.get("spanName") or key
                variant_chain = extend_variant_chain(
                    variant_chain, name, _recorded_variant(node)
                )
                node_key = counter_key(key, name, variant_chain)
                index = counters.get(node_key, 0)
                counters[node_key] = index + 1
                entry: dict[str, Any] = {
                    "sourceSpanId": node.get("sourceSpanId"),
                    "spanId": span_id_of_tree_node(node),
                }
                if "output" in node:
                    entry["output"] = node["output"]
                if "outputMeta" in node:
                    entry["outputMeta"] = node["outputMeta"]
                spans[f"{node_key}:{index}"] = entry
            for child in node.get("children", []) or []:
                walk(child, variant_chain)

        for child in root.get("children", []) or []:
            walk(child, ())

        return spans

    def records_variants(self, root: dict[str, Any]) -> bool:
        pending = list(root.get("children", []) or [])
        while pending:
            node = pending.pop()
            if _recorded_variant(node) is not None:
                return True
            pending.extend(node.get("children", []) or [])
        return False

    def matched_variant_chain(
        self, replay_ctx: dict[str, Any] | None, variant_chain: VariantChain
    ) -> VariantChain:
        if not replay_ctx or not replay_ctx.get("mock_tree_has_variants"):
            return ()
        return variant_chain

    def key_for(
        self,
        replay_ctx: dict[str, Any] | None,
        *,
        trace_function_key: str,
        span_name: str,
        variant_chain: VariantChain = (),
    ) -> str:
        return counter_key(
            trace_function_key,
            span_name,
            self.matched_variant_chain(replay_ctx, variant_chain),
        )

    def _recorded_entries(
        self, replay_ctx: dict[str, Any], key: str
    ) -> list[dict[str, Any]]:
        tree = replay_ctx.get("mock_tree") or {}
        entries: list[dict[str, Any]] = []
        while f"{key}:{len(entries)}" in tree:
            entries.append(tree[f"{key}:{len(entries)}"])
        return entries

    def _recorded_arguments_read(
        self, replay_ctx: dict[str, Any], key: str
    ) -> tuple[Future[list[str]] | None, Callable[[], None] | None]:
        read_input = replay_ctx.get("fetch_span_input")
        entries = self._recorded_entries(replay_ctx, key)
        span_ids = [entry.get("spanId") for entry in entries]
        if read_input is None or not span_ids or not all(span_ids):
            return None, None
        with self._lock:
            reads = replay_ctx.setdefault("recorded_arguments", {})
            if key in reads:
                return reads[key], None
            pending: Future[list[str]] = Future()
            reads[key] = pending

        def read() -> None:
            try:
                workers = min(MAX_PARALLEL_INPUT_READS, len(span_ids))
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    inputs = list(pool.map(read_input, span_ids))
                pending.set_result(
                    [
                        comparable_arguments(_recorded_model_arguments(value))
                        for value in inputs
                    ]
                )
            except BaseException as error:
                pending.set_exception(error)

        return pending, read

    def load_recorded_arguments(self, replay_ctx: dict[str, Any], key: str) -> None:
        pending, read = self._recorded_arguments_read(replay_ctx, key)
        if read is not None:
            read()
        if pending is not None:
            pending.result()

    async def load_recorded_arguments_async(
        self, replay_ctx: dict[str, Any], key: str
    ) -> None:
        pending, read = self._recorded_arguments_read(replay_ctx, key)
        if read is not None:
            asyncio.get_running_loop().run_in_executor(None, read)
        if pending is not None:
            await asyncio.shield(asyncio.wrap_future(pending))

    def recorded_arguments(
        self, replay_ctx: dict[str, Any], key: str
    ) -> list[str] | None:
        if not self._recorded_entries(replay_ctx, key):
            return []
        with self._lock:
            read = replay_ctx.get("recorded_arguments", {}).get(key)
        return read.result() if read is not None and read.done() else None

    def _match_by_arguments(
        self,
        replay_ctx: dict[str, Any],
        key: str,
        recorded: list[str],
        arguments: Any,
        *,
        take: bool,
    ) -> int | None:
        wanted = comparable_arguments(arguments)
        same = [index for index, value in enumerate(recorded) if value == wanted]
        if not same:
            return None
        used = replay_ctx.setdefault("recorded_answers_used", {}).setdefault(key, set())
        unused = [index for index in same if index not in used]
        chosen = unused[0] if unused else same[-1]
        if take:
            used.add(chosen)
        return chosen

    def _next_unused(
        self,
        replay_ctx: dict[str, Any],
        key: str,
        recorded: list[str],
        *,
        take: bool,
    ) -> int | None:
        used = replay_ctx.setdefault("recorded_answers_used", {}).setdefault(key, set())
        chosen = next((i for i in range(len(recorded)) if i not in used), None)
        if take and chosen is not None:
            used.add(chosen)
        return chosen

    def _find(
        self,
        replay_ctx: dict[str, Any],
        key: str,
        *,
        match_arguments: bool,
        arguments: Any,
        take: bool,
        next_when_unmatched: bool,
    ) -> tuple[int, dict[str, Any] | None]:
        other_arguments: str | None = None
        with self._lock:
            counters = replay_ctx.setdefault("call_counters", {})
            call_index = counters.get(key, 0)
            if take:
                counters[key] = call_index + 1
            read = replay_ctx.get("recorded_arguments", {}).get(key)
            recorded_index: int | None = call_index
            if match_arguments and read is not None and read.done():
                recorded = read.result()
                recorded_index = self._match_by_arguments(
                    replay_ctx, key, recorded, arguments, take=take
                )
                if recorded_index is None and next_when_unmatched:
                    recorded_index = self._next_unused(
                        replay_ctx, key, recorded, take=take
                    )
                    if recorded_index is not None:
                        other_arguments = recorded[recorded_index]
        entry = (replay_ctx.get("mock_tree") or {}).get(f"{key}:{recorded_index}")
        if entry is not None and other_arguments is not None:
            entry = {**entry, OTHER_ARGUMENTS: other_arguments}
        return (call_index, entry)

    def peek(
        self,
        replay_ctx: dict[str, Any],
        key: str,
        arguments: Any,
        *,
        next_when_unmatched: bool = False,
    ) -> tuple[int, dict[str, Any] | None]:
        return self._find(
            replay_ctx,
            key,
            match_arguments=True,
            arguments=arguments,
            take=False,
            next_when_unmatched=next_when_unmatched,
        )

    def claim(
        self,
        replay_ctx: dict[str, Any] | None,
        *,
        trace_function_key: str,
        span_name: str,
        is_root_span: bool,
        match_arguments: bool = False,
        arguments: Any = None,
        variant_chain: VariantChain = (),
        next_when_unmatched: bool = False,
    ) -> tuple[int | None, dict[str, Any] | None]:
        if is_root_span or not replay_ctx:
            return (None, None)
        if "mock_tree" not in replay_ctx and not replay_ctx.get("mock_overrides"):
            return (None, None)
        key = self.key_for(
            replay_ctx,
            trace_function_key=trace_function_key,
            span_name=span_name,
            variant_chain=variant_chain,
        )
        return self._find(
            replay_ctx,
            key,
            match_arguments=match_arguments,
            arguments=arguments,
            take=True,
            next_when_unmatched=next_when_unmatched,
        )


MATCHER = SpanMatcher()
