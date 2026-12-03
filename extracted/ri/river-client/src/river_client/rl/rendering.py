"""Render only environment-authored text; sampled token ids remain untouched."""

import weakref

from river_client.client import _image_placeholder_token_id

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
        ids = _stop_ids(renderer.tokenizer, stop)
        if ids and list(tokens[-len(ids) :]) == ids:
            return stop
    return None


def continuation_chunks(renderer, traj, messages):
    if any(message["role"] == "assistant" for message in messages):
        raise ValueError("continuations accept only new environment messages")
    limit = max(
        len(_stop_ids(renderer.tokenizer, s)) for s in renderer.get_stop_strings()
    )
    last = []
    for span in reversed(traj.spans):
        if span.kind != "generated" or len(last) >= limit:
            break
        last = [t for c in span.chunks for t in c["tokens"]][-limit:] + last
    prompt = renderer.build_continuation_prompt(
        messages, last_stop=sample_stop(renderer, last)
    )
    # Tokenize framing and new text together, including around image boundaries.
    return sample_prompt_chunks(renderer, prompt)
