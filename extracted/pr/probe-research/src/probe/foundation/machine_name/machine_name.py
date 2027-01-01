"""What a machine is called in every list, so two of them never give it two names."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

#: A hostname that only says an address (`ip-10-0-3-7.ec2.internal`).
_ADDRESS_HOSTNAME = re.compile(r"(?:ip-)?\d{1,3}(?:[.-]\d{1,3}){3}(?:\.|$)", re.IGNORECASE)


def get_machine_name(node: Mapping[str, Any]) -> str:
    """What a person calls the machine: its hostname. Its key (a cloud's id, or a random one) only when that is an
    address or missing. Not the name given in the dashboard: `compute disable` takes a hostname or a key."""
    hostname = str(node.get("hostname") or "")
    named = "" if _ADDRESS_HOSTNAME.match(hostname) else hostname
    return named or str(node.get("machine_key") or hostname or node.get("id") or "-")
