"""Node-group YAML round trip and checks behind ``flyte get/edit node-groups``.

Pure helpers over the ``NodeGroup`` proto; nothing here imports
``flyteplugins.union.remote``.
"""

from __future__ import annotations

import re

import yaml
from google.protobuf import json_format
from google.protobuf.message import Message
from google.protobuf.unknown_fields import UnknownFieldSet

from flyteplugins.union.internal.cluster.managed_definition_pb2 import NodeGroup as NodeGroupPb2


def unknown_field_paths(msg: Message, prefix: str = "") -> list[str]:
    """Paths of fields in `msg` (and its sub-messages) that this client's protos don't define.

    A server newer than the copied protos can return such fields. They survive a
    binary round trip but not the YAML one, so a full replace would drop them.
    """
    paths = [f"{prefix}#{f.field_number}" for f in UnknownFieldSet(msg)]
    for fd, value in msg.ListFields():
        name = f"{prefix}.{fd.name}" if prefix else fd.name
        if isinstance(value, Message):
            paths.extend(unknown_field_paths(value, name))
            continue
        if isinstance(value, (str, bytes)):
            continue
        # Repeated containers iterate through __getitem__, so try rather than check for
        # __iter__. Scalars raise TypeError; a map yields its keys, which are never messages here.
        try:
            items = list(value)
        except TypeError:
            continue
        for i, item in enumerate(items):
            if isinstance(item, Message):
                paths.extend(unknown_field_paths(item, f"{name}[{i}]"))
    return paths


_TPU_TOPOLOGY = re.compile(r"^\d+x\d+(x\d+)?$")
_TPU_ACCELERATOR_LABEL = "cloud.google.com/gke-tpu-accelerator"
_TPU_TOPOLOGY_LABEL = "cloud.google.com/gke-tpu-topology"


def tpu_topology_warnings(group: NodeGroupPb2) -> list[str]:
    """Advisory checks on a TPU group's topology, which the scheduler matches exactly.

    A TPU pool's topology is never derived here: the machine type only determines it for
    single-host slices. A missing or inconsistent value makes every TPU task infeasible on
    the pool without any error, so it is worth a warning before writing.
    """
    tpus = [a for a in group.accelerators if a.device.startswith("google-tpu")]
    if not tpus:
        return []
    warnings = []
    label = group.labels.get(_TPU_TOPOLOGY_LABEL, "")
    for a in tpus:
        if not _TPU_TOPOLOGY.match(a.partition_size):
            warnings.append(
                f"{group.name}: TPU accelerator {a.device} has no topology in partition_size "
                f"(expected AxB or AxBxC, got {a.partition_size or 'nothing'})"
            )
        elif label and label != a.partition_size:
            warnings.append(
                f"{group.name}: label {_TPU_TOPOLOGY_LABEL}={label} disagrees with "
                f"{a.device} partition_size {a.partition_size}"
            )
    if _TPU_ACCELERATOR_LABEL not in group.labels:
        warnings.append(f"{group.name}: TPU group has no {_TPU_ACCELERATOR_LABEL} label")
    return warnings


def _ordered(msg: Message, data: dict) -> dict:
    """Put a MessageToDict result back in field-number order, so the YAML reads like the proto."""
    order = [fd.name for fd in msg.DESCRIPTOR.fields]
    return {k: data[k] for k in sorted(data, key=lambda k: order.index(k) if k in order else len(order))}


def node_groups_to_yaml(node_groups: list[NodeGroupPb2]) -> str:
    """Render node groups as YAML, using proto field names, for editing or saving.

    Fields at their default value are included so every editable field is visible.
    Optional fields that are unset (e.g. `weight`) are left out.
    """
    data = {
        "node_groups": [
            _ordered(
                g,
                json_format.MessageToDict(
                    g, preserving_proto_field_name=True, always_print_fields_with_no_presence=True
                ),
            )
            for g in node_groups
        ]
    }
    return yaml.safe_dump(data, default_flow_style=False, sort_keys=False)


_UNDECLARED = "no node groups declared; to remove every node group, write 'node_groups: []'"


def node_groups_from_yaml(text: str) -> list[NodeGroupPb2]:
    """Parse node groups from YAML written by `node_groups_to_yaml` (or by hand).

    Accepts either a mapping with a `node_groups` list or a bare list. An explicit
    empty list declares no node groups. A document that declares nothing (empty,
    comments only, or a mapping without `node_groups`) is rejected rather than
    read as "remove every node group".
    """
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ValueError(f"invalid YAML: {e}") from e
    if data is None:
        raise ValueError(_UNDECLARED)
    if isinstance(data, dict):
        unknown = set(data) - {"node_groups"}
        if unknown:
            raise ValueError(f"unexpected top-level key(s): {', '.join(sorted(unknown))}; expected 'node_groups'")
        if "node_groups" not in data:
            raise ValueError(_UNDECLARED)
        data = data["node_groups"]
        if data is None:
            data = []
    if not isinstance(data, list):
        raise ValueError("'node_groups' must be a list")

    groups = []
    seen: set[str] = set()
    for i, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ValueError(f"node_groups[{i}] must be a mapping")
        try:
            group = json_format.ParseDict(entry, NodeGroupPb2())
        except json_format.ParseError as e:
            raise ValueError(f"node_groups[{i}] ({entry.get('name', '?')}): {e}") from e
        if group.name in seen:
            raise ValueError(f"node_groups[{i}]: duplicate name '{group.name}'; each node group needs a unique name")
        seen.add(group.name)
        groups.append(group)
    return groups
