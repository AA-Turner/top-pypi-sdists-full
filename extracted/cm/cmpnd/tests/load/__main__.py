"""`python -m tests.load <drain|ingest> …` — one entry point for both rigs.

Two rigs behind one command because they are two halves of one measurement: the
server rig reports a slope, and that slope is the client rig's
`--append-us-per-span`. `sweep` drives the drain rig over its whole comparison
matrix in one process, which is what makes its ratios comparable. Run any of them
with `--help` for its knobs.
"""

from __future__ import annotations

import sys

USAGE = """usage: python -m tests.load <rig> [options]

rigs:
  drain    the SDK exporter behind a latency-injecting transport (no server)
  ingest   real streaming ingest against a running serve (no exporter)
  sweep    the drain rig's whole comparison matrix, as markdown tables

`python -m tests.load <rig> --help` lists that rig's options.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help"}:
        print(USAGE, end="")
        return 0

    rig, rest = args[0], args[1:]
    if rig == "drain":
        from tests.load import drain

        return drain.main(rest)
    if rig == "ingest":
        from tests.load import ingest

        return ingest.main(rest)
    if rig == "sweep":
        from tests.load import sweep

        return sweep.main(rest)

    print(f"unknown rig {rig!r}\n\n{USAGE}", end="", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
