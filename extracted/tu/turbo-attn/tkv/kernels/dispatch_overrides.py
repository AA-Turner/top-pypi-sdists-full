# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Registry of scoped overrides used by kernel flag resolvers."

from __future__ import annotations

from typing import Any

OVERRIDES: dict[str, Any] = {}
