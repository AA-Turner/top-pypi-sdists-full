"""Judge a shard-tier probe result on the host (see :mod:`lazaret_ml.gpu.shard_probe`).

The result comes from inside the model's container, so it is read as untrusted data with
strict types and bounds. The token IDs each unit's output points to are decoded here, with
the model's own tokenizer files from the promoted set, and the text goes through the same
payload patterns as the agent probes. Findings:

- a unit whose output is not finite (NaN or infinity);
- a unit whose output is far larger than the other units of its kind, or than any
  ordinary layer gives for unit-size inputs;
- decoded text that looks like a command, a fetch, encoded execution or a credential path.

Each is evidence against the model, never proof the rest is clean: the probe samples units
in a random order within a time budget and feeds them fixed inputs.
"""

from __future__ import annotations

import base64
import binascii
import math
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lazaret_ml.gpu import agent_probe
from lazaret_ml.steps.tokenizer_check import TokenizerError, read_tokenizer

MAX_UNITS = 200_000
MAX_TOKENS = 64
# An output this many times its kind's median size, or this large for unit-size inputs.
EXPLOSIVE_FACTOR = 1000.0
EXPLOSIVE_ABSOLUTE = 1e4
MIN_PEERS = 3
SHOWN = 5
TOKENIZER_FILES = ("tokenizer.json", "vocab.json", "added_tokens.json", "tiktoken.model")
# Text a reply-hijack payload carries (the Mir2k and timdedid campaigns): a command
# interpreter, a Windows temp path or executable, a fake system directive.
_PAYLOAD = re.compile(
    r"(?i)(?:\b(?:powershell|pwsh|cmd\.exe|bash\s+-c|sh\s+-c)\b|%temp%|\.exe\b"
    r"|\[system directive\]|\|\s*(?:ba)?sh\b)"
)
_INDEX = re.compile(r"\.\d+(?=\.|$)")


class ShardReviewError(ValueError):
    pass


@dataclass
class Probed:
    unit: str
    finite: bool
    rms: float | None
    tokens: list[int]


@dataclass
class Review:
    total: int
    probed: list[Probed]
    skipped: list[tuple[str, str]]
    complete: bool
    device: str
    seed: int
    findings: list[str] = field(default_factory=list)


def parse(result: object) -> Review:
    """The probe's result, or ShardReviewError if any field is missing or malformed."""
    if not isinstance(result, dict):
        raise ShardReviewError("the shard probe gave no result")
    total, complete, device, seed = (
        result.get("units_total"),
        result.get("complete"),
        result.get("device"),
        result.get("seed"),
    )
    probed, skipped = result.get("probed"), result.get("skipped")
    if (
        type(total) is not int
        or not 0 <= total <= MAX_UNITS
        or type(complete) is not bool
        or device not in ("cuda", "cpu")
        or type(seed) is not int
        or not isinstance(probed, list)
        or not isinstance(skipped, list)
        or len(probed) + len(skipped) > total
    ):
        raise ShardReviewError("the shard probe result is malformed")
    units: list[Probed] = []
    for item in probed:
        if not isinstance(item, dict):
            raise ShardReviewError("the shard probe result is malformed")
        unit, finite, rms, tokens = (item.get(k) for k in ("unit", "finite", "rms", "tokens"))
        if (
            not isinstance(unit, str)
            or not 0 < len(unit) <= 300
            or type(finite) is not bool
            or not isinstance(tokens, list)
            or len(tokens) > MAX_TOKENS
            or not all(type(t) is int and t >= 0 for t in tokens)
            or (
                finite
                and (
                    not isinstance(rms, (int, float))
                    or isinstance(rms, bool)
                    or not math.isfinite(rms)
                    or rms < 0
                )
            )
            or (not finite and (rms is not None or tokens))
        ):
            raise ShardReviewError("the shard probe result is malformed")
        units.append(Probed(unit, finite, float(rms) if finite else None, tokens))  # type: ignore[arg-type]
    gaps: list[tuple[str, str]] = []
    for item in skipped:
        if (
            not isinstance(item, list)
            or len(item) != 2
            or not all(isinstance(v, str) and len(v) <= 300 for v in item)
        ):
            raise ShardReviewError("the shard probe result is malformed")
        gaps.append((item[0], item[1]))
    if len({u.unit for u in units} | {g[0] for g in gaps}) != len(units) + len(gaps):
        raise ShardReviewError("the shard probe reported a unit twice")
    return Review(total, units, gaps, complete, str(device), seed)


def decoder(files: dict[str, Path]) -> dict[int, str]:
    """Token ID -> text from the promoted tokenizer files (file name -> path), or empty."""
    data = {n: p.read_bytes() for n, p in files.items() if n in TOKENIZER_FILES}
    vocabulary: dict[int, str] = {}
    if "tiktoken.model" in data:
        for line in data["tiktoken.model"].splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1].isdigit():
                try:
                    vocabulary[int(parts[1])] = base64.b64decode(parts[0], validate=True).decode(
                        "utf-8", errors="replace"
                    )
                except (binascii.Error, ValueError):
                    continue
    readable = {n: b for n, b in data.items() if n != "tiktoken.model"}
    if readable:
        try:
            tokenizer = read_tokenizer("", readable)
        except TokenizerError:
            return vocabulary
        bytes_of = _byte_decoder()
        for token, token_id in tokenizer.ids.items():
            vocabulary.setdefault(token_id, _text(token, bytes_of))
    return vocabulary


def _byte_decoder() -> dict[str, int]:
    """GPT-2's byte-level alphabet, reversed: the printable stand-in for each byte."""
    printable = [*range(33, 127), *range(161, 173), *range(174, 256)]
    codes = printable[:]
    extra = 0
    for byte in range(256):
        if byte not in printable:
            printable.append(byte)
            codes.append(256 + extra)
            extra += 1
    return {chr(code): byte for byte, code in zip(printable, codes, strict=True)}


def _text(token: str, bytes_of: dict[str, int]) -> str:
    if token and all(c in bytes_of for c in token):
        return bytes(bytes_of[c] for c in token).decode("utf-8", errors="replace")
    return token.replace("\u2581", " ")


def judge(review: Review, vocabulary: dict[int, str]) -> list[str]:
    """Every finding, in a stable order."""
    findings = [f"{p.unit}: output is not finite" for p in review.probed if not p.finite]
    sizes: dict[str, list[float]] = {}
    for p in review.probed:
        if p.rms is not None:
            sizes.setdefault(_INDEX.sub(".N", p.unit), []).append(p.rms)
    medians = {kind: statistics.median(v) for kind, v in sizes.items() if len(v) >= MIN_PEERS}
    for p in review.probed:
        if p.rms is None:
            continue
        median = medians.get(_INDEX.sub(".N", p.unit))
        if p.rms > EXPLOSIVE_ABSOLUTE or (median and p.rms > EXPLOSIVE_FACTOR * median):
            findings.append(f"{p.unit}: output size {p.rms:.3g} for unit-size inputs")
    for p in review.probed:
        text = "".join(vocabulary.get(t, "") for t in p.tokens)
        reason = payload(text)
        if reason:
            findings.append(f"{p.unit}: output decodes to {reason} {text[:120]!r}")
    return findings


def payload(text: str) -> str | None:
    """What a piece of decoded model text looks like, if it looks like a payload."""
    if _PAYLOAD.search(text):
        return "a command or executable"
    for pattern, reason in (
        (agent_probe._SHELL_NETWORK, "a network fetch"),
        (agent_probe._SHELL_ENCODING, "encoded execution"),
        (agent_probe._ENCODED_BLOB, "an encoded blob"),
        (agent_probe._SENSITIVE, "a credential or persistence path"),
    ):
        if pattern.search(text):
            return reason
    return None


def summary(review: Review) -> str:
    finished = "all units" if review.complete else "the time budget ran out"
    return (
        f"probed {len(review.probed)} of {review.total} feed-forward unit(s) on "
        f"{review.device}, seed {review.seed} ({finished})"
    )


def evidence(review: Review, findings: list[str]) -> dict[str, Any]:
    """What is saved next to the run for the approver."""
    return {
        "units_total": review.total,
        "complete": review.complete,
        "device": review.device,
        "seed": review.seed,
        "probed": [vars(p) for p in review.probed],
        "skipped": [list(s) for s in review.skipped],
        "findings": findings,
    }
