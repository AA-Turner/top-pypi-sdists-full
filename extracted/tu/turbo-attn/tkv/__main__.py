# SPDX-License-Identifier: Apache-2.0
"""``python -m tkv``: the same command as the ``tkv`` console script."""

from tkv.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
