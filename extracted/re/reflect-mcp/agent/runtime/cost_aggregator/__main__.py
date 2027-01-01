# @scry.bind impl~ca010008 design.transcript-cost-aggregator~748c9396
"""Module entrypoint: ``python -m agent.runtime.cost_aggregator``.

Delegates to ``aggregator._cli_main`` so the same parser handles both
single-wake invocation and ``--backfill`` mode.  Kept thin so the bulk
of the logic stays in ``aggregator.py`` where it can be unit-tested
without subprocessing.
"""

from __future__ import annotations

import sys

from .aggregator import _cli_main


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_cli_main())
