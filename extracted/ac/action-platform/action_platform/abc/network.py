"""Where a deployed workload connects from, and the private network it is put in to reach its database."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Origin:
    """Where the workloads of a target connect from: `network` names the private network they always sit in, `joins` the kind of network the target can put them in, both spelled as the database provider of that network spells them; `target` is who says it."""

    target: str = ""
    network: str = ""
    joins: str = ""


@dataclass(frozen=True)
class Network:
    """A private network of one `kind`: where a workload is put to reach what answers only inside it."""

    kind: str
    region: str = ""
    subnets: tuple[str, ...] = ()
    security_groups: tuple[str, ...] = ()
