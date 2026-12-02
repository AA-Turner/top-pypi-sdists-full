"""Entry point for ``python -m methodology_framework <subcommand>``."""

from __future__ import annotations

import sys


def main() -> None:
    """Route subcommands to their implementations."""
    if len(sys.argv) < 2:
        print("Usage: python -m methodology_framework <subcommand>", file=sys.stderr)
        print("Available subcommands: bootstrap-jira", file=sys.stderr)
        sys.exit(1)

    subcommand = sys.argv[1]

    if subcommand == "bootstrap-jira":
        from methodology_framework.bootstrap_jira import main as bootstrap_main

        sys.exit(bootstrap_main(sys.argv[2:]))
    else:
        print(f"Unknown subcommand: {subcommand}", file=sys.stderr)
        print("Available subcommands: bootstrap-jira", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
