"""Pytest path setup for the Athena connector tests.

Puts both the repository root (so ``connectors`` imports) and the
``healthcloud-services`` package root (so ``hc.models...`` imports) on
``sys.path`` regardless of where pytest is invoked from."""

import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
_HC = os.path.join(_ROOT, "healthcloud-services")

for _p in (_ROOT, _HC):
    if _p not in sys.path:
        sys.path.insert(0, _p)
