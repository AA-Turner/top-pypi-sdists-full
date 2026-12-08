# SPDX-License-Identifier: Apache-2.0
"Report kernel-share hits, compilations, and holes."

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from bisect import bisect_left
from collections import Counter, defaultdict

from tkv.config import tkv_flags

# The share's generation directories (tkv/kernels/_jit_share.py ``_GEN_DIR``); an entry id is
# ``<generation>/<module>-<key>`` and its directory ``<root>/_tkv_gen/<generation>/<module>-<key>-<arch tag>``.
_GEN_DIR = "_tkv_gen"
# Only the office mirror's tree carries this status directory; its exact kernel-wants lane (ansible
# files/k8scache-mirror-kernel-wants) records each pass over the CPU builders' marks
# (scripts/ci/mark_kernel_mirror.py) there. A node that reads the origin has no receipt to check.
_MIRROR_STATUS = ".mirror-status"
_WANTS_RECEIPT = "kernel-wants.json"


def _read_jsonl(path: str) -> list[dict]:
    if not path or not os.path.isfile(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def _read_ids(path: str) -> set[str]:
    if not path or not os.path.isfile(path):
        return set()
    with open(path, encoding="utf-8") as fh:
        return {line.strip() for line in fh if line.strip()}


def _kernel_names(rows: list[dict]) -> set[str]:
    """Module names the kernel recipes of a recording build (``jit_prebuild`` manifests).

    A recipe names its ``cache_name``; the module built from it carries ``_li``
    under line-info JIT flags and ``_dev`` when it is the device-only unit
    (``_devmod.py``), in that order.
    """
    names: set[str] = set()
    for r in rows:
        cache_name = r.get("cache_name")
        if r.get("kind") == "kernel" and cache_name:
            names.update(f"{cache_name}{li}{dev}" for li in ("", "_li") for dev in ("", "_dev"))
    return names


def visible(expect: set[str], root: str) -> int:
    """How many of the expected entries the share at ``root`` shows right now (one listing per generation)."""
    by_gen: dict[str, list[str]] = defaultdict(list)
    for entry in expect:
        gen, _, rest = entry.partition("/")
        by_gen[gen].append(rest)
    seen = 0
    for gen, rests in by_gen.items():
        try:
            names = sorted(os.listdir(os.path.join(root, _GEN_DIR, gen)))
        except OSError:
            continue
        for rest in rests:
            i = bisect_left(names, rest + "-")
            seen += i < len(names) and names[i].startswith(rest + "-")
    return seen


def await_visible(
    expect: set[str], root: str, wait_s: float, poll_s: float = 15.0
) -> tuple[int, float]:
    """Wait until the share shows every expected entry, or ``wait_s`` passes; return (visible, seconds waited).

    The build jobs publish to the share on their own mount and a lane's pod reads it through its node's
    view of the share, which can trail the publish (a pod started 28 s after the build finished saw 197 of
    its 479 modules). Waiting is not a verdict: what is still missing afterwards is a hole and fails
    ``--assert-warm`` as before.
    """
    t0 = time.monotonic()
    seen = visible(expect, root)
    while seen < len(expect) and time.monotonic() - t0 < wait_s:
        time.sleep(min(poll_s, max(0.0, wait_s - (time.monotonic() - t0))))
        seen = visible(expect, root)
    return seen, time.monotonic() - t0


def mirror_receipt(
    expect: set[str], root: str, now: float | None = None
) -> tuple[str, bool] | None:
    """The mirror's kernel-wants receipt as one line and whether it is absent; None off a mirror.

    A builder marks the module directories of its list under the sha256 of their sorted lines;
    the receipt gives each mark's ``ids``, the same digest over the entry IDs, which is what
    names this list's mark (a mirror older than that names it only by a mark of bare IDs).
    """
    status = os.path.join(os.path.dirname(os.path.normpath(root)), _MIRROR_STATUS)
    if not os.path.isdir(status):
        return None
    path = os.path.join(status, _WANTS_RECEIPT)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return (
            f"no {path}: the mirror's exact kernel-wants lane has never reported, so only its slow "
            "full scan brings these entries",
            True,
        )
    except (OSError, ValueError) as exc:
        return f"{path} is unreadable: {exc}", True
    if not isinstance(data, dict):
        return f"{path} is not a receipt object", True
    name = hashlib.sha256(("\n".join(sorted(expect)) + "\n").encode()).hexdigest() + ".txt"
    try:
        age = f"{(time.time() if now is None else now) - float(data['ended']):.0f} s ago"
    except (KeyError, TypeError, ValueError):
        age = "at an unrecorded time"
    line = (
        f"mirror kernel-wants receipt: last pass ended {age}, rc={data.get('rc')}, "
        f"{data.get('resolved')}/{data.get('requested')} IDs resolved"
    )
    for mark in data.get("marks") or []:
        if isinstance(mark, dict) and name in (mark.get("ids"), mark.get("name")):
            return (
                f"{line}; this list's mark {name[:12]}: {mark.get('resolved')}/"
                f"{mark.get('requested')} resolved, done={mark.get('done')}",
                False,
            )
    return f"{line}; this list's mark {name[:12]} was not in that pass", False


def new_modules(before: list[dict], recorded: list[dict]) -> set[str]:
    """Modules this run recorded that the recipe set it started from lacked.

    Nothing builds a module nobody had recorded, so the share cannot hold it:
    its first compile is how the recording is made, and the next build replays
    it. An empty ``before`` says nothing about what the set held, so it names
    no module as new. A module reached through a ``call`` recipe has no name in
    the recording and is never new here.
    """
    known = _kernel_names(before)
    return _kernel_names(recorded) - known if known else set()


def report(
    hits: list[dict],
    builds: list[dict],
    expect: set[str] | None,
    expect_all: bool,
    new: set[str] | None = None,
) -> dict:
    """The counts and the holes, as plain data (what the tests check).

    ``holes`` are modules the share held when the run began, or should have;
    ``new_holes`` are those among them that ``new`` names, which only this run
    recorded.
    """
    if expect_all:
        hole_rows = list(builds)
    elif expect:
        hole_rows = [b for b in builds if b.get("entry") in expect]
    else:
        hole_rows = []
    names = {b.get("name", "?") for b in hole_rows}
    new_holes = sorted(names & (new or set()))
    holes = sorted(names - set(new_holes))
    # Why each hole was compiled instead of copied (tkv/kernels/_jit_share.py ``note_build``).
    reasons = Counter(
        b.get("share") or "no reason recorded" for b in hole_rows if b.get("name", "?") in holes
    )
    return {
        "hits": len({h.get("entry") or h.get("name") for h in hits}),
        "compiled": len(builds),
        "compile_s": round(sum(float(b.get("seconds") or 0) for b in builds), 1),
        "holes": holes,
        "new_holes": new_holes,
        "reasons": dict(reasons),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--label", required=True)
    ap.add_argument("--hits", default="")
    ap.add_argument("--builds", default="")
    ap.add_argument("--expect", default="", help="share ids the share should have had")
    ap.add_argument("--expect-all", action="store_true", help="every compile is a hole")
    ap.add_argument("--assert-warm", action="store_true", help="fail on a hole")
    ap.add_argument(
        "--recipes-before",
        default="",
        help="the recipe manifests as the run began; with --recipes, a hole for a module only "
        "this run recorded is a recorded warning, not a failure",
    )
    ap.add_argument("--recipes", default="", help="the recipes this run recorded")
    ap.add_argument(
        "--await-visible",
        type=float,
        default=0.0,
        metavar="SECONDS",
        help="before anything else: wait up to this long for the share at $TKV_KERNEL_SHARE_DIR to show every "
        "--expect entry, print how many it showed, and exit 0 (the run's own report judges the holes)",
    )
    args = ap.parse_args(argv)

    if args.await_visible:
        expect = _read_ids(args.expect)
        root = tkv_flags().kernel_share_dir or ""
        if expect and root:
            seen, waited = await_visible(expect, root, args.await_visible)
            print(
                f"=== kernel share [{args.label}]: {seen} of {len(expect)} expected entries visible "
                f"after {waited:.0f} s ==="
            )
            receipt = mirror_receipt(expect, root)
            if receipt:
                line, missing = receipt
                if missing:
                    print(f"::warning title=kernel share mirror receipt ({args.label})::{line}")
                else:
                    print(f"=== kernel share [{args.label}]: {line} ===")
        return 0

    r = report(
        _read_jsonl(args.hits),
        _read_jsonl(args.builds),
        _read_ids(args.expect) if args.expect else None,
        args.expect_all,
        new_modules(_read_jsonl(args.recipes_before), _read_jsonl(args.recipes)),
    )
    line = (
        f"kernel share [{args.label}]: {r['hits']} module(s) copied from the share, "
        f"{r['compiled']} compiled ({r['compile_s']} s of nvcc), {len(r['holes'])} hole(s)"
        + (f", {len(r['new_holes'])} new module(s) recorded" if r["new_holes"] else "")
    )
    print(f"=== {line} ===")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"- {line}\n")
        except OSError:
            pass
    if r["new_holes"]:
        print(
            f"::warning title=kernel share: new module ({args.label})::{len(r['new_holes'])} "
            f"module(s) no earlier recipe set named were compiled here and are recorded, so the "
            f"next build puts them on the share: {' '.join(r['new_holes'][:40])}"
        )
    if r["holes"]:
        why = "; ".join(
            f"{n} x {k}" for k, n in sorted(r["reasons"].items(), key=lambda kv: -kv[1])
        )
        names = " ".join(r["holes"][:40]) + (" ..." if len(r["holes"]) > 40 else "")
        level = "error" if args.assert_warm else "warning"
        print(
            f"::{level} title=kernel share hole ({args.label})::{len(r['holes'])} module(s) "
            f"the share should have held were compiled here: {names}. Why, by count: "
            f"{why}."
        )
        if args.assert_warm:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
