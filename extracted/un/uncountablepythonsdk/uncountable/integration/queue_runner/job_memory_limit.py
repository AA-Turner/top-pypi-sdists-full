import logging
import pathlib
import sys
from enum import StrEnum

import psutil

if sys.platform != "win32":
    import resource

_CGROUP_V2_MEMORY_MAX = pathlib.Path("/sys/fs/cgroup/memory.max")
_CGROUP_V1_MEMORY_LIMIT = pathlib.Path("/sys/fs/cgroup/memory/memory.limit_in_bytes")
_CGROUP_V2_NO_LIMIT_VALUE = "max"
_CGROUP_V1_NO_LIMIT_SENTINEL_BYTES = 2**63 - 1

_MEMORY_LIMIT_FRACTION_CGROUP = 0.75
_MEMORY_LIMIT_FRACTION_HOST = 0.9

_BYTES_PER_GIB = 1024**3

_logger = logging.getLogger(__name__)


class _MemoryLimitSource(StrEnum):
    CGROUP = "cgroup"
    HOST = "host"


def _get_cgroup_memory_limit_bytes() -> int | None:
    for cgroup_path in (_CGROUP_V2_MEMORY_MAX, _CGROUP_V1_MEMORY_LIMIT):
        if not cgroup_path.exists():
            continue
        raw = cgroup_path.read_text().strip()
        if raw == _CGROUP_V2_NO_LIMIT_VALUE:
            return None
        value = int(raw)
        if value >= _CGROUP_V1_NO_LIMIT_SENTINEL_BYTES:
            return None
        return value
    return None


def apply_job_memory_limit() -> None:
    if sys.platform != "win32":
        cgroup_limit_bytes = _get_cgroup_memory_limit_bytes()
        if cgroup_limit_bytes is not None:
            limit_bytes = int(cgroup_limit_bytes * _MEMORY_LIMIT_FRACTION_CGROUP)
            limit_source = _MemoryLimitSource.CGROUP
        else:
            limit_bytes = int(
                psutil.virtual_memory().total * _MEMORY_LIMIT_FRACTION_HOST
            )
            limit_source = _MemoryLimitSource.HOST
        resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))
        _logger.info(
            "RLIMIT_AS set to %.2f GiB (source: %s)",
            limit_bytes / _BYTES_PER_GIB,
            limit_source,
        )
