"""The local tool budget — ONE implementation, three callers.

Measured 2026-09-11: the registry holds 141 tools whose serialized schema is
135,070 characters (~33,800 tokens). The condensed system prompt built from the
same vault is 3,479 characters (~869 tokens). The tool schema is therefore ~40x
the prompt, and on a 16GB box it is what overflows the model's usable context: a
local turn logged ``Chat (tools): 65368 in, 24 out`` and returned an EMPTY
reply, because Ollama truncated the payload and the model spent its short
generation thinking.

Lived on ``Agent`` until 2026-09-12, where it reached ``chat`` and
``chat_stream`` and nothing else — so ``Agent.process_task`` and
``Orchestrator._dispatch_with_tools`` (the bots dispatch path: a group thread is
N agents x up to 5 rounds, each pinnable to a local model) sent the full 141-tool
schema to the same hardware the budget exists to protect. Extracted here so
there is one answer to "how many tools does a local model get", not three.

Cloud models are untouched — they have room for all of them. The allowlist and
the ceiling are strategy (``_meta/model-routing/config/local_tools.yaml``); this
module is mechanics (Rule 12).
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

_CONFIG_CACHE: dict | None = None


def reset_config_cache() -> None:
    """Drop the memoized YAML. For tests and for a defaults re-sync."""
    global _CONFIG_CACHE
    _CONFIG_CACHE = None


def load_local_tool_config(skill_loader: Any = None) -> dict:
    """The local tool allowlist (see ``local_tools.yaml``), loaded once.

    Vault copy first (the user's), shipped defaults second. Any failure
    returns ``{}``, which every caller reads as "no budget" and answers by
    sending the schema unchanged.
    """
    global _CONFIG_CACHE
    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE
    config: dict = {}
    if skill_loader is not None and hasattr(skill_loader, "load_skill_config_file"):
        try:
            loaded = skill_loader.load_skill_config_file("model-routing", "local_tools.yaml")
            if isinstance(loaded, dict):
                config = loaded
        except Exception:
            log.debug("local tool budget: skill config unreadable", exc_info=True)
    if not config:
        try:
            import yaml as _yaml

            from agntspace.setup.init import _find_defaults_dir

            path = (_find_defaults_dir() / "skills" / "_meta" / "model-routing"
                    / "config" / "local_tools.yaml")
            config = _yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except Exception:
            log.debug("local tool budget: shipped config unreadable", exc_info=True)
            config = {}
    _CONFIG_CACHE = config
    return config


def relevant_tool_names(
    text: str, resolver: Any, config: dict | None,
    tool_defs: list[dict] | None = None,
    *, min_hits: int | None = None,
) -> list[str]:
    """Tools of the namespaces ``text`` is about, best namespace first.

    Until 2026-11-21 a local model received the static allowlist and nothing
    else, whatever the message said. Asked to add a person to the contacts,
    it held no contact tool and answered that the user should do it by hand:
    the tool existed, the message named its namespace three times, and nothing
    connected the two. The namespace keywords already ranked a turn's text for
    subagent dispatch; this is the same ranking applied to the local budget.

    A namespace can hold forty tools (``work`` does) and may bring only a
    few, so WITHIN a namespace the tools whose own name or description carries
    a keyword the message matched come first: "add his birthday to my
    calendar" matches ``work`` on *calendar* and *birthday*, and must bring
    the calendar tools, not the first six task tools in file order.
    ``tool_defs`` supplies those names and descriptions; without it the order
    is the YAML's.

    Strategy is YAML (``local_tools.yaml`` ``relevant_namespaces``): whether it
    runs, how many keywords a namespace must match, how many namespaces, how
    many tools each may bring. Returns ``[]`` on any problem, which leaves the
    budget exactly as it was.

    ``min_hits`` replaces the YAML's ``min_keyword_hits`` for one call (see
    ``tool_loop_tool_names``).
    """
    if not text or resolver is None or not isinstance(config, dict):
        return []
    block = config.get("relevant_namespaces")
    if not isinstance(block, dict) or not block.get("enabled", False):
        return []
    try:
        top_k = int(block.get("top_k", 2) or 0)
        per_ns = int(block.get("max_tools_per_namespace", 6) or 0)
        if min_hits is None:
            min_hits = int(block.get("min_keyword_hits", 2) or 1)
        min_hits = max(1, int(min_hits))
        if top_k <= 0 or per_ns <= 0:
            return []
        matched = {
            ns: found for ns, found in resolver.matched_keywords(text).items()
            if len(found) >= min_hits
        }
        ranked = sorted(matched.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:top_k]
        haystack = {
            str(t.get("name")): f"{t.get('name', '')} {t.get('description', '')}".lower().replace("_", " ")
            for t in (tool_defs or []) if isinstance(t, dict)
        }
        names: list[str] = []
        for namespace, found in ranked:
            tools = [t for t in resolver.tools_in(namespace) if isinstance(t, str)]
            # Stable sort: tools that mention a matched keyword first, the
            # YAML's own order inside each group.
            tools.sort(key=lambda t: -sum(1 for kw in found if kw in haystack.get(t, "")))
            names.extend(tools[:per_ns])
        return names
    except Exception:
        log.debug("local tool budget: namespace relevance failed", exc_info=True)
        return []


def tool_loop_tool_names(
    text: str, resolver: Any, config: dict | None,
    tool_defs: list[dict] | None = None,
) -> list[str]:
    """Tools a message names, for the local "keep the tool loop?" decision.

    ``relevant_tool_names`` ranks what goes into a local budget and wants two
    keyword hits, because a budget slot is scarce. Deciding whether a turn may
    use tools at all is a different question with a different cost. A local
    turn that matches no intent and is judged to be about no tool is streamed
    with the instruction "you cannot call tools right now", and on 2026-12-14
    "can you see for how much i have bought vattenreningsanläggning RFA 600?"
    went exactly that way: one finance keyword ("bought"), every tool below
    the semantic floor (best 0.43 against 0.47), so the model, told it had no
    tools, answered "I'll check your finance ledger" and the turn ended. A
    model that holds the tools can still decline them (measured on
    qwen2.5:14b, six of six small-talk messages made no call); a model that
    holds none can only refuse or promise.

    The threshold is ``relevant_namespaces.keep_tool_loop_min_keyword_hits``
    in ``local_tools.yaml``. Missing or 0 returns ``[]``: the old behaviour.
    """
    if not isinstance(config, dict):
        return []
    block = config.get("relevant_namespaces")
    if not isinstance(block, dict):
        return []
    try:
        threshold = int(block.get("keep_tool_loop_min_keyword_hits", 0) or 0)
    except (TypeError, ValueError):
        return []
    if threshold <= 0:
        return []
    return relevant_tool_names(text, resolver, config, tool_defs, min_hits=threshold)


def is_local(model: str | None, router: Any = None) -> bool:
    """Whether ``model`` is served locally.

    Asks the router when it can (it owns the definition), and falls back to
    the ``ollama/`` prefix the provider's own api-base and num_ctx branches
    key on — so a router-less caller still gets the right answer.
    """
    if router is not None and hasattr(router, "is_local_model"):
        try:
            return bool(router.is_local_model(model))
        except Exception:
            log.debug("local tool budget: router could not classify %s", model, exc_info=True)
    return str(model or "").startswith("ollama/")


def budget_tools_for_local(
    model: str | None,
    tool_defs: list[dict] | None,
    *,
    router: Any = None,
    skill_loader: Any = None,
    module: str = "",
    text: str = "",
    resolver: Any = None,
    relevant: list[str] | None = None,
    force_local: bool = False,
) -> list[dict] | None:
    """Trim the tool schema for a LOCALLY-SERVED model.

    ``relevant`` is the caller's own answer to "which tools is this message
    about" (keyword and semantic, see ``Agent._relevant_tools_for_turn``) and
    replaces the keyword ranking computed here from ``text``.

    ``force_local`` is for local MODE, where the chat model is ``None`` (the
    configured local model is used implicitly) and ``is_local`` therefore
    cannot see that the turn is local.

    ``text`` is the user's message and ``resolver`` the tool-namespace
    resolver. With both, the tools of the namespaces the message is about go
    to the FRONT of the budget (see ``relevant_tool_names``), so a request the
    static allowlist does not cover still reaches a tool that can do it.

    Fail-open at every boundary: any problem returns ``tool_defs`` unchanged,
    because a turn with too many tools still has a chance and a turn with none
    by accident has none.
    """
    if not tool_defs:
        return tool_defs
    if not force_local and not is_local(model, router):
        return tool_defs
    try:
        capability = getattr(router, "capability", None)
        if callable(capability) and capability("tool_calling", model=model) == "unavailable":
            return []
        config = load_local_tool_config(skill_loader)
        if not config.get("enabled", True):
            return tool_defs
        allow = [str(n) for n in (config.get("allow") or []) if n]
        if not allow:
            return tool_defs
        budget = int(config.get("max_tools", 24) or 24)
        by_name = {t.get("name"): t for t in tool_defs if isinstance(t, dict)}
        # Allowlist ORDER is the priority order; the ceiling cuts the tail.
        priority: list[str] = []
        if module:
            from agntspace.llm.tool_protocol import load_tool_policy

            policy = load_tool_policy("model-routing", "module_tools.yaml", skill_loader)
            priority = (policy.get("modules") or {}).get(module, [])
            if not isinstance(priority, list):
                priority = []
        if relevant is None:
            relevant = relevant_tool_names(text, resolver, config, tool_defs)
        names = dict.fromkeys(
            [n for n in priority if isinstance(n, str)]
            + [n for n in relevant if isinstance(n, str)]
            + allow
        )
        kept = [by_name[n] for n in names if n in by_name][:max(1, budget)]
        if not kept:
            # The allowlist named nothing this turn actually offers — better to
            # send what we had than to strip the agent bare.
            return tool_defs
        if len(kept) < len(tool_defs):
            log.info(
                "local tool budget: %d of %d tools for %s",
                len(kept), len(tool_defs), model,
            )
        return kept
    except Exception:
        log.debug("local tool budget failed; sending the full schema", exc_info=True)
        return tool_defs
