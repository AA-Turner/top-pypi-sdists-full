"""
Governance Signal — content freshness tracker.

Tracks per-source check timestamps so research wakes can skip sources that
haven't changed, and prioritize sources that are overdue.

Usage (CLI):
  reflect-freshness status              # table of all sources + days since last check
  reflect-freshness stale               # list sources overdue for a check (by frequency)
  reflect-freshness record <source_id> [--new] [--headline TEXT]
                                        # record a fetch; --new = found new content

Usage (Python):
  from agent.lib.freshness import load, record_check, get_stale, summary_table
  state = load()
  record_check("euaiact_com", had_new_content=True, headline="New enforcement FAQ published")
  print(summary_table(state))
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

# ── paths ─────────────────────────────────────────────────────────────────────

ROOT = instance_root()
FRESHNESS_PATH = ROOT / "agent/content/freshness.yaml"


# ── load / save ───────────────────────────────────────────────────────────────

def _require_yaml() -> None:
    if yaml is None:
        raise ImportError("PyYAML not installed. Run: uv add pyyaml")


def load() -> dict:
    """Load freshness.yaml and return the full dict."""
    _require_yaml()
    with open(FRESHNESS_PATH) as f:
        return yaml.safe_load(f)


def save(state: dict) -> None:
    """Write state back to freshness.yaml, preserving structure."""
    _require_yaml()
    with open(FRESHNESS_PATH, "w") as f:
        yaml.dump(state, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


# ── record ────────────────────────────────────────────────────────────────────

def record_check(
    source_id: str,
    had_new_content: bool = False,
    headline: Optional[str] = None,
    state: Optional[dict] = None,
    _save: bool = True,
) -> dict:
    """
    Record that source_id was checked right now.

    Args:
        source_id:        Key in freshness.yaml sources map.
        had_new_content:  True if this fetch found something new worth including.
        headline:         One-liner describing the new finding (only recorded if had_new_content).
        state:            Pass existing state to avoid a double-load; load from disk if None.
        _save:            Write back to disk after updating (set False for batch updates).

    Returns:
        Updated state dict.
    """
    if state is None:
        state = load()

    sources = state.get("sources", {})
    if source_id not in sources:
        raise KeyError(f"Unknown source_id: {source_id!r}. Add it to freshness.yaml first.")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    src = sources[source_id]
    src["last_checked"] = now
    src["check_count"] = (src.get("check_count") or 0) + 1

    if had_new_content:
        src["last_new_content"] = now
        if headline is not None:
            src["last_headline"] = headline

    if _save:
        save(state)

    return state


# ── query ─────────────────────────────────────────────────────────────────────

def _days_since(ts: Optional[str]) -> Optional[float]:
    """Return days since an ISO 8601 timestamp string, or None if null."""
    if ts is None:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        return delta.total_seconds() / 86400
    except (ValueError, TypeError):
        return None


def get_stale(state: Optional[dict] = None) -> list[dict]:
    """
    Return sources that are overdue for a check, sorted by urgency (most overdue first).

    A source is overdue if:
      - It has never been checked (last_checked is null), OR
      - days since last_checked >= frequency_days

    Each returned item: {source_id, name, url, days_since_check, frequency_days, overdue_by}
    """
    if state is None:
        state = load()

    stale = []
    for sid, src in state.get("sources", {}).items():
        freq = src.get("frequency_days", 7)
        days = _days_since(src.get("last_checked"))

        if days is None:
            overdue_by = float("inf")
        elif days >= freq:
            overdue_by = days - freq
        else:
            continue  # not stale

        stale.append({
            "source_id": sid,
            "name": src.get("name", sid),
            "url": src.get("url", ""),
            "days_since_check": days,
            "frequency_days": freq,
            "overdue_by": overdue_by,
        })

    stale.sort(key=lambda x: (0 if x["overdue_by"] == float("inf") else -x["overdue_by"]))
    return stale


def summary_table(state: Optional[dict] = None) -> str:
    """
    Return a markdown table of all sources with freshness info.
    Suitable for pasting into a wake report or research doc.
    """
    if state is None:
        state = load()

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        f"## Content Freshness — {now_str}",
        "",
        "| Source ID | Name | Last Checked | Days Since | Freq | Status |",
        "|-----------|------|-------------|-----------|------|--------|",
    ]

    for sid, src in state.get("sources", {}).items():
        last = src.get("last_checked") or "—"
        freq = src.get("frequency_days", 7)
        days = _days_since(src.get("last_checked"))

        if days is None:
            days_str = "never"
            status = "⚠ never checked"
        else:
            days_str = f"{days:.1f}d"
            status = "✓ fresh" if days < freq else f"⚠ overdue {days - freq:.1f}d"

        lines.append(f"| `{sid}` | {src.get('name', sid)} | {last[:10] if last != '—' else '—'} | {days_str} | {freq}d | {status} |")

    return "\n".join(lines)


# ── CLI ───────────────────────────────────────────────────────────────────────

def _cli() -> None:
    args = sys.argv[1:]

    if not args or args[0] in ("status", "table"):
        state = load()
        print(summary_table(state))
        return

    if args[0] == "stale":
        state = load()
        stale = get_stale(state)
        if not stale:
            print("All sources are fresh.")
            return
        print(f"{'Source ID':<25} {'Freq':>5} {'Days Since':>11} {'Overdue By':>11}")
        print("-" * 55)
        for s in stale:
            days_str = "never" if s["days_since_check"] is None else f"{s['days_since_check']:.1f}d"
            over_str = "∞" if s["overdue_by"] == float("inf") else f"{s['overdue_by']:.1f}d"
            print(f"{s['source_id']:<25} {s['frequency_days']:>4}d {days_str:>11} {over_str:>11}")
        return

    if args[0] == "record":
        if len(args) < 2:
            print("Usage: reflect-freshness record <source_id> [--new] [--headline TEXT]")
            sys.exit(1)
        source_id = args[1]
        had_new = "--new" in args
        headline = None
        if "--headline" in args:
            idx = args.index("--headline")
            if idx + 1 < len(args):
                headline = args[idx + 1]
        record_check(source_id, had_new_content=had_new, headline=headline)
        status = "new content found" if had_new else "no new content"
        print(f"Recorded check for {source_id!r}: {status}")
        if headline:
            print(f"  Headline: {headline}")
        return

    print(f"Unknown command: {args[0]!r}")
    print("Commands: status, stale, record")
    sys.exit(1)


if __name__ == "__main__":
    _cli()
