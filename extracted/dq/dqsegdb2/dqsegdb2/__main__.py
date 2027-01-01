# DQSEGDB2
# Copyright 2024-2026 Cardiff University
# SPDX-License-Identifier: GPL-3.0-or-later

"""Module-execution entry point for DQSEGDB2."""

import sys

from dqsegdb2.cli import cli

if __name__ == "__main__":
    sys.exit(cli())
