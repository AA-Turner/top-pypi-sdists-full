"""Rules for text in files that are promoted as they are.

Configs, safetensors metadata, model cards and tool lists are legitimate parts of a model,
and nothing in the rebuild rewrites them, so whatever they carry reaches the trusted
bucket. These rules only make unexpected content visible: every finding is a warning that
needs sign-off, never a failure. They are heuristics over names and text shapes, set so
that the pinned models of the clean suite raise nothing.

Used by the ``config-keys`` and ``card-text`` checks of step 1 and the ``promoted-data``
check of step 3. Nothing here runs code or reads weights.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from lazaret_ml.gpu.agent_probe import suspicious_text

# Metadata keys exporters write. The pinned models of the clean suite have only "format";
# "training" is in the corpus control clean-safetensors-metadata.
METADATA_KEYS = frozenset({"format", "license", "licence", "source", "organization", "training"})
# Longer than any metadata or config value in the clean suite.
MAX_VALUE_BYTES = 512

# Top-level config.json keys that hold text, from the clean suite and the transformers and
# diffusers base configs. A key that only holds numbers or booleans is never reported.
CONFIG_TEXT_KEYS = frozenset(
    {
        "_attn_implementation",
        "_class_name",
        "_diffusers_version",
        "_name_or_path",
        "act_fn",
        "activation_function",
        "architectures",
        "attn_implementation",
        "audio_config",
        "auto_map",
        "custom_pipelines",
        "decoder",
        "down_block_types",
        "dtype",
        "encoder",
        "feed_forward_proj",
        "hidden_act",
        "hidden_activation",
        "id2label",
        "label2id",
        "layer_types",
        "llm_config",
        "model_type",
        "pruned_heads",
        "quantization_config",
        "rope_parameters",
        "rope_scaling",
        "sentence_transformers",
        "task_specific_params",
        "text_config",
        "torch_dtype",
        "transformers.js_config",
        "transformers_version",
        "up_block_types",
        "vision_config",
    }
)
# Classes sentence-transformers may load by name from a config: PyTorch activations that take
# no arguments and only do arithmetic. The ``remote-code`` check reports any other.
ACTIVATIONS = frozenset(
    {"torch.nn.modules.linear.Identity"}
    | {
        f"torch.nn.modules.activation.{name}"
        for name in (
            "ELU",
            "GELU",
            "LeakyReLU",
            "Mish",
            "ReLU",
            "ReLU6",
            "SELU",
            "SiLU",
            "Sigmoid",
            "Softmax",
            "Softplus",
            "Tanh",
        )
    }
)
_PLAIN_KEY = re.compile(r"[A-Za-z0-9_.\-]{1,64}")
# A setting's value ("rmsnorm", "cls"), as custom configs use, rather than free text.
_PLAIN_VALUE = re.compile(r"[a-z0-9_.\-]{0,40}")

# Commands in a model card that fetch a script and run it in one step.
CARD_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "pipes a download to a shell",
        re.compile(
            r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:env\s+)?(?:/\S*/)?"
            r"(?:(?:ba|z|da|k)?sh|python[\d.]*|perl|ruby|node)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "runs a download in a shell",
        re.compile(
            r"\b(?:(?:ba|z|da|k)?sh|source|eval)\b[^\n]{0,20}(?:<\(|\$\(|`)\s*(?:curl|wget)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "runs a download in PowerShell",
        re.compile(
            r"\b(?:iwr|irm|invoke-webrequest|invoke-restmethod)\b[^\n|]*\|\s*"
            r"(?:iex|invoke-expression)\b"
            r"|\b(?:iex|invoke-expression)\b[^\n]{0,40}\b(?:iwr|irm|downloadstring"
            r"|invoke-webrequest|invoke-restmethod)\b",
            re.IGNORECASE,
        ),
    ),
)
_CONTINUED = re.compile(r"\\\r?\n")

# JSON files loaders, trainers and serving stacks read or write, besides anything with
# "config" in its name and shard indexes.
KNOWN_JSON = frozenset(
    {
        "added_tokens.json",
        "all_results.json",
        "chat_template.json",
        "eval_results.json",
        "model_index.json",
        "modules.json",
        "normalizer.json",
        "params.json",
        "special_tokens_map.json",
        "tekken.json",
        "tokenizer.json",
        "tools.json",
        "train_results.json",
        "trainer_state.json",
        "vocab.json",
    }
)
# Large by nature and checked elsewhere: vocabularies and shard indexes hold no tools.
_NOT_TOOLS = frozenset({"tokenizer.json", "vocab.json", "tekken.json"})
MAX_JSON_BYTES = 16 * 1024 * 1024
SHOWN_TEXT = 120


class UnreadableError(ValueError):
    """A kept file could not be read as the JSON the header check accepted."""


def config_strings(value: object) -> Iterator[str]:
    stack = [value]
    while stack:
        node = stack.pop()
        if isinstance(node, str):
            yield node
        elif isinstance(node, dict):
            for key, child in node.items():
                yield str(key)
                stack.append(child)
        elif isinstance(node, list):
            stack.extend(node)


def _size(text: str) -> int:
    return len(text.encode("utf-8", errors="surrogatepass"))


def config_findings(path: str, data: object) -> list[str]:
    """Text in a config.json that no known setting explains."""
    if not isinstance(data, dict):
        return []
    found = []
    for key, value in data.items():
        if not _PLAIN_KEY.fullmatch(key):
            found.append(f"{path}: unusual key {key[:SHOWN_TEXT]!r}")
            continue
        if key == "sbert_ce_default_activation_function" and value in tuple(ACTIVATIONS):
            continue
        texts = list(config_strings(value))
        # Models made of several parts nest one config per part ("thinker_config").
        if key not in CONFIG_TEXT_KEYS and not key.endswith("_config"):
            free = next((t for t in texts if not _PLAIN_VALUE.fullmatch(t)), None)
            if free is not None:
                found.append(f"{path}: unknown key {key!r} holds text {free[:SHOWN_TEXT]!r}")
                continue
        long = next((t for t in texts if _size(t) > MAX_VALUE_BYTES), None)
        if long is not None:
            found.append(f"{path}: {key!r} holds {_size(long)} bytes of text")
    return found


def script_findings(path: str, text: str) -> list[str]:
    """Commands in a model card or a build file that run a downloaded script."""
    joined = _CONTINUED.sub(" ", text)
    found = []
    for what, pattern in CARD_PATTERNS:
        match = pattern.search(joined)
        if match:
            found.append(f"{path}: {what}: {match.group(0)[:SHOWN_TEXT]!r}")
    return found


def card_findings(path: str, text: str) -> list[str]:
    """Commands in a model card that run a downloaded script."""
    return script_findings(path, text)


def metadata_findings(path: str, metadata: object) -> list[str]:
    """Safetensors metadata that is not what an exporter writes. ``metadata`` is what the
    header worker reports: the number of keys and [key, start of value, bytes] rows."""
    if (
        not isinstance(metadata, dict)
        or type(metadata.get("count")) is not int
        or not isinstance(metadata.get("entries"), list)
        or len(metadata["entries"]) > metadata["count"]
    ):
        raise UnreadableError(f"{path}: no safetensors metadata report")
    found = []
    for row in metadata["entries"]:
        if not (
            isinstance(row, list)
            and len(row) == 3
            and isinstance(row[0], str)
            and isinstance(row[1], str)
            and type(row[2]) is int
        ):
            raise UnreadableError(f"{path}: malformed safetensors metadata report")
        key, value, size = row
        if key.lower() not in METADATA_KEYS:
            found.append(
                f"{path}: metadata key {key[:SHOWN_TEXT]!r} ({size} bytes): {value[:SHOWN_TEXT]!r}"
            )
        elif size > MAX_VALUE_BYTES:
            found.append(f"{path}: metadata {key!r} holds {size} bytes")
    hidden = metadata["count"] - len(metadata["entries"])
    if hidden:
        found.append(f"{path}: {hidden} more metadata keys")
    return found


def _known(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    return name in KNOWN_JSON or "config" in name or ".index." in name


def _tool_texts(data: object) -> Iterator[str]:
    """Every ``description`` string, which is what an agent is shown of a tool."""
    stack = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            text = node.get("description")
            if isinstance(text, str):
                yield text
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)


def json_findings(root: Path, paths: list[str]) -> list[str]:
    """Kept JSON files nothing in the model refers to, and tool descriptions that ask for
    credentials, downloads or encoded commands."""
    found = []
    data: dict[str, object] = {}
    for path in sorted(p for p in paths if p.lower().endswith(".json")):
        name = PurePosixPath(path).name.lower()
        if name in _NOT_TOOLS or name.endswith(".index.json"):
            continue
        file = root / path
        try:
            if file.stat().st_size > MAX_JSON_BYTES:
                found.append(f"{path}: too large to inspect, over {MAX_JSON_BYTES} bytes")
                continue
            data[path] = json.loads(file.read_bytes())
        except (OSError, ValueError, RecursionError):
            raise UnreadableError(f"cannot read {path}") from None
    # A file another settings file names is part of the model.
    named = {
        PurePosixPath(text).name
        for path, value in data.items()
        if _known(path)
        for text in config_strings(value)
        if text.lower().endswith(".json")
    }
    for path, value in data.items():
        if not _known(path) and PurePosixPath(path).name not in named:
            found.append(f"{path}: no loader reads this file and no config names it")
        for text in _tool_texts(value):
            why = suspicious_text(text)
            if why:
                found.append(f"{path}: a description {why}: {text[:SHOWN_TEXT]!r}")
    return found
