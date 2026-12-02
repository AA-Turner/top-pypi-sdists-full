"""Is this source something the AGENT wrote? (epistemic audit RC3, 2026-07-25)

The daily cycle mines the agent's own end-of-day reports for knowledge-graph
triples (``MemoryEngine.batch_extract_from_recent_eod_reports``). Those facts
are frequently *genuine* — an EOD report summarizes real activity-log events —
so the 2026-07-06 audit's "gate it off entirely" would have thrown away a
working capability.

The actual hazard is narrower: a **compounding read-back loop**. The agent
writes the EOD, a second LLM pass extracts "facts" from that prose, the facts
enter retrieval, and retrieval feeds the prompt that writes tomorrow's EOD. At
no point does anything mark those facts as the agent's own narrative rather
than something the user said or an external source stated. That is the shape
behind the 8-week false memory (see the false-memory postmortem): the agent's
own words, laundered into evidence.

So the fix is provenance, not deletion. ``agent_authored`` is a sticky,
mode-independent tag on the triple — the same shape as ``source_gated`` (§9.12)
— and it does exactly one thing: such facts are withheld from the
auto-injected ``# Relevant Memories`` block. They stay fully queryable on
demand, they keep their authority, and nothing is lost except the silent
self-reinforcement.

**Why this is deterministic and not a skill (Rule 12).** Which vault paths are
agent-authored is not a judgment call or a tunable policy — it is a structural
invariant of the vault layout that CLAUDE.md fixes: ``agntspace-journal/agnt/``
is the AGENT-ONLY half of the journal ("agent writes, user reads"), and its
sibling ``user/`` is the user-only half ("agent reads, never writes"). A user
with different preferences does not get a different answer here, so it is
structure, not strategy.
"""

from __future__ import annotations

# Logical vault prefixes whose contents are written exclusively by the agent.
# These are the short-form `VaultPaths` prefixes used everywhere in code — NOT
# physical paths (see CLAUDE.md "Path resolution").
#
# `journal/agnt/` is the whole list today and that is not an oversight:
# memory/, and the wiki are agent-*derived* but are built FROM user content,
# and marking those would withhold most of the graph from retrieval — the
# opposite of what this is for. Only prose the agent authored about its own
# day belongs here. Add a prefix only when the same reasoning holds.
_AGENT_AUTHORED_PREFIXES: tuple[str, ...] = (  # arch:deterministic — vault-layout invariant, not strategy
    "journal/agnt/",
)


def is_agent_authored_source(source_file: str | None) -> bool:
    """True when ``source_file`` names prose the agent wrote about itself.

    Tolerant of the forms that actually reach it: leading ``./`` or ``/``,
    Windows backslashes, and the physical ``agntspace-journal/agnt/`` spelling
    as well as the logical ``journal/agnt/`` one — a caller that hands over a
    physical path should still be recognized rather than silently treated as
    user content (fail-closed on the thing we are trying to catch).

    Never raises; a non-string is simply not agent-authored.
    """
    if not source_file or not isinstance(source_file, str):
        return False
    p = source_file.replace("\\", "/").lstrip("./").lstrip("/")
    for prefix in _AGENT_AUTHORED_PREFIXES:
        if p.startswith(prefix):
            return True
        # Physical spelling: `journal/` maps to `agntspace-journal/`.
        if p.startswith("agntspace-" + prefix):
            return True
    return False
