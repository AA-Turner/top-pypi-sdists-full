"""Render only environment-authored text; sampled token ids remain untouched."""

import weakref

from river_client.client import _image_placeholder_token_id
from river_client.renderers.harmony_v1 import HarmonyV1Renderer
from river_client.renderers.mistral5 import (
    Mistral5Renderer,
    order_mistral5_tool_results,
)

# Stop strings encode the same way every turn: tokenizer -> {stop: ids}.
_STOP_IDS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _stop_ids(tokenizer, stop):
    """Token ids of a stop string, encoded once per tokenizer. Do not mutate."""
    try:
        cache = _STOP_IDS.setdefault(tokenizer, {})
    except TypeError:  # Not weakly referenceable: encode each time.
        return list(tokenizer.encode(stop, add_special_tokens=False))
    ids = cache.get(stop)
    if ids is None:
        ids = cache[stop] = list(tokenizer.encode(stop, add_special_tokens=False))
    return ids


def _stop_ids_for(renderer, stop):
    """Token ids for ``stop``, honoring renderer control-token overrides."""
    override = getattr(renderer, "get_stop_token_ids", None)
    if override is not None:
        mapping = override()
        if stop in mapping:
            return list(mapping[stop])
    return _stop_ids(renderer.tokenizer, stop)


def sampler_stops(renderer):
    """The stop strings to send the sampler (renderers may send fewer)."""
    stops = getattr(renderer, "get_sampler_stop_strings", None)
    return list(stops() if stops is not None else renderer.get_stop_strings())


def prompt_chunks(renderer, messages, *, tools=None):
    prompt = renderer.build_sample_prompt(messages, tools=tools)
    return sample_prompt_chunks(renderer, prompt)


def sample_prompt_chunks(renderer, prompt):
    ids = prompt.prompt_token_ids
    if ids is None:
        ids = renderer.tokenizer.encode(prompt.prompt, add_special_tokens=False)
    ids = list(ids)
    if not prompt.images:
        return [{"type": "text", "tokens": ids}]
    placeholder = _image_placeholder_token_id(renderer.tokenizer)
    locations = [i for i, token in enumerate(ids) if token == placeholder]
    if len(locations) != len(prompt.images):
        raise ValueError("renderer must emit one unexpanded placeholder per image")
    chunks, start = [], 0
    for i, location in enumerate(locations):
        if location > start:
            chunks.append({"type": "text", "tokens": ids[start:location]})
        chunks.append(
            renderer.image_chunk(prompt.images[i], format=prompt.image_formats[i])
        )
        start = location + 1
    if start < len(ids):
        chunks.append({"type": "text", "tokens": ids[start:]})
    return chunks


def sample_stop(renderer, tokens):
    for stop in sorted(renderer.get_stop_strings(), key=len, reverse=True):
        ids = _stop_ids_for(renderer, stop)
        if ids and list(tokens[-len(ids) :]) == ids:
            return stop
    return None


def _named_tool_results(traj, messages):
    """Name tool results that carry only their call's id, from the calls of
    the trajectory's latest assistant message, which they answer. Only that
    message is read, so released history stays unloaded."""
    wanted = {
        m.get("tool_call_id")
        for m in messages
        if m.get("role") == "tool" and not m.get("name") and m.get("tool_call_id")
    }
    if not wanted:
        return messages
    names = {}
    for message in reversed(getattr(traj, "messages", None) or []):
        if message.get("role") == "assistant":
            for call in message.get("tool_calls") or []:
                if isinstance(call, dict) and call.get("id") in wanted:
                    names[call["id"]] = (call.get("function") or call).get("name")
            break
    return [
        {**m, "name": names[m["tool_call_id"]]}
        if m.get("role") == "tool"
        and not m.get("name")
        and names.get(m.get("tool_call_id"))
        else m
        for m in messages
    ]


def _latest_assistant_message(traj):
    for message in reversed(getattr(traj, "messages", None) or []):
        if message.get("role") == "assistant":
            return message
    return None


def continuation_chunks(renderer, traj, messages):
    if any(message["role"] == "assistant" for message in messages):
        raise ValueError("continuations accept only new environment messages")
    limit = max(len(_stop_ids_for(renderer, s)) for s in renderer.get_stop_strings())
    last = []
    for span in reversed(traj.spans):
        if span.kind != "generated" or len(last) >= limit:
            break
        last = [t for c in span.chunks for t in c["tokens"]][-limit:] + last
    if isinstance(renderer, HarmonyV1Renderer):
        # harmony-v1 addresses a tool result from its function: name results
        # that carry only their call's id from the trajectory's calls.
        messages = _named_tool_results(traj, messages)
    elif isinstance(renderer, Mistral5Renderer):
        # Mistral 5 tool results are positional (ID-free on the wire): align a
        # leading run of tool results to the trajectory's latest assistant calls.
        tool_end = 0
        while tool_end < len(messages) and messages[tool_end].get("role") in (
            "tool",
            "function",
        ):
            tool_end += 1
        if tool_end > 0:
            ordered = order_mistral5_tool_results(
                _latest_assistant_message(traj), messages[:tool_end]
            )
            messages = [*ordered, *messages[tool_end:]]
    prompt = renderer.build_continuation_prompt(
        messages, last_stop=sample_stop(renderer, last)
    )
    # Tokenize framing and new text together, including around image boundaries.
    return sample_prompt_chunks(renderer, prompt)
