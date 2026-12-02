"""The output rule for namespaced commands.

A namespaced read, such as `cmpnd traces show` or `cmpnd tool-servers list`, prints
the platform's JSON by default, and a human view is an opt-in flag: `--tree` and
`--timeline` on `traces show`, `--text` on the reads below. An action command may
print a short result instead and take `--json` for the whole answer, as
`cmpnd programs create` prints the id. The top-level commands (`cmpnd ps`,
`cmpnd status`) are the human loop: they render text and take `--json`.
`tests/test_cli/test_parity.py` refuses a namespaced read that offers `--json`.
"""

from __future__ import annotations

import argparse


def add_text_flag(parser: argparse.ArgumentParser) -> None:
    """Give a namespaced read the opt-in `--text` view.

    Some reads rendered text by default and took `--json` before the CLI settled on
    the rule, so `--json` stays accepted and hidden, and a script that passes it
    keeps working.
    """
    parser.add_argument("--text", action="store_true", help="Render for a person instead of printing JSON")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
