"""Substrate-shared YAML emitter helpers.

Registers a representer (for both ``yaml.SafeDumper`` and the default
``yaml.Dumper``) that emits multi-line strings as ``|`` block scalars
rather than double-quoted escape sequences. The fix is global once
this module is imported anywhere in the process.

Use :func:`safe_dump` whenever the substrate writes YAML to disk for
a human- or agent-touched file (schedules, manifests, status, config).
Substrate-internal ``.jsonl`` event logs stay JSON; this helper only
applies to YAML state files.

Substrate defaults:
  - ``default_flow_style=False`` — block style, not inline
  - ``sort_keys=True`` — deterministic key ordering for diff-friendliness
  - ``allow_unicode=True`` — preserve UTF-8 directly, no \\u escapes
"""

# @scry.entry
# id: code.yaml-io~33f23388
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:yaml"
#   - "yaml"
#   - "topic:emitter"
#   - "emitter"
#   - "scope:substrate"
#   - "substrate"
#   - "topic:block-scalar"
#   - "block-scalar"
#   - "topic:multiline"
#   - "multiline"
# summary: >
#   Substrate-shared YAML emitter helper. Registers a SafeDumper +
#   Dumper representer so multi-line strings emit as `|` block
#   scalars rather than double-quoted escape sequences, and exports
#   a `safe_dump(...)` convenience wrapper with substrate defaults
#   (`default_flow_style=False`, `sort_keys=True`,
#   `allow_unicode=True`). Importing this module anywhere registers
#   the representer process-wide for both SafeDumper and the default
#   Dumper.
#   Also: yaml emitter, block scalar, multiline string yaml, pipe
#   representer, yaml.safe_dump helper, agent/lib/yaml_io,
#   YAML for state JSON for web transfer, schedule yaml emitter,
#   status yaml emitter, daily-thonk.yaml multiline fix.
# rationale: >
#   Without this shared helper, every `yaml.safe_dump` call site
#   emits multi-line strings as ugly escaped one-liners, and the
#   fix has to be repeated at each call site. Centralizing the
#   representer here means future YAML emitters get the right
#   shape for free.
# applies: emitting YAML containing multi-line strings, writing schedule files, writing status.yaml, writing freshness state, choosing between yaml.safe_dump and the substrate helper
# seeded_questions:
#   - "Why is daily-thonk.yaml emitting escaped multi-line strings?"
#   - "How do I get `|` block scalars in YAML output?"
#   - "Where is the substrate's YAML emitter helper?"
#   - "yaml_io module"
#   - "yaml safe_dump representer"
#   - "agent/lib/yaml_io.py"
# @scry.entry.end

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def _str_representer(dumper: yaml.Dumper, data: str) -> yaml.ScalarNode:
    """Represent a string as a `|` block scalar when it contains a newline."""
    if "\n" in data:
        return dumper.represent_scalar(
            "tag:yaml.org,2002:str", data, style="|"
        )
    return dumper.represent_scalar("tag:yaml.org,2002:str", data)


# Register globally for both SafeDumper and the default Dumper so any
# downstream `yaml.safe_dump(...)` or `yaml.dump(...)` call benefits
# the moment this module is imported.
yaml.add_representer(str, _str_representer, Dumper=yaml.SafeDumper)
yaml.add_representer(str, _str_representer)


def safe_dump(data: Any, **kwargs: Any) -> str:
    """`yaml.safe_dump` with substrate defaults.

    Keys callers can still override by passing them explicitly:
    ``default_flow_style``, ``sort_keys``, ``allow_unicode``. The
    multi-line `|` representer is non-overridable (intentional —
    fixing it back to escape-style would be the bug this helper
    exists to prevent).
    """
    kwargs.setdefault("default_flow_style", False)
    kwargs.setdefault("sort_keys", True)
    kwargs.setdefault("allow_unicode", True)
    return yaml.safe_dump(data, **kwargs)


def safe_dump_atomic(path: Path | str, data: Any, **kwargs: Any) -> None:
    """Write YAML to ``path`` via tmp→rename, using substrate defaults.

    Atomic in the same-filesystem sense: write to ``{path}.tmp``,
    fsync, ``os.replace`` to the final name. Caller is responsible
    for any external locking.
    """
    import os

    p = Path(path)
    tmp = p.with_suffix(p.suffix + ".tmp")
    text = safe_dump(data, **kwargs)
    tmp.write_text(text, encoding="utf-8")
    try:
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
    except OSError:
        # fsync best-effort; rename below is still atomic
        pass
    os.replace(str(tmp), str(p))


__all__ = ["safe_dump", "safe_dump_atomic"]
