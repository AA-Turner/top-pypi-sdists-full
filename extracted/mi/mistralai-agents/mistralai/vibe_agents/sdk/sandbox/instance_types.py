"""The sizes of Mistral Cloud instance types, and the memory limits of Node.js and Go in a sandbox of one."""

from collections.abc import Mapping

from mistralai.vibe.harness.runtime.logging import get_logger

logger = get_logger(__name__)

# CPU, memory and disk limits of each Mistral Cloud instance type, as Mistral Cloud's catalog lists them.
INSTANCE_TYPES = {
    "nano": ("250m", "256Mi", "2560Mi"),
    "micro": ("500m", "512Mi", "5Gi"),
    "small": ("1000m", "1Gi", "10Gi"),
    "medium": ("2000m", "2Gi", "20Gi"),
    "large": ("4000m", "4Gi", "40Gi"),
    "xlarge": ("8000m", "8Gi", "80Gi"),
    "2xlarge": ("16000m", "16Gi", "160Gi"),
    "eco-nano": ("100m", "256Mi", "2Gi"),
    "eco-micro": ("250m", "512Mi", "4Gi"),
    "eco-small": ("500m", "1Gi", "8Gi"),
    "eco-medium": ("1000m", "2Gi", "16Gi"),
    "eco-large": ("2000m", "4Gi", "20Gi"),
    "eco-xlarge": ("4000m", "8Gi", "20Gi"),
    "eco-2xlarge": ("8000m", "16Gi", "20Gi"),
}

# Node.js's limit covers its heap only, and the shell and the sandbox's own processes need the rest.
_RUNTIME_MEMORY_PERCENT = 75


def _runtime_memory_env(instance_type: str) -> dict[str, str]:
    """The environment that limits Node.js's heap and Go's memory to three quarters of the instance's memory.

    Each process gets the limit. Node.js sizes its heap from the memory it is given, but to at most half of it and no
    more than about 4 GiB; Go does not read it at all, so a Go build can use up the sandbox's memory. Empty for an
    instance type of unknown memory.
    """
    size = INSTANCE_TYPES.get(instance_type)
    if size is None:
        logger.warning(
            "No Node.js and Go memory limits for an instance type of unknown memory", instance_type=instance_type
        )
        return {}
    limit_mib = _mebibytes(size[1]) * _RUNTIME_MEMORY_PERCENT // 100
    return {"NODE_OPTIONS": f"--max-old-space-size={limit_mib}", "GOMEMLIMIT": f"{limit_mib}MiB"}


def with_runtime_memory_limits(env: Mapping[str, str], instance_type: str) -> dict[str, str]:
    """``env``, such as the worker's extra sandbox environment, with Node.js's and Go's memory limits added.

    A limit ``env`` already sets is kept: ``--max-old-space-size`` in its ``NODE_OPTIONS``, or its ``GOMEMLIMIT``.
    Its other ``NODE_OPTIONS``, such as ``--enable-source-maps``, keep Node.js's limit next to them.
    """
    limits = _runtime_memory_env(instance_type)
    result = dict(env)
    if not limits:
        return result
    node_options = result.get("NODE_OPTIONS")
    if node_options is None:
        result["NODE_OPTIONS"] = limits["NODE_OPTIONS"]
    elif "--max-old-space-size" not in node_options:
        result["NODE_OPTIONS"] = f"{node_options} {limits['NODE_OPTIONS']}"
    result.setdefault("GOMEMLIMIT", limits["GOMEMLIMIT"])
    return result


def _mebibytes(quantity: str) -> int:
    if quantity.endswith("Gi"):
        return int(quantity.removesuffix("Gi")) * 1024
    return int(quantity.removesuffix("Mi"))
