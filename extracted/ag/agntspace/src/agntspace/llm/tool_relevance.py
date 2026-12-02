"""Which tools is a message about, in any language.

The keyword ranking in ``agent/namespaces.py`` is English: "lägg till honom i
mina kontakter" matches nothing, so a local model answering it was handed the
static allowlist and no contact tool. This module ranks the TOOLS themselves
against the message with the multilingual embedding model the vault already
runs for search, so the match does not depend on the language of either side.

Measured 2026-11-21 with bge-m3 over the 158 shipped tool definitions and 15
requests in six languages: the right tool was the nearest or second nearest in
12 and within the nearest eight in all 15. Namespace descriptions were tried
first and rejected: the forty-tool ``work`` namespace ranked 5th to 8th for a
plain calendar or task request.

What this is NOT: a judge of whether the message asks for an action. Scores
for small talk overlap scores for requests ("tell me a joke" has five tools
above the floor), so no threshold separates them. The candidates only decide
which tools a small model is OFFERED; the model decides whether to call one.
Measured on qwen2.5:14b with these candidates in front of it: six of six
small-talk messages produced no tool call.

Mechanics only (Rule 12). Whether it runs, the score floor, how many tools and
how long a turn may wait are ``local_tools.yaml`` ``semantic_candidates``.
Every failure returns ``[]``, which leaves the turn exactly as it was.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import math
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

# Small on purpose. The vault's embedding adapter allows 8 seconds per request,
# and with a chat model resident on the same GPU a batch of 32 descriptions
# did not finish inside it (measured 2026-11-21); eight do.
_BATCH = 8

# What an unreachable or misbehaving embedding backend raises. Deliberately
# not ``Exception``: a NameError in this module must reach the tests.
_BACKEND_ERRORS = (RuntimeError, OSError, TimeoutError, ValueError)


def _unit(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    if norm <= 0:
        return list(vector)
    return [x / norm for x in vector]


def tool_document(tool: dict, description_chars: int) -> str:
    """The text a tool is embedded as: its name in words, then its description."""
    name = str(tool.get("name") or "")
    description = str(tool.get("description") or "")[: max(0, description_chars)]
    return f"{name.replace('_', ' ')}: {description}"


class SemanticToolIndex:
    """Tool vectors, built once and reused; a message is one embedding call.

    ``embedder`` returns an object with ``embed(list[str]) -> list[list[float]]``
    (the vault's embedding adapter) or ``None`` when none is configured.
    """

    def __init__(self, embedder: Callable[[], Any]) -> None:
        self._embedder = embedder
        self._vectors: dict[str, tuple[str, list[float]]] = {}
        self._model_id = ""
        self._build: asyncio.Task | None = None

    def _model(self) -> Any:
        model = self._embedder()
        if model is None or not hasattr(model, "embed"):
            return None
        identity = str(getattr(model, "model", "") or getattr(model, "_model", "") or "")
        if identity != self._model_id:
            # Vectors from another model are not comparable.
            self._vectors = {}
            self._model_id = identity
        return model

    async def _build_missing(self, model: Any, docs: dict[str, str]) -> None:
        """Embed the tools that have no current vector. Progress is kept per
        batch, so a build that fails halfway is resumed, not restarted."""
        names = list(docs)
        try:
            for start in range(0, len(names), _BATCH):
                chunk = names[start:start + _BATCH]
                vectors = await asyncio.to_thread(model.embed, [docs[n] for n in chunk])
                for name, vector in zip(chunk, vectors, strict=True):
                    digest = hashlib.sha1(docs[name].encode("utf-8")).hexdigest()
                    self._vectors[name] = (digest, _unit([float(x) for x in vector]))
        except _BACKEND_ERRORS as exc:
            log.info(
                "tool vectors: build stopped at %d of %d (%s); the next local turn resumes it",
                len(names) - len(self._missing(docs)), len(names), type(exc).__name__,
            )

    def _missing(self, docs: dict[str, str]) -> dict[str, str]:
        return {
            name: doc for name, doc in docs.items()
            if self._vectors.get(name, ("", []))[0] != hashlib.sha1(doc.encode("utf-8")).hexdigest()
        }

    async def candidates(
        self, text: str, tool_defs: list[dict] | None, config: dict | None,
    ) -> list[str]:
        """Names of the tools nearest to ``text``, best first. ``[]`` on any problem."""
        if not text or not tool_defs or not isinstance(config, dict):
            return []
        if not config.get("enabled", False):
            return []
        try:
            floor = float(config.get("min_score", 0.47))
            limit = int(config.get("max_tools", 6) or 0)
            timeout = float(config.get("timeout_seconds", 3) or 3)
            warm_wait = float(config.get("warm_wait_seconds", 0) or 0)
            chars = int(config.get("description_chars", 400) or 400)
        except (TypeError, ValueError):
            return []
        if limit <= 0:
            return []
        model = self._model()
        if model is None:
            return []

        docs = {
            str(t["name"]): tool_document(t, chars)
            for t in tool_defs if isinstance(t, dict) and t.get("name")
        }
        missing = self._missing(docs)
        if missing:
            # The tool vectors are built in the background, started by the
            # first local turn that needs them. A turn does not wait for the
            # build unless the config says so: it took 9 seconds with the
            # embedding model loaded and about 35 when it had to load beside
            # a chat model, and that is not a wait to put in front of a
            # reply. Until it completes there are no candidates.
            if self._build is None or self._build.done():
                self._build = asyncio.create_task(self._build_missing(model, missing))
            if warm_wait > 0:
                try:
                    await asyncio.wait_for(asyncio.shield(self._build), timeout=warm_wait)
                except TimeoutError:
                    pass
            if self._missing(docs):
                return []
        try:
            query = await asyncio.wait_for(
                asyncio.to_thread(model.embed, [text]), timeout=timeout,
            )
        except _BACKEND_ERRORS as exc:
            log.info("semantic tool candidates unavailable this turn: %s", type(exc).__name__)
            return []
        if not query or not query[0]:
            return []
        q = _unit([float(x) for x in query[0]])
        scored: list[tuple[float, str]] = []
        for name in docs:
            entry = self._vectors.get(name)
            if entry is None or len(entry[1]) != len(q):
                continue
            score = sum(a * b for a, b in zip(q, entry[1], strict=True))
            if score >= floor:
                scored.append((score, name))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [name for _, name in scored[:limit]]
