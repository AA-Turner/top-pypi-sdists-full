# SPDX-License-Identifier: Apache-2.0
"""Report exact-key kernel entries available before a share fill starts."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

_REQUIRED_SIDECARS = (".so", ".sources.sha256", ".so.sha256")
_DEFAULT_SAMPLE_SIZE = 10


def inspect_entries(
    entries: list[str], share: Path | None
) -> tuple[list[str], list[tuple[str, str]]]:
    "Split manifest entries into complete entries and misses."
    hits: list[str] = []
    misses: list[tuple[str, str]] = []
    for entry in sorted(set(entries)):
        module = os.path.basename(entry).rsplit("-", 2)[0]
        path = share / "_tkv_gen" / entry if share is not None else None
        if path is None:
            misses.append((entry, "kernel share is not mounted"))
            continue
        absent = [
            suffix for suffix in _REQUIRED_SIDECARS if not (path / f"{module}{suffix}").is_file()
        ]
        if absent:
            misses.append((entry, "missing " + ", ".join(absent)))
        else:
            hits.append(entry)
    return hits, misses


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("share", nargs="?", default="")
    parser.add_argument("--sample-size", type=int, default=_DEFAULT_SAMPLE_SIZE)
    args = parser.parse_args(argv)
    if args.sample_size < 0:
        parser.error("--sample-size must be non-negative")

    entries = [line.strip() for line in args.manifest.read_text().splitlines() if line.strip()]
    share = Path(args.share) if args.share and Path(args.share).is_dir() else None
    hits, misses = inspect_entries(entries, share)
    total = len(set(entries))
    print(
        f"bake_store_kernels: kernel share has {len(hits)}/{total} complete exact-key entries; "
        f"{len(misses)} miss(es)",
        file=sys.stderr,
    )
    for entry, reason in misses[: args.sample_size]:
        print(f"bake_store_kernels: missing: {entry} ({reason})", file=sys.stderr)
    omitted = len(misses) - min(len(misses), args.sample_size)
    if omitted:
        print(f"bake_store_kernels: {omitted} additional miss(es) omitted", file=sys.stderr)
    # Retain the old stdout contract: the count is the final line consumed by
    # build_engine.sh; the preceding line remains useful in its job log.
    print(f"bake_store_kernels: {len(hits)} of {total} module(s) on the share")
    print(len(misses))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
