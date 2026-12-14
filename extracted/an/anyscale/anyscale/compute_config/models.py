from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import re
from typing import (
    Any,
    ClassVar,
    DefaultDict,
    Dict,
    Iterator,
    List,
    Optional,
    Sequence,
    Tuple,
    Union,
)
import warnings

from anyscale._private.models import ModelBase, ModelEnum


ResourceDict = Dict[str, float]
LabelDict = Dict[str, str]
AdvancedInstanceConfigDict = Dict[str, Any]

# CPU architecture constants
CPU_ARCHITECTURE_X86_64 = "x86_64"
CPU_ARCHITECTURE_ARM64 = "arm64"

# TPU configuration constants
# See: https://cloud.google.com/kubernetes-engine/docs/concepts/plan-tpus
TPU_DOCS_URL = "https://cloud.google.com/kubernetes-engine/docs/concepts/plan-tpus"
REQUIRED_TPU_NODE_SELECTORS = [
    "cloud.google.com/gke-tpu-topology",
    "cloud.google.com/gke-tpu-accelerator",
]
# Ray labels that can be used to derive TPU node selectors (alternative to explicit node selectors)
RAY_TPU_ACCELERATOR_LABEL = "ray.io/accelerator-type"
RAY_TPU_TOPOLOGY_LABEL = "ray.io/tpu-topology"

# The required label that limits the instance families a declarative node may use. Its grammar
# and rules follow backend/tests/fixtures/instance_family_selector_cases.json, which the backend,
# the cluster manager, and the console also replay. The CLI ships as its own wheel, so it keeps
# its own copy of the parser. The grammar of this label and of ray.io/accelerator-type may widen
# and never narrow, because the backend validates every stored config on read. A widening
# deploys the admin zone first, the backend and console next, and the CLI last.
INSTANCE_FAMILY_LABEL = "anyscale.com/instance-family"
_MAX_INSTANCE_FAMILIES = 16
_MAX_INSTANCE_FAMILY_NAME_LENGTH = 24
_INSTANCE_FAMILY_NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
_LABEL_SELECTOR_RESERVED_CHARACTERS = frozenset("(),! ")

_GIB = 1024 * 1024 * 1024

# The ray.io/accelerator-type required label names one accelerator model, such as L4, or a set of
# models, such as in(A10G, L4), any one of which the node may use. Its grammar and rules follow
# backend/tests/fixtures/accelerator_selector_cases.json, which the backend, the cluster manager,
# and the console also replay. required_resources.accelerator and the same label in labels are
# aliases that each name one model. The backend owns the limit on the models of a set, so this
# wheel accepts a set of any size that a newer backend accepts.
# A model name is a Ray label value: 1 to 63 characters that start and end with a letter or digit.
_ACCELERATOR_NAME_PATTERN = re.compile(r"[A-Za-z0-9]([A-Za-z0-9_.-]{0,61}[A-Za-z0-9])?")


class _InstanceFamilySelectorError(ValueError):
    """A refused instance family selector. ``code`` is an error code of the shared fixture."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _split_label_selector(value: str) -> Optional[Tuple[List[str], bool]]:
    """The names a label selector value holds, as written, and whether it is negated.

    It accepts ``name``, ``!name``, ``in(a, b)``, and ``!in(a, b)``, with at most one space after
    a comma, and returns None for any other structure. It checks structure only.
    """
    negated = value.startswith("!")
    if negated:
        value = value[1:]
    if not value:
        return None
    if not value.startswith("in("):
        return ([value], negated) if _is_selector_name(value) else None
    body = value[len("in(") :]
    end = body.find(")")
    if end < 0 or end != len(body) - 1:
        return None
    names = []
    for i, part in enumerate(body[:end].split(",")):
        name = part[1:] if i > 0 and part.startswith(" ") else part
        if not _is_selector_name(name):
            return None
        names.append(name)
    return names, negated


def _is_selector_name(name: str) -> bool:
    return bool(name) and not any(c in _LABEL_SELECTOR_RESERVED_CHARACTERS for c in name)


def _parse_instance_family_selector(value: str) -> Tuple[Tuple[str, ...], bool]:
    """The families an anyscale.com/instance-family value names, lowercased and sorted, and
    whether the value excludes them. A refused value raises _InstanceFamilySelectorError. A value
    holding any non-ASCII character is malformed, refused before case is folded, because Unicode
    folding maps some non-ASCII letters to ASCII ones."""
    malformed = _InstanceFamilySelectorError(
        "malformed",
        f"'{INSTANCE_FAMILY_LABEL}: {value}' must be one instance family, such as g6e, or a "
        f"set of up to {_MAX_INSTANCE_FAMILIES} families, such as in(g6, gr6), with an "
        "optional leading ! to exclude them. A family is lowercase letters and digits in "
        "hyphen-separated parts, starts with a letter, and is at most "
        f"{_MAX_INSTANCE_FAMILY_NAME_LENGTH} characters. In YAML, quote a value that starts "
        'with !, such as "!in(g5, g6e)".',
    )
    if not value.isascii():
        raise malformed
    split = _split_label_selector(value.lower())
    if split is None:
        raise malformed
    names, exclude = split
    for name in names:
        too_long = len(name) > _MAX_INSTANCE_FAMILY_NAME_LENGTH
        if too_long or not _INSTANCE_FAMILY_NAME_PATTERN.fullmatch(name):
            raise malformed
    families = sorted(names)
    for previous, name in zip(families, families[1:]):
        if name == previous:
            raise _InstanceFamilySelectorError(
                "duplicate_name",
                f"'{INSTANCE_FAMILY_LABEL}: {value}' names family {name} more than once.",
            )
    if len(families) > _MAX_INSTANCE_FAMILIES:
        raise _InstanceFamilySelectorError(
            "too_many_names",
            f"'{INSTANCE_FAMILY_LABEL}: {value}' names {len(families)} families, and a "
            f"selector names at most {_MAX_INSTANCE_FAMILIES}.",
        )
    return tuple(families), exclude


def _validate_max_resources(
    required_resources: "PhysicalResources", cpu: int, memory_bytes: int
) -> None:
    """Raises ValueError when a max is below its request. A max bounds the host from above.
    Memory is compared in whole GiB, as the instance search reads it, so a max needs memory of
    at least 1 GiB. The backend owns the cap on a max."""
    max_cpu = required_resources.max_CPU
    if max_cpu is not None and max_cpu < cpu:
        raise ValueError(
            f"'required_resources.max_CPU' ({max_cpu}) must be at least "
            f"'required_resources.CPU' ({cpu})."
        )
    if required_resources.max_memory is None:
        return
    memory_gib = memory_bytes // _GIB
    max_memory_gib = _parse_memory_string(required_resources.max_memory) // _GIB
    if memory_gib < 1:
        raise ValueError(
            "'required_resources.max_memory' needs 'required_resources.memory' of at least 1Gi, "
            f"but memory is {_format_bytes_to_memory_string(memory_bytes)}."
        )
    if max_memory_gib < memory_gib:
        raise ValueError(
            f"'required_resources.max_memory' ({max_memory_gib}Gi) must be at least "
            f"'required_resources.memory' ({memory_gib}Gi), compared in whole GiB."
        )


# True while the models of a config the API served are built. See stored_config_context.
_STORED_CONFIG: ContextVar[bool] = ContextVar("_STORED_CONFIG", default=False)


@contextmanager
def stored_config_context() -> Iterator[None]:
    """Builds the node models inside it as a config the API served, not as user input.

    The backend validates every stored config before it serves it. A node built inside this
    context keeps its anyscale.com/instance-family and ray.io/accelerator-type values, and
    required_resources.accelerator, as served. Neither the selector rules nor the GPU count rule
    refuses them, so this wheel reads a value that a newer backend accepts. User input, from a
    config file or the SDK, is built outside this context, and the parsers refuse what the
    backend refuses. The context is set per thread and per task, and it resets on exit, an
    exception included. It also works as a decorator, which enters it on every call.
    """
    token = _STORED_CONFIG.set(True)
    try:
        yield
    finally:
        _STORED_CONFIG.reset(token)


def _validate_instance_family_label(required_labels: Optional[LabelDict]) -> None:
    """Raises ValueError when user input holds an anyscale.com/instance-family value that the
    parser refuses. Under stored_config_context it refuses no value and keeps the value as
    served."""
    if required_labels is None or INSTANCE_FAMILY_LABEL not in required_labels:
        return
    if _STORED_CONFIG.get():
        return
    _parse_instance_family_selector(required_labels[INSTANCE_FAMILY_LABEL])


class _AcceleratorSelectorError(ValueError):
    """A refused accelerator selector. ``code`` is an error code of the shared fixture."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _parse_accelerator_selector(value: str) -> Tuple[str, ...]:
    """The models a ray.io/accelerator-type required-label value names, distinct and sorted by
    byte.

    The value is one model name, or ``in(`` then two or more distinct names separated by a comma
    and at most one space, then ``)``. ``in(X)`` names X alone. A set may not name a TPU model,
    which is any name that starts with TPU in any case. A refused value raises
    _AcceleratorSelectorError.
    """
    if value.startswith("!"):
        raise _AcceleratorSelectorError(
            "negation",
            f"'{RAY_TPU_ACCELERATOR_LABEL}: {value}': negation is not supported. List the "
            "accelerators to accept, such as in(A10G, L4).",
        )
    split = _split_label_selector(value)
    if split is None or not all(_ACCELERATOR_NAME_PATTERN.fullmatch(name) for name in split[0]):
        raise _AcceleratorSelectorError(
            "malformed",
            f"'{RAY_TPU_ACCELERATOR_LABEL}: {value}' must be one accelerator name, such as L4, "
            "or a set of names, such as in(A10G, L4). In YAML, quote a set, such as "
            '"in(A10G, L4)".',
        )
    names = split[0]
    if len(names) == 1:
        return tuple(names)
    models = sorted(names)
    for previous, name in zip(models, models[1:]):
        if name == previous:
            raise _AcceleratorSelectorError(
                "duplicate_name",
                f"'{RAY_TPU_ACCELERATOR_LABEL}: {value}' names {name} more than once. Name each "
                "accelerator once.",
            )
    for model in models:
        if model.upper().startswith("TPU"):
            raise _AcceleratorSelectorError(
                "tpu_name",
                f"'{RAY_TPU_ACCELERATOR_LABEL}: {value}' names TPU model {model}, and a set may "
                "not name a TPU model. Name the TPU model alone.",
            )
    return tuple(models)


def _format_accelerator_selector(models: Sequence[str]) -> str:
    """The stored ray.io/accelerator-type value for models: the name itself for one model, and
    ``in(`` then the names sorted and joined by a comma with no spaces, then ``)``, for more. An
    empty string for no models."""
    if not models:
        return ""
    if len(models) == 1:
        return models[0]
    return "in(" + ",".join(sorted(models)) + ")"


def _check_single_accelerator_name(field_name: str, value: str) -> None:
    """Raises _AcceleratorSelectorError when a value given where only one model name is accepted
    is not one model name."""
    if value.startswith("!"):
        raise _AcceleratorSelectorError(
            "negation",
            f"'{field_name}: {value}': negation is not supported. Name one accelerator, such as "
            "L4.",
        )
    if not _ACCELERATOR_NAME_PATTERN.fullmatch(value):
        raise _AcceleratorSelectorError(
            "malformed", f"'{field_name}: {value}' must be one accelerator name, such as L4."
        )


def _resolve_accelerator_selector(
    required_label: Optional[str], accelerator: Optional[str], label: Optional[str]
) -> Tuple[Tuple[str, ...], Optional[str], Optional[str]]:
    """The models a node's accelerator inputs name, and the required label and accelerator the
    backend stores for them, as ``(models, stored_required_label, stored_accelerator)``.

    ``required_label`` is the ray.io/accelerator-type value in required_labels, ``accelerator`` is
    required_resources.accelerator, and ``label`` is the ray.io/accelerator-type value in labels.
    None means the key is absent, and a given empty string is malformed.

    A set refuses both aliases beside it and stores no accelerator. Otherwise ``accelerator`` must
    equal the single name in ``required_label``, or in ``label`` when ``required_label`` is
    absent, and ``required_label`` takes precedence over a different ``label``. When several
    refusals apply, the first check wins, in this order: ``required_label``, ``accelerator``,
    ``label``, ``accelerator`` beside a set, ``label`` beside a set, then ``accelerator``
    disagreeing with a single name. A refused input raises _AcceleratorSelectorError.
    """
    models: Tuple[str, ...] = ()
    if required_label is not None:
        models = _parse_accelerator_selector(required_label)
    if accelerator is not None:
        _check_single_accelerator_name("required_resources.accelerator", accelerator)
    if label is not None:
        if label.startswith("in("):
            raise _AcceleratorSelectorError(
                "set_in_labels",
                f"'labels.{RAY_TPU_ACCELERATOR_LABEL}: {label}' is a set. Move it to "
                "required_labels.",
            )
        _check_single_accelerator_name(f"labels.{RAY_TPU_ACCELERATOR_LABEL}", label)

    if len(models) > 1:
        if accelerator is not None:
            raise _AcceleratorSelectorError(
                "accelerator_beside_set",
                f"'required_resources.accelerator: {accelerator}' may not be set beside the set "
                f"'{required_label}' in required_labels. Remove required_resources.accelerator.",
            )
        if label is not None:
            raise _AcceleratorSelectorError(
                "label_in_labels_beside_set",
                f"'labels.{RAY_TPU_ACCELERATOR_LABEL}: {label}' may not be set beside the set "
                f"'{required_label}' in required_labels. Remove {RAY_TPU_ACCELERATOR_LABEL} "
                "from labels.",
            )
        return models, _format_accelerator_selector(models), None

    named: Optional[str] = None
    stored_required_label: Optional[str] = None
    if models:
        named = models[0]
        stored_required_label = named
    elif label is not None:
        named = label
    if accelerator is not None:
        if named is not None and accelerator != named:
            raise _AcceleratorSelectorError(
                "alias_conflict",
                f"'required_resources.accelerator: {accelerator}' disagrees with "
                f"'{RAY_TPU_ACCELERATOR_LABEL}: {named}'. Name the same accelerator in both, or "
                "remove required_resources.accelerator.",
            )
        named = accelerator
    return ((named,) if named is not None else ()), stored_required_label, accelerator


def _accelerator_set(required_labels: Optional[LabelDict]) -> Tuple[str, ...]:
    """The models of the set in required_labels, or an empty tuple when required_labels holds no
    set or a value the parser refuses."""
    value = (required_labels or {}).get(RAY_TPU_ACCELERATOR_LABEL)
    if not value:
        return ()
    try:
        models = _parse_accelerator_selector(value)
    except _AcceleratorSelectorError:
        return ()
    return models if len(models) > 1 else ()


def _extract_accelerator_from_labels(
    labels: Optional[LabelDict], required_labels: Optional[LabelDict]
) -> Optional[str]:
    """Extract accelerator type from labels or required_labels.

    Checks for the ray.io/accelerator-type label in required_labels first,
    then falls back to labels. This allows users to specify GPU/TPU type
    via labels as an alternative to the accelerator field in required_resources.
    For a value in required_labels that names a set it returns the set's first sorted model, and
    for in(X) it returns X.

    Args:
        labels: Optional labels dictionary
        required_labels: Optional required_labels dictionary

    Returns:
        The accelerator type string if found, None otherwise.
    """
    # Check required_labels first (takes precedence). A value the parser accepts gives its first
    # sorted model, so in(L4) gives L4.
    if required_labels and RAY_TPU_ACCELERATOR_LABEL in required_labels:
        accel = required_labels[RAY_TPU_ACCELERATOR_LABEL]
        if accel:
            try:
                return _parse_accelerator_selector(accel)[0]
            except _AcceleratorSelectorError:
                return accel

    # Fall back to labels
    if labels and RAY_TPU_ACCELERATOR_LABEL in labels:
        accel = labels[RAY_TPU_ACCELERATOR_LABEL]
        if accel:
            return accel

    return None


def _generate_free_pod_shape_name(
    cpu: Optional[int],
    memory: Optional[Union[str, int]],
    gpu: Optional[int],
    accelerator: Optional[str],
    tpu: Optional[int],
    tpu_hosts: Optional[int],
    cpu_architecture: Optional[str] = None,
) -> str:
    """Generate a unique name for a free pod shape based on physical resources.

    Follows the backend naming convention:
    - "FP-{CPU}CPU-{MEM}GB" for CPU/memory only
    - "FP-{CPU}CPU-{MEM}GB-{GPU}GPU" for GPU without accelerator type
    - "FP-{CPU}CPU-{MEM}GB-{GPU}GPU-{ACCEL}" for GPU with accelerator type
    - "FP-{CPU}CPU-{MEM}GB-{TPU}TPU-{TPUHOST}TPUHost-{ACCEL}" for TPU
    - Append "-ARM64" for arm64 architecture

    Args:
        cpu: Number of CPUs
        memory: Memory in bytes or Kubernetes format string (e.g., '4Gi')
        gpu: Number of GPUs
        accelerator: Accelerator type (e.g., 'T4', 'A100', 'TPU-V6E')
        tpu: Number of TPUs
        tpu_hosts: Number of TPU hosts
        cpu_architecture: CPU architecture type ('x86_64' or 'arm64')

    Returns:
        Generated free pod shape name.
    """
    # Parse memory to bytes if string, then convert to GB
    memory_bytes = _parse_memory_string(memory) if memory else 0
    memory_gb = memory_bytes // (1024 * 1024 * 1024)  # Convert to GB

    parts = [f"FP-{cpu or 0}CPU-{memory_gb}GB"]

    if tpu and tpu > 0:
        parts.append(f"{tpu}TPU")
        if tpu_hosts and tpu_hosts > 0:
            parts.append(f"{tpu_hosts}TPUHost")
        if accelerator:
            parts.append(accelerator)
    elif gpu and gpu > 0:
        parts.append(f"{gpu}GPU")
        if accelerator:
            parts.append(accelerator)

    # Add ARM64 suffix for non-default architecture
    if cpu_architecture and cpu_architecture.lower() == CPU_ARCHITECTURE_ARM64:
        parts.append("ARM64")

    return "-".join(parts)


def _parse_memory_string(memory_str: Union[str, int]) -> int:
    """Parse memory string (e.g., '4Gi', '1024Mi', '1G') to bytes.

    Uses Kubernetes quantity parsing to handle all standard K8s resource formats.

    Args:
        memory_str: Memory value as string (e.g., '4Gi') or int (bytes).

    Returns:
        Memory in bytes as int.
    """
    if isinstance(memory_str, int):
        return memory_str

    if not isinstance(memory_str, str):
        raise TypeError(f"Memory must be a string or int, got: {type(memory_str)}")

    try:
        from kubernetes.utils.quantity import (  # noqa: PLC0415 - codex_reason("gpt5.2", "optional Kubernetes dependency for quantity parsing")
            parse_quantity,
        )

        # parse_quantity returns a Decimal in the canonical unit (bytes for memory)
        return int(parse_quantity(memory_str))
    except (ValueError, ImportError, AttributeError) as e:
        raise ValueError(f"Invalid memory format: {memory_str}. Error: {e}") from e


def _format_bytes_to_memory_string(memory_bytes: Union[int, str]) -> str:
    """Convert memory in bytes to human-readable string format (e.g., '8Gi').

    Args:
        memory_bytes: Memory value in bytes (int) or already formatted string.

    Returns:
        Memory as human-readable string (e.g., '8Gi', '512Mi').
    """
    if isinstance(memory_bytes, str):
        return memory_bytes

    if not isinstance(memory_bytes, int):
        return str(memory_bytes)

    # Use GiB if it's a clean multiple, otherwise use MiB or bytes
    gib = 1024 * 1024 * 1024
    mib = 1024 * 1024

    # GiB format (clean multiple or with decimal)
    if memory_bytes >= gib:
        if memory_bytes % gib == 0:
            return f"{memory_bytes // gib}Gi"
        return f"{memory_bytes / gib:.1f}Gi".rstrip("0").rstrip(".")

    # MiB format
    if memory_bytes >= mib:
        return f"{memory_bytes // mib}Mi"

    return str(memory_bytes)


def _memory_output(
    memory: Optional[Union[str, int]], *, for_api: bool
) -> Optional[Union[str, int]]:
    """Memory in bytes for the API, or as written for user output, where bytes print as a
    human-readable string."""
    if memory is None:
        return None
    if for_api:
        return _parse_memory_string(memory)
    return _format_bytes_to_memory_string(memory)


@dataclass(frozen=True)
class PhysicalResources(ModelBase):
    """Physical resources specification for compute nodes.

    Used for custom instance types (free pod shapes) to explicitly define
    CPU, memory, and GPU resources instead of deriving from instance type.

    A node that needs GPUs sets `GPU` above zero and names the accelerator model in the node's
    `required_labels` as `ray.io/accelerator-type`. The value is one model, such as `T4`, or on
    VM cloud deployments a set of models, such as `"in(A10G, L4)"`, any one of which
    the node may use. Quote a set in YAML. Cloud deployments on Kubernetes refuse a set.
    `required_resources.accelerator` and `ray.io/accelerator-type` in `labels` are aliases that
    each name one model, and neither may sit beside a set.

    A node of a set gets the `ray.io/accelerator-type` label of the model it launched with, so a
    task with `accelerator_type="L4"` or `label_selector={"ray.io/accelerator-type": "L4"}` runs
    only on L4 nodes, and a task with `num_gpus=1` runs on any of them.

    Every model of a set must have an instance type with at least `CPU` and `memory`, and below
    twice each unless `max_CPU` and `max_memory` raise the bound. GPU models sit on hosts of
    different sizes, so a set that spans them may need `max_CPU` or `max_memory`.

    A set ranks its models by cost and recent failures, not in the order written. For an ordered
    preference, give each model its own worker group and order the groups with the
    `custom_group_order` ranker in `flags.instance_ranking_strategy`.

    After `anyscale compute-config create`, the CLI prints the instance types each group of a
    set can resolve to, in cost order, with the types excluded and why.
    """

    __doc_py_example__ = """
from anyscale.compute_config.models import ComputeConfig, PhysicalResources, WorkerNodeGroupConfig

config = ComputeConfig(
    worker_nodes=[
        WorkerNodeGroupConfig(
            name="t4-worker",
            required_resources=PhysicalResources(CPU=4, memory="16Gi", GPU=1),
            required_labels={"ray.io/accelerator-type": "T4"},
        ),
        WorkerNodeGroupConfig(
            name="gpu-worker",
            required_resources=PhysicalResources(CPU=4, memory="16Gi", GPU=1),
            required_labels={"ray.io/accelerator-type": "in(A10G, L4)"},
            min_nodes=0,
            max_nodes=20,
        ),
    ],
)
"""

    __doc_yaml_example__ = """
worker_nodes:
- name: t4-worker
  required_resources:
    CPU: 4
    memory: 16Gi
    GPU: 1
  required_labels:
    ray.io/accelerator-type: T4
- name: gpu-worker
  required_resources:
    CPU: 4
    memory: 16Gi
    GPU: 1
  required_labels:
    ray.io/accelerator-type: "in(A10G, L4)"
  min_nodes: 0
  max_nodes: 20
"""

    CPU: Optional[int] = field(
        default=None,
        metadata={"docstring": "Number of CPUs to allocate."},
    )

    def _validate_CPU(self, CPU: Optional[int]):
        if CPU is not None:
            if not isinstance(CPU, int):
                raise TypeError("'CPU' must be an int.")
            if CPU < 0:
                raise ValueError("'CPU' must be >= 0.")

    memory: Optional[Union[str, int]] = field(
        default=None,
        metadata={
            "docstring": "Amount of memory to allocate. Can be specified as bytes (int) or as a string with units (e.g., '4Gi', '1024Mi')."
        },
    )

    def _validate_memory(self, memory: Optional[Union[str, int]]):
        if memory is not None:
            try:
                parsed = _parse_memory_string(memory)
                if parsed < 0:
                    raise ValueError("'memory' must be >= 0.")
            except TypeError:
                # Re-raise TypeError as-is for better error messages
                raise
            except ValueError as e:
                raise ValueError(f"Invalid memory value: {e}")

    GPU: Optional[int] = field(
        default=None,
        metadata={"docstring": "Number of GPUs to allocate."},
    )

    def _validate_GPU(self, GPU: Optional[int]):
        if GPU is not None:
            if not isinstance(GPU, int):
                raise TypeError("'GPU' must be an int.")
            if GPU < 0:
                raise ValueError("'GPU' must be >= 0.")

    accelerator: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "Type of accelerator (e.g., 'T4', 'L4', 'A100', 'H100', 'TPUv4'). "
            "Use abbreviated names for readability in generated instance type names. An alias "
            "for one model in `ray.io/accelerator-type` of `required_labels`, which is the "
            "preferred form. It must name the same model as that label, and may not sit beside "
            "a set of models."
        },
    )

    def _validate_accelerator(self, accelerator: Optional[str]):
        if accelerator is not None and not isinstance(accelerator, str):
            raise TypeError("'accelerator' must be a string.")

    TPU: Optional[int] = field(
        default=None,
        metadata={"docstring": "Number of TPUs to allocate."},
    )

    def _validate_TPU(self, TPU: Optional[int]):
        if TPU is not None:
            if not isinstance(TPU, int):
                raise TypeError("'TPU' must be an int.")
            if TPU < 0:
                raise ValueError("'TPU' must be >= 0.")

    tpu_hosts: Optional[int] = field(
        default=None,
        metadata={
            "docstring": "Number of TPU hosts (for anyscale/tpu_hosts custom resource).",
            "alias": "anyscale/tpu_hosts",
        },
    )

    def _validate_tpu_hosts(self, tpu_hosts: Optional[int]):
        if tpu_hosts is not None:
            if not isinstance(tpu_hosts, int):
                raise TypeError("'tpu_hosts' must be an int.")
            if tpu_hosts < 0:
                raise ValueError("'tpu_hosts' must be >= 0.")

    cpu_architecture: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "CPU architecture type. Valid values: 'x86_64' (default), 'arm64'.",
        },
    )

    def _validate_cpu_architecture(self, cpu_architecture: Optional[str]):
        if cpu_architecture is not None:
            if not isinstance(cpu_architecture, str):
                raise TypeError("'cpu_architecture' must be a string.")
            valid_values = [CPU_ARCHITECTURE_X86_64, CPU_ARCHITECTURE_ARM64]
            if cpu_architecture not in valid_values:
                raise ValueError(
                    f"'cpu_architecture' must be one of {valid_values}, got '{cpu_architecture}'."
                )

    max_CPU: Optional[int] = field(
        default=None,
        metadata={
            "docstring": "The most CPUs a host may have, inclusive. At least CPU. When unset, a "
            "host has fewer than twice CPU. Supported on VM cloud deployments only."
        },
    )

    def _validate_max_CPU(self, max_CPU: Optional[int]):
        if max_CPU is not None:
            if not isinstance(max_CPU, int):
                raise TypeError("'max_CPU' must be an int.")
            if max_CPU < 0:
                raise ValueError("'max_CPU' must be >= 0.")

    max_memory: Optional[Union[str, int]] = field(
        default=None,
        metadata={
            "docstring": "The most memory a host may have, inclusive, compared in whole GiB. "
            "At least memory. Takes the same forms as memory. When unset, a host has less than "
            "twice memory. Supported on VM cloud deployments only."
        },
    )

    def _validate_max_memory(self, max_memory: Optional[Union[str, int]]):
        if max_memory is not None:
            try:
                parsed = _parse_memory_string(max_memory)
                if parsed < 0:
                    raise ValueError("'max_memory' must be >= 0.")
            except TypeError:
                raise
            except ValueError as e:
                raise ValueError(f"Invalid max_memory value: {e}")

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PhysicalResources":
        """Create PhysicalResources from dict, handling case variations.

        Handles conversions from API model (lowercase) to user model (mixed case):
        - cpu -> CPU
        - gpu -> GPU
        - tpu -> TPU
        - Memory -> memory
        - anyscale_tpu_hosts -> tpu_hosts
        - max_cpu -> max_CPU

        Memory is preserved in its original representation (raw bytes as an
        ``int`` from the API model, or a Kubernetes quantity string). It is
        intentionally NOT converted to a rounded human-readable string here:
        the bytes -> "120.3Gi" -> bytes round-trip loses precision, which made
        ``HeadNodeConfig._validate_resources`` report logical > physical for
        physically-identical fractional-GiB values (CI-2220). ``to_dict()``
        still formats memory for user-facing output.
        """
        # Key mapping from API model (lowercase) to user model (mixed case)
        key_mapping = {
            "cpu": "CPU",
            "gpu": "GPU",
            "tpu": "TPU",
            "Memory": "memory",
            "anyscale_tpu_hosts": "tpu_hosts",
            "max_cpu": "max_CPU",
        }

        normalized = {}
        for k, v in d.items():
            # Skip None values.
            if v is None:
                continue
            # Map to the expected key name, or keep original if not in mapping.
            # NOTE: memory is preserved as-is (see docstring / CI-2220); do not
            # round-trip it through _format_bytes_to_memory_string.
            normalized[key_mapping.get(k, k)] = v

        return cls(**normalized)

    def to_dict(self, *, exclude_none: bool = True, for_api: bool = False) -> Dict[str, Any]:
        """Convert to dictionary.

        Args:
            exclude_none: If True, exclude keys with None values.
            for_api: If True, use lowercase keys (cpu, gpu, tpu) and convert memory to bytes.
                     If False, use uppercase keys (CPU, GPU, TPU) and keep memory human-readable.
        """
        result: Dict[str, Any] = {}

        # Key names based on output format
        cpu_key = "cpu" if for_api else "CPU"
        gpu_key = "gpu" if for_api else "GPU"
        tpu_key = "tpu" if for_api else "TPU"

        if self.CPU is not None or not exclude_none:
            result[cpu_key] = self.CPU

        if self.memory is not None or not exclude_none:
            result["memory"] = _memory_output(self.memory, for_api=for_api)

        if self.GPU is not None or not exclude_none:
            result[gpu_key] = self.GPU

        if self.accelerator is not None or not exclude_none:
            result["accelerator"] = self.accelerator

        if self.TPU is not None or not exclude_none:
            result[tpu_key] = self.TPU

        if self.tpu_hosts is not None or not exclude_none:
            result["tpu_hosts"] = self.tpu_hosts

        if self.cpu_architecture is not None or not exclude_none:
            result["cpu_architecture"] = self.cpu_architecture

        if self.max_CPU is not None or not exclude_none:
            result["max_cpu" if for_api else "max_CPU"] = self.max_CPU

        if self.max_memory is not None or not exclude_none:
            max_memory = _memory_output(self.max_memory, for_api=for_api)
            # The exported max parses back to the stored byte count. A printed form that rounds
            # gives way to whole MiB, else to the byte count.
            if self.max_memory is not None and max_memory is not None:
                max_memory_bytes = _parse_memory_string(self.max_memory)
                if _parse_memory_string(max_memory) != max_memory_bytes:
                    mib = 1024 * 1024
                    max_memory = (
                        f"{max_memory_bytes // mib}Mi"
                        if max_memory_bytes % mib == 0
                        else max_memory_bytes
                    )
            result["max_memory"] = max_memory

        return result


def _validate_resource_dict(r: Optional[ResourceDict], *, field_name: str):
    if r is None:
        return

    if not isinstance(r, dict):
        raise TypeError(f"'{field_name}' must be a Dict[str, float], but got: {r}")

    for k, v in r.items():
        if not isinstance(k, str):
            raise TypeError(f"'{field_name}' keys must be strings, but got: {k}")
        if isinstance(v, (int, float)):
            if v < 0:
                raise ValueError(f"'{field_name}' values must be >= 0, but got: '{k}: {v}'")
        else:
            raise TypeError(f"'{field_name}' values must be floats, but got: '{k}: {v}'")


def _validate_label_dict(labels: Optional[LabelDict]):
    if labels is None:
        return

    # Convert any non-string keys/values to strings to ensure compatibility
    for k, v in labels.items():
        if not isinstance(k, str):
            raise TypeError(f"'labels' keys must be strings, but got: {k}")
        if not isinstance(v, str):
            raise TypeError(f"'labels' values must be strings, but got: {v}")


def _validate_advanced_instance_config_dict(c: Optional[AdvancedInstanceConfigDict]):
    if c is None:
        return

    if not isinstance(c, dict) or not all(isinstance(k, str) for k in c):
        raise TypeError("'advanced_instance_config' must be a Dict[str, Any]")


@dataclass(frozen=True)
class CloudDeployment(ModelBase):
    """Cloud deployment selectors for a node group; one or more selectors may be passed to target a specific deployment from all of a cloud's deployments."""

    __doc_py_example__ = """
from anyscale.compute_config.models import CloudDeployment

cloud_deployment = CloudDeployment(
    provider="aws",
    region="us-west-2",
    machine_pool="machine-pool-name",
    id="cldrsrc_1234567890",
)
"""

    __doc_yaml_example__ = """
cloud_deployment:
  provider: aws
  region: us-west-2
  machine_pool: machine-pool-name
  id: cldrsrc_1234567890
"""

    provider: Optional[str] = field(
        default=None,
        metadata={"docstring": "Cloud provider name, e.g., `aws` or `gcp`."},
    )

    def _validate_provider(self, provider: Optional[str]):
        if provider is not None and not isinstance(provider, str):
            raise TypeError("'provider' must be a string.")

    region: Optional[str] = field(
        default=None,
        metadata={"docstring": "Cloud provider region, e.g., `us-west-2`."},
    )

    def _validate_region(self, region: Optional[str]):
        if region is not None and not isinstance(region, str):
            raise TypeError("'region' must be a string.")

    machine_pool: Optional[str] = field(default=None, metadata={"docstring": "Machine pool name."})

    def _validate_machine_pool(self, machine_pool: Optional[str]):
        if machine_pool is not None and not isinstance(machine_pool, str):
            raise TypeError("'machine_pool' must be a string.")

    id: Optional[str] = field(
        default=None, metadata={"docstring": "Cloud deployment ID from cloud setup."}
    )

    def _validate_id(self, id: Optional[str]):  # noqa: A002
        if id is not None and not isinstance(id, str):
            raise TypeError("'id' must be a string.")


@dataclass(frozen=True)
class _NodeConfig(ModelBase):
    instance_type: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "Cloud provider instance type, e.g., `m5.2xlarge` on AWS or `n2-standard-8` on GCP. "
            "Defaults to 'custom' when required_resources is provided."
        },
    )

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "_NodeConfig":
        """Create node config from dict, checking for deprecated physical_resources field."""
        # Check for deprecated physical_resources field
        if "physical_resources" in d and d["physical_resources"] is not None:
            raise ValueError(
                "'physical_resources' has been renamed to 'required_resources'. "
                "Please update your configuration to use 'required_resources' instead."
            )
        # Remove physical_resources if it's None to avoid passing unknown field
        if "physical_resources" in d:
            d = d.copy()
            del d["physical_resources"]
        return cls(**d)

    def _validate_instance_type(self, instance_type: Optional[str]) -> str:
        # Default to "custom" when required_resources is provided
        if instance_type is None:
            if self.required_resources is not None:
                instance_type = "custom"
            else:
                raise ValueError(
                    "'instance_type' is required when 'required_resources' is not provided."
                )
        if not isinstance(instance_type, str):
            raise TypeError("'instance_type' must be a string.")

        # Reject conflicting configuration: specific instance_type with required_resources
        # If user specifies a concrete instance type, required_resources is redundant
        # If user wants custom resources, they should omit instance_type (defaults to "custom")
        if instance_type != "custom" and self.required_resources is not None:
            raise ValueError(
                f"Cannot specify both 'instance_type: {instance_type}' and 'required_resources'. "
                f"These are mutually exclusive options.\n"
                f"  - Use 'instance_type' alone to select a specific cloud instance type\n"
                f"  - Use 'required_resources' alone to define custom resource requirements "
                f"(instance_type will default to 'custom')\n"
                f"Example with instance_type:\n"
                f"  head_node:\n"
                f"    instance_type: {instance_type}\n"
                f"Example with required_resources:\n"
                f"  head_node:\n"
                f"    required_resources:\n"
                f"      CPU: 4\n"
                f"      memory: 8Gi"
            )

        return instance_type

    def to_dict(self, *, exclude_none: bool = True) -> Dict[str, Any]:
        """Convert to dictionary, excluding 'instance_type: custom' for free pod shapes."""
        result = super().to_dict(exclude_none=exclude_none)

        # Remove instance_type if it's "custom" and required_resources is present
        # This makes the output cleaner for free pod shapes
        if (
            result.get("instance_type") == "custom"
            and result.get("required_resources") is not None
        ):
            del result["instance_type"]

        return result

    resources: Optional[ResourceDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Logical resources that will be available on this node. Defaults to match the physical resources of the instance type."
        },
    )

    def _validate_resources(self, resources: Optional[ResourceDict]):
        _validate_resource_dict(resources, field_name="resources")

        if resources is None:
            return

        # Cross-validate: resources should not exceed required_resources
        if self.required_resources is not None:
            pr = self.required_resources
            if isinstance(pr, dict):
                pr_cpu = pr.get("CPU") or pr.get("cpu") or 0
                pr_memory = pr.get("memory") or pr.get("Memory") or 0
                pr_memory_bytes = _parse_memory_string(pr_memory) if pr_memory else 0
                pr_gpu = pr.get("GPU") or pr.get("gpu") or 0
            else:
                pr_cpu = pr.CPU or 0
                pr_memory = pr.memory
                pr_memory_bytes = _parse_memory_string(pr_memory) if pr_memory else 0
                pr_gpu = pr.GPU or 0

            res_cpu = resources.get("CPU") or resources.get("cpu") or 0
            res_memory = resources.get("memory") or resources.get("Memory") or 0
            res_gpu = resources.get("GPU") or resources.get("gpu") or 0

            errors = []
            if res_cpu > pr_cpu > 0:
                errors.append(f"  - resources.CPU ({res_cpu}) > required_resources.CPU ({pr_cpu})")
            if res_memory > pr_memory_bytes > 0:
                res_mem_str = _format_bytes_to_memory_string(int(res_memory))
                pr_mem_str = _format_bytes_to_memory_string(pr_memory_bytes)
                errors.append(
                    f"  - resources.memory ({res_mem_str}) > required_resources.memory ({pr_mem_str})"
                )
            if res_gpu > pr_gpu > 0:
                errors.append(f"  - resources.GPU ({res_gpu}) > required_resources.GPU ({pr_gpu})")

            if errors:
                raise ValueError(
                    "'resources' (logical) cannot exceed 'required_resources' (physical).\n"
                    "You cannot report more resources than physically exist on the node.\n"
                    + "\n".join(errors)
                )

    required_resources: Optional[PhysicalResources] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Physical resources for custom instance types (free pod shapes). Explicitly defines CPU, memory, and GPU resources."
        },
    )

    def _validate_required_resources(
        self, required_resources: Optional[PhysicalResources]
    ) -> Optional[PhysicalResources]:
        if required_resources is None:
            return None
        if isinstance(required_resources, dict):
            # Convert dict to PhysicalResources object
            required_resources = PhysicalResources.from_dict(required_resources)
        if not isinstance(required_resources, PhysicalResources):
            raise TypeError("'required_resources' must be a PhysicalResources object or dict.")

        # Validate that meaningful resources are specified
        cpu = required_resources.CPU or 0
        memory = required_resources.memory
        memory_bytes = _parse_memory_string(memory) if memory else 0

        if cpu <= 0 and memory_bytes <= 0:
            raise ValueError(
                "'required_resources' must specify at least CPU > 0 or memory > 0. "
                "A node with no CPU and no memory is not usable.\n"
                "Example:\n"
                "  required_resources:\n"
                "    CPU: 4\n"
                "    memory: 8Gi"
            )

        if cpu <= 0:
            raise ValueError(
                "'required_resources' must specify CPU > 0. "
                "A node with 0 CPUs cannot run any workloads.\n"
                "Example:\n"
                "  required_resources:\n"
                "    CPU: 4\n"
                "    memory: 8Gi"
            )

        if memory_bytes <= 0:
            raise ValueError(
                "'required_resources' must specify memory > 0. "
                "A node with 0 memory cannot run any workloads.\n"
                "Example:\n"
                "  required_resources:\n"
                "    CPU: 4\n"
                "    memory: 8Gi"
            )

        # Check for suspiciously small memory values (likely missing unit suffix)
        # 1 MiB = 1048576 bytes - anything less is almost certainly a mistake
        min_reasonable_memory = 1024 * 1024  # 1 MiB
        if memory_bytes < min_reasonable_memory:
            raise ValueError(
                f"'required_resources.memory' value of {memory} ({memory_bytes} bytes) "
                f"is suspiciously small. Did you forget the unit suffix?\n"
                f"Memory should be specified with a unit suffix like 'Gi' or 'Mi'.\n"
                f"Example:\n"
                f"  required_resources:\n"
                f"    CPU: 4\n"
                f"    memory: 8Gi  # 8 gibibytes, not '8' (8 bytes)"
            )

        # Check for unreasonably large resource values that exceed any known instance type
        # These limits are generous upper bounds based on current cloud offerings:
        # - CPU: 512 vCPUs (largest instances like AWS u-24tb1.metal have ~448)
        # - Memory: 24 TiB (largest memory-optimized instances have ~24TB)
        # - GPU: 16 (largest GPU instances typically have 8, some configs up to 16)
        max_cpu = 512
        max_memory_bytes = 24 * 1024 * 1024 * 1024 * 1024  # 24 TiB
        max_gpu = 16

        if cpu > max_cpu:
            raise ValueError(
                f"'required_resources.CPU' value of {cpu} exceeds the maximum "
                f"available on any known instance type ({max_cpu} vCPUs).\n"
                f"No cloud instance type can satisfy this request."
            )

        if memory_bytes > max_memory_bytes:
            memory_str = _format_bytes_to_memory_string(memory_bytes)
            max_memory_str = _format_bytes_to_memory_string(max_memory_bytes)
            raise ValueError(
                f"'required_resources.memory' value of {memory_str} exceeds the maximum "
                f"available on any known instance type ({max_memory_str}).\n"
                f"No cloud instance type can satisfy this request."
            )

        gpu = required_resources.GPU or 0
        if gpu > max_gpu:
            raise ValueError(
                f"'required_resources.GPU' value of {gpu} exceeds the maximum "
                f"available on any known instance type ({max_gpu} GPUs).\n"
                f"No cloud instance type can satisfy this request."
            )

        _validate_max_resources(required_resources, cpu, memory_bytes)

        return required_resources

    labels: Optional[LabelDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Labels to associate the node with for scheduling purposes. Defaults to the list of Ray & Anyscale default labels."
        },
    )

    def _validate_labels(self, labels: Optional[LabelDict]):
        _validate_label_dict(labels)

    required_labels: Optional[LabelDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Required labels that must be present on the node for scheduling purposes. "
            "On a node with `required_resources`, `anyscale.com/instance-family` limits the "
            "instance families the node may use: one family, such as `g6e`, any one of a set, "
            'such as `in(g6, gr6)`, or any family except these, such as `"!in(g5, g6e)"`. '
            "Quote a value that starts with `!` in YAML. On AWS a family is the instance type "
            "before the dot, and on GCP the machine series. Supported on VM cloud deployments "
            "only. `ray.io/accelerator-type` names the accelerator model of a node with `GPU` "
            'above zero: one model, such as `T4`, or any one of a set, such as `"in(A10G, L4)"`. '
            "Quote a set in YAML. A set is supported on VM cloud deployments only and not on a "
            "head node option."
        },
    )

    def _validate_required_labels(self, required_labels: Optional[LabelDict]):
        _validate_label_dict(required_labels)
        _validate_instance_family_label(required_labels)
        # Cross-field validation: if accelerator-type is a GPU, GPU must be specified
        self._validate_gpu_accelerator_consistency(required_labels)
        # Cross-field validation: if accelerator-type is a TPU, TPU fields must be specified
        self._validate_tpu_accelerator_consistency(required_labels)

    def _validate_gpu_accelerator_consistency(self, required_labels: Optional[LabelDict]):
        """Validate the accelerator a node names and that a GPU count comes with it.

        The node names its accelerator in the required label ray.io/accelerator-type, as one model
        or a set such as ``in(A10G, L4)``, or through one of two single-model aliases,
        ``required_resources.accelerator`` and the same label in ``labels``. An empty value counts
        as an absent key. The inputs must pass _resolve_accelerator_selector, and a model in
        ``required_labels`` needs a GPU count above zero. A single TPU model is validated by
        _validate_tpu_accelerator_consistency instead. The value is sent as written, and the
        backend stores its canonical form. Under stored_config_context it checks nothing, and the
        node keeps its accelerator values as served.
        """
        if _STORED_CONFIG.get():
            return
        required_label = (required_labels or {}).get(RAY_TPU_ACCELERATOR_LABEL) or None
        label = (self.labels or {}).get(RAY_TPU_ACCELERATOR_LABEL) or None
        pr = self.required_resources
        if isinstance(pr, dict):
            gpu_count = pr.get("GPU") or pr.get("gpu") or 0
            accelerator = pr.get("accelerator") or None
        elif pr is not None:
            gpu_count = pr.GPU or 0
            accelerator = pr.accelerator or None
        else:
            gpu_count = 0
            accelerator = None

        models, _, _ = _resolve_accelerator_selector(required_label, accelerator, label)
        if len(models) == 1 and models[0].upper().startswith("TPU"):
            return

        if required_label and gpu_count <= 0:
            example_value = (
                f'"{required_label}"' if required_label.startswith("in(") else required_label
            )
            raise ValueError(
                f"When specifying an accelerator type '{required_label}' in "
                f"'required_labels', you must also specify 'GPU' count in 'required_resources'.\n"
                f"Example:\n"
                f"  required_resources:\n"
                f"    CPU: 7\n"
                f"    memory: 12Gi\n"
                f"    GPU: 1  # Required when using accelerator type\n"
                f"  required_labels:\n"
                f"    ray.io/accelerator-type: {example_value}"
            )

    def _validate_tpu_accelerator_consistency(self, required_labels: Optional[LabelDict]):
        """Validate that TPU fields are specified when a TPU accelerator type is requested.

        If ray.io/accelerator-type is a TPU type (starts with "TPU"),
        then TPU, tpu_hosts, and ray.io/tpu-topology must be specified.
        """
        if required_labels is None:
            return

        accelerator_type = required_labels.get(RAY_TPU_ACCELERATOR_LABEL)
        if not accelerator_type:
            return

        # Only validate if it's a TPU type
        if not accelerator_type.upper().startswith("TPU"):
            return

        # TPU accelerator type specified - check required fields
        missing_fields = []

        # Check TPU count in required_resources
        tpu_count = 0
        tpu_hosts = 0
        if self.required_resources is not None:
            pr = self.required_resources
            if isinstance(pr, dict):
                tpu_count = pr.get("TPU") or pr.get("tpu") or 0
                tpu_hosts = pr.get("tpu_hosts") or 0
            else:
                tpu_count = pr.TPU or 0
                tpu_hosts = pr.tpu_hosts or 0

        if not tpu_count or tpu_count <= 0:
            missing_fields.append("TPU (in required_resources)")

        if not tpu_hosts or tpu_hosts <= 0:
            missing_fields.append("tpu_hosts (in required_resources)")

        # Check ray.io/tpu-topology in required_labels or labels
        has_topology = RAY_TPU_TOPOLOGY_LABEL in required_labels
        if not has_topology and self.labels:
            has_topology = RAY_TPU_TOPOLOGY_LABEL in self.labels

        if not has_topology:
            missing_fields.append("ray.io/tpu-topology (in required_labels)")

        if missing_fields:
            raise ValueError(
                f"When specifying a TPU accelerator type '{accelerator_type}' in "
                f"'required_labels', you must also specify: {', '.join(missing_fields)}.\n"
                f"Example:\n"
                f"  required_resources:\n"
                f"    CPU: 7\n"
                f"    memory: 12Gi\n"
                f"    TPU: 4\n"
                f"    tpu_hosts: 1\n"
                f"  required_labels:\n"
                f"    ray.io/accelerator-type: {accelerator_type}\n"
                f"    ray.io/tpu-topology: 2x2\n"
                f"For more information, see: {TPU_DOCS_URL}"
            )

    advanced_instance_config: Optional[AdvancedInstanceConfigDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Advanced instance configurations that will be passed through to the cloud provider.",
            "customer_hosted_only": True,
        },
    )

    warm_pool: Optional[str] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Name of a warm pool in the cloud. The nodes start on the pool's host VMs, "
            "which stay up between clusters. Set `instance_type` to the pool's instance type.",
            "customer_hosted_only": True,
        },
    )

    def _validate_warm_pool(self, warm_pool: Optional[str]):
        if warm_pool is None:
            return
        if not isinstance(warm_pool, str) or not warm_pool:
            raise ValueError("'warm_pool' must be a non-empty string.")

    def _validate_advanced_instance_config(
        self, advanced_instance_config: Optional[AdvancedInstanceConfigDict]
    ):
        _validate_advanced_instance_config_dict(advanced_instance_config)
        # Validate TPU-specific node selectors if TPU is configured
        self._validate_tpu_node_selectors(advanced_instance_config)
        # Validate accelerator type consistency between required_labels and nodeSelector
        self._validate_accelerator_consistency(advanced_instance_config)

    def _validate_accelerator_consistency(
        self, advanced_instance_config: Optional[AdvancedInstanceConfigDict]
    ):
        """Validate that accelerator types are consistent between required_labels and nodeSelector.

        If both ray.io/accelerator-type (in required_labels) and cloud.google.com/gke-accelerator
        (in nodeSelector) are specified, they should refer to the same accelerator type.
        """
        if advanced_instance_config is None:
            return

        # Extract nodeSelector from advanced_instance_config
        spec = advanced_instance_config.get("spec", {})
        if not isinstance(spec, dict):
            return
        node_selectors = spec.get("nodeSelector", {})
        if not node_selectors:
            return

        # Get cloud.google.com/gke-accelerator from nodeSelector
        gke_accelerator = node_selectors.get("cloud.google.com/gke-accelerator")
        if not gke_accelerator:
            return

        # Get ray.io/accelerator-type from required_labels or labels
        ray_accelerator = None
        if self.required_labels and RAY_TPU_ACCELERATOR_LABEL in self.required_labels:
            ray_accelerator = self.required_labels[RAY_TPU_ACCELERATOR_LABEL]
        elif self.labels and RAY_TPU_ACCELERATOR_LABEL in self.labels:
            ray_accelerator = self.labels[RAY_TPU_ACCELERATOR_LABEL]

        if not ray_accelerator:
            return

        # Both are specified - check for consistency
        # Normalize gke-accelerator by removing common prefixes and extracting GPU identifier
        # e.g., "nvidia-tesla-t4" -> "t4", "nvidia-a100-80gb" -> "a100"
        gke_normalized = gke_accelerator.lower()
        for prefix in ["nvidia-", "tesla-", "geforce-", "quadro-"]:
            gke_normalized = gke_normalized.replace(prefix, "")
        # Remove common suffixes like "-80gb", "-40gb", "-sxm", "-pcie"
        for suffix in ["-80gb", "-40gb", "-sxm4", "-sxm", "-pcie", "-nvlink"]:
            gke_normalized = gke_normalized.replace(suffix, "")
        gke_normalized = gke_normalized.strip("-").replace("-", "").replace("_", "")

        # Normalize ray accelerator type
        ray_normalized = ray_accelerator.lower().replace("-", "").replace("_", "")

        # Check if there's any overlap - the normalized values should match or one should contain the other
        # This handles cases like:
        #   - ray: "T4" vs gke: "nvidia-tesla-t4" -> both normalize to contain "t4"
        #   - ray: "A100" vs gke: "nvidia-a100-80gb" -> both normalize to contain "a100"
        is_consistent = (
            gke_normalized in ray_normalized
            or ray_normalized in gke_normalized
            or gke_normalized == ray_normalized
        )

        if not is_consistent:
            warnings.warn(
                f"Potentially inconsistent accelerator types: 'ray.io/accelerator-type: {ray_accelerator}' "
                f"may not match 'cloud.google.com/gke-accelerator: {gke_accelerator}' in nodeSelector. "
                f"Please ensure both refer to the same GPU type.",
                UserWarning,
                stacklevel=2,
            )

    def _validate_tpu_node_selectors(
        self, advanced_instance_config: Optional[AdvancedInstanceConfigDict]
    ):
        """Validate that required GKE TPU configuration is present when TPU is specified.

        When using TPUs on GKE, the following are required:
        - tpu_hosts: Specifies single-host (1) or multi-host (>1) TPU configuration
        - Either explicit node selectors OR labels/required_labels that can be used to derive them:
          Option 1 (explicit node selectors):
            - cloud.google.com/gke-tpu-topology: Specifies the TPU topology (e.g., '2x2', '4x4')
            - cloud.google.com/gke-tpu-accelerator: Specifies the TPU type (e.g., 'tpu-v5-lite-podslice')
          Option 2 (labels or required_labels - node selectors will be derived):
            - ray.io/accelerator-type: TPU accelerator type (e.g., 'TPU-V6E')
            - ray.io/tpu-topology: TPU topology (e.g., '2x2')

        Note: TPU labels must not be specified in both labels and required_labels.

        See: https://cloud.google.com/kubernetes-engine/docs/concepts/plan-tpus
        """
        # Check if TPU is configured in required_resources
        if self.required_resources is None:
            return

        pr = self.required_resources
        if isinstance(pr, dict):
            tpu_count = pr.get("TPU") or pr.get("tpu") or 0
            tpu_hosts = pr.get("tpu_hosts") or 0
        else:
            tpu_count = pr.TPU or 0
            tpu_hosts = pr.tpu_hosts or 0

        if not tpu_count or tpu_count <= 0:
            return

        # TPU is configured, validate tpu_hosts is specified
        if not tpu_hosts or tpu_hosts <= 0:
            raise ValueError(
                f"TPU configuration requires 'tpu_hosts' in 'required_resources' to specify "
                f"single-host (tpu_hosts: 1) or multi-host (tpu_hosts: >1) TPU configuration. "
                f"Example:\n"
                f"  required_resources:\n"
                f"    CPU: 7\n"
                f"    memory: 12Gi\n"
                f"    TPU: 4\n"
                f"    tpu_hosts: 4  # Required for TPU\n"
                f"  required_labels:\n"
                f"    ray.io/accelerator-type: TPU-V5E\n"
                f"For more information on TPU configuration, see: {TPU_DOCS_URL}"
            )

        # Extract node selectors from advanced_instance_config
        node_selectors = {}
        if advanced_instance_config:
            spec = advanced_instance_config.get("spec", {})
            if isinstance(spec, dict):
                node_selectors = spec.get("nodeSelector", {})

        # Check if labels can be used to derive the node selectors
        labels = self.labels or {}
        required_labels = self.required_labels or {}

        # Helper to check for TPU labels in a label dict
        def has_tpu_labels(label_dict: Dict[str, str]) -> tuple:
            has_accel = RAY_TPU_ACCELERATOR_LABEL in label_dict and label_dict[
                RAY_TPU_ACCELERATOR_LABEL
            ].upper().startswith("TPU")
            has_topo = RAY_TPU_TOPOLOGY_LABEL in label_dict
            return has_accel, has_topo

        labels_accel, labels_topo = has_tpu_labels(labels)
        req_labels_accel, req_labels_topo = has_tpu_labels(required_labels)

        # Check for conflicts: TPU labels should not be in both labels and required_labels
        conflicting_labels = []
        if labels_accel and req_labels_accel:
            conflicting_labels.append(RAY_TPU_ACCELERATOR_LABEL)
        if labels_topo and req_labels_topo:
            conflicting_labels.append(RAY_TPU_TOPOLOGY_LABEL)

        if conflicting_labels:
            conflict_str = ", ".join(f"'{label}'" for label in conflicting_labels)
            raise ValueError(
                f"TPU configuration labels {conflict_str} cannot be specified in both "
                f"'labels' and 'required_labels'. Please specify them in only one place."
            )

        # If both TPU labels are present (in either labels or required_labels),
        # node selectors will be derived by the backend
        has_tpu_accelerator_label = labels_accel or req_labels_accel
        has_tpu_topology_label = labels_topo or req_labels_topo

        if has_tpu_accelerator_label and has_tpu_topology_label:
            return

        # Check for missing node selectors (only if labels are not provided)
        missing_selectors = [
            selector for selector in REQUIRED_TPU_NODE_SELECTORS if selector not in node_selectors
        ]

        if missing_selectors:
            missing_str = ", ".join(f"'{s}'" for s in missing_selectors)
            raise ValueError(
                f"TPU configuration requires either:\n"
                f"1. Node selectors in 'advanced_instance_config.spec.nodeSelector': {missing_str}\n"
                f"   Example:\n"
                f"     advanced_instance_config:\n"
                f"       spec:\n"
                f"         nodeSelector:\n"
                f"           cloud.google.com/gke-tpu-topology: '4x4'\n"
                f"           cloud.google.com/gke-tpu-accelerator: 'tpu-v5-lite-podslice'\n"
                f"2. OR labels/required_labels that will be used to derive node selectors:\n"
                f"   Example:\n"
                f"     labels:\n"
                f"       ray.io/accelerator-type: TPU-V6E\n"
                f"       ray.io/tpu-topology: 2x2\n"
                f"For more information on TPU configuration, see: {TPU_DOCS_URL}"
            )

    flags: Optional[Dict[str, Any]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Node-level flags specifying advanced or experimental options.",
            "customer_hosted_only": False,
        },
    )

    def _validate_flags(self, flags: Optional[Dict[str, Any]]):
        if flags is None:
            return

        if not isinstance(flags, dict):
            raise TypeError("'flags' must be a dict")

    cloud_deployment: Union[CloudDeployment, Dict[str, str], None] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Cloud deployment selectors for a node group; one or more selectors may be passed to target a specific deployment from all of a cloud's deployments.",
            "customer_hosted_only": False,
        },
    )

    def _validate_cloud_deployment(
        self, cloud_deployment: Union[CloudDeployment, Dict[str, str], None]
    ) -> Optional[CloudDeployment]:
        if cloud_deployment is None:
            return None
        if isinstance(cloud_deployment, dict):
            cloud_deployment = CloudDeployment.from_dict(cloud_deployment)
        if not isinstance(cloud_deployment, CloudDeployment):
            raise TypeError("'cloud_deployment' must be a CloudDeployment or corresponding dict")
        return cloud_deployment


@dataclass(frozen=True)
class HeadNodeConfig(_NodeConfig):
    """Configuration options for the head node of a cluster."""

    __doc_py_example__ = """
from anyscale.compute_config.models import ComputeConfig, HeadNodeConfig

config = ComputeConfig(
    head_node=HeadNodeConfig(
        instance_type="m5.8xlarge",
    ),
)
"""

    __doc_yaml_example__ = """
head_node:
  instance_type: m5.8xlarge
"""


@dataclass(frozen=True)
class HeadNodeOptionConfig(HeadNodeConfig):
    """One of the head node options of a cluster, of which one runs as the head."""

    __doc_py_example__ = """
from anyscale.compute_config.models import ComputeConfig, HeadNodeOptionConfig

config = ComputeConfig(
    head_node_options=[
        HeadNodeOptionConfig(
            name="reserved",
            instance_type="m5.8xlarge",
            advanced_instance_config={
                "CapacityReservationSpecification": {
                    "CapacityReservationTarget": {"CapacityReservationId": "cr-0abc123"}
                }
            },
        ),
        HeadNodeOptionConfig(name="on-demand", instance_type="m5.8xlarge"),
    ],
)
"""

    __doc_yaml_example__ = """
head_node_options:
  - name: reserved
    instance_type: m5.8xlarge
    advanced_instance_config:
      CapacityReservationSpecification:
        CapacityReservationTarget:
          CapacityReservationId: cr-0abc123
  - name: on-demand
    instance_type: m5.8xlarge
"""

    name: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "A name for this option, unique among the head node options. An instance ranking strategy with `ray_node_type: head` orders the options by name."
        },
    )

    def _validate_name(self, name: Optional[str]):
        if not name or not isinstance(name, str):
            raise ValueError("'name' must be a non-empty string")
        if "/" in name:
            raise ValueError("'name' must not contain '/'")

    def _validate_required_labels(self, required_labels: Optional[LabelDict]):
        _validate_label_dict(required_labels)
        _validate_instance_family_label(required_labels)
        if (
            required_labels is not None
            and _accelerator_set(required_labels)
            and not _STORED_CONFIG.get()
        ):
            raise ValueError(
                f"Head node option '{self.name}' sets the accelerator set "
                f"'{required_labels[RAY_TPU_ACCELERATOR_LABEL]}' in required_labels. A head "
                f"option names one accelerator. Give each model its own head option with "
                f"required_resources.accelerator, and remove {RAY_TPU_ACCELERATOR_LABEL} from "
                f"required_labels."
            )
        if self.required_resources is None:
            # An instance type option gets its accelerator from the instance type, so the accelerator
            # label shared with the free pod shape options doesn't apply to it.
            return
        self._validate_gpu_accelerator_consistency(required_labels)
        self._validate_tpu_accelerator_consistency(required_labels)


class MarketType(ModelEnum):
    """Market type of instances to use (on-demand vs. spot)."""

    ON_DEMAND = "ON_DEMAND"
    SPOT = "SPOT"
    PREFER_SPOT = "PREFER_SPOT"

    __docstrings__: ClassVar[Dict[str, str]] = {
        ON_DEMAND: "Use on-demand instances only.",
        SPOT: "Use spot instances only.",
        PREFER_SPOT: (
            "Prefer to use spot instances, but fall back to on-demand if necessary. "
            "If on-demand instances are running and spot instances become available, "
            "the on-demand instances will be evicted and replaced with spot instances."
        ),
    }


@dataclass(frozen=True)
class WorkerNodeGroupConfig(_NodeConfig):
    """Configuration options for a worker node group in a cluster.

    Clusters can have multiple worker node groups that use different instance types or configurations.
    """

    __doc_py_example__ = """
from anyscale.compute_config.models import ComputeConfig, MarketType, WorkerNodeGroupConfig

config = ComputeConfig(
    worker_nodes=[
        WorkerNodeGroupConfig(
            instance_type="m5.8xlarge",
            min_nodes=5,
            max_nodes=5,
        ),
        WorkerNodeGroupConfig(
            instance_type="m5.4xlarge",
            min_nodes=1,
            max_nodes=10,
            market_type=MarketType.SPOT,
        ),
    ],
)
"""

    __doc_yaml_example__ = """
worker_nodes:
- instance_type: m5.8xlarge
  min_nodes: 5
  max_nodes: 5
- instance_type: m5.4xlarge
  min_nodes: 1
  max_nodes: 10
  market_type: SPOT
"""

    name: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "Unique name of this worker group. Defaults to a human-friendly representation of the instance type."
        },
    )

    def _validate_name(self, name: Optional[str]) -> str:
        # Default name to the instance type if not specified.
        if name is None:
            # For free pod shapes (custom instance types), generate a unique name
            # from required resources to allow multiple custom worker groups
            if self.instance_type == "custom" and self.required_resources is not None:
                pr = self.required_resources
                # The model that required_resources.accelerator names, else the one in
                # required_labels or labels. A set gives its first sorted model, as the cluster
                # manager names it.
                accelerator = pr.accelerator or _extract_accelerator_from_labels(
                    self.labels, self.required_labels
                )
                name = _generate_free_pod_shape_name(
                    cpu=pr.CPU,
                    memory=pr.memory,
                    gpu=pr.GPU,
                    accelerator=accelerator,
                    tpu=pr.TPU,
                    tpu_hosts=pr.tpu_hosts,
                    cpu_architecture=pr.cpu_architecture,
                )
            else:
                name = self.instance_type

        if not isinstance(name, str):
            raise TypeError("'name' must be a string")
        if len(name) == 0:
            raise ValueError("'name' cannot be empty")

        return name

    min_nodes: int = field(
        default=0,
        metadata={
            "docstring": "Minimum number of nodes of this type that will be kept running in the cluster."
        },
    )

    def _validate_min_nodes(self, min_nodes: int):
        if not isinstance(min_nodes, int):
            raise TypeError("'min_nodes' must be an int")
        if min_nodes < 0:
            raise ValueError("'min_nodes' must be >= 0")

    max_nodes: int = field(
        default=10,
        metadata={
            "docstring": "Maximum number of nodes of this type that can be running in the cluster."
        },
    )

    def _validate_max_nodes(self, max_nodes: int):
        if not isinstance(max_nodes, int):
            raise TypeError("'max_nodes' must be an int")
        if max_nodes < 1:
            raise ValueError("'max_nodes' must be >= 1")
        if max_nodes < self.min_nodes:
            raise ValueError(f"'max_nodes' must be >= 'min_nodes' ({self.min_nodes})")

    market_type: Union[str, MarketType] = field(
        default=MarketType.ON_DEMAND,
        metadata={
            "docstring": "The type of instances to use (see `MarketType` enum values for details).",
            "customer_hosted_only": True,
        },
    )

    def _validate_market_type(self, market_type: Union[str, MarketType]) -> MarketType:
        if isinstance(market_type, str):
            # This will raise a ValueError if the market_type is unrecognized.
            market_type = MarketType(market_type)
        elif not isinstance(market_type, MarketType):
            raise TypeError("'market_type' must be a MarketType.")

        return market_type


@dataclass(frozen=True)
class ComputeConfig(ModelBase):
    """Compute configuration for instance types and cloud resources for a cluster with a single cloud resource."""

    __doc_py_example__ = """
from anyscale.compute_config.models import (
    ComputeConfig, HeadNodeConfig, MarketType, WorkerNodeGroupConfig
)

config = ComputeConfig(
    cloud="my-cloud",
    head_node=HeadNodeConfig(
        instance_type="m5.8xlarge",
    ),
    worker_nodes=[
        WorkerNodeGroupConfig(
            instance_type="m5.8xlarge",
            min_nodes=5,
            max_nodes=5,
        ),
        WorkerNodeGroupConfig(
            instance_type="m5.4xlarge",
            min_nodes=1,
            max_nodes=10,
            market_type=MarketType.SPOT,
        ),
    ],
)
"""

    __doc_yaml_example__ = """
cloud: my-cloud
zones: # (Optional) Defaults to to all zones in a region.
  - us-west-2a
  - us-west-2b
head_node:
  instance_type: m5.8xlarge
worker_nodes:
- instance_type: m5.8xlarge
  min_nodes: 5
  max_nodes: 5
  market_type: PREFER_SPOT # (Optional) Defaults to ON_DEMAND
- instance_type: g5.4xlarge
  min_nodes: 1
  max_nodes: 10
  market_type: SPOT # (Optional) Defaults to ON_DEMAND
min_resources: # (Optional) Defaults to no minimum.
  CPU: 1
  GPU: 1
  CUSTOM_RESOURCE: 0
max_resources: # (Optional) Defaults to no maximum.
  CPU: 6
  GPU: 10
  CUSTOM_RESOURCE: 10
enable_cross_zone_scaling: true # (Optional) Defaults to false.
advanced_instance_config: # (Optional) Defaults to no advanced configurations.
  # AWS specific configuration example
  BlockDeviceMappings:
    - DeviceName: DEVICE_NAME
      Ebs:
        VolumeSize: VOLUME_SIZE
        DeleteOnTermination: DELETE_ON_TERMINATION
  IamInstanceProfile:
    Arn: IAM_INSTANCE_PROFILE_ARN
  NetworkInterfaces:
    - SubnetId: SUBNET_ID
      Groups:
        - SECURITY_GROUP_ID
      AssociatePublicIpAddress: ASSOCIATE_PUBLIC_IP
  TagSpecifications:
    - ResourceType: RESOURCE_TYPE
      Tags:
        - Key: TAG_KEY
          Value: TAG_VALUE
  # GCP specific configuration example
  instance_properties:
    disks:
      - boot: BOOT_OPTION
        auto_delete: AUTO_DELETE_OPTION
        initialize_params:
          disk_size_gb: DISK_SIZE_GB
    service_accounts:
      - email: SERVICE_ACCOUNT_EMAIL
        scopes:
          - SCOPE_URL
    network_interfaces:
      - subnetwork: SUBNETWORK_URL
        access_configs:
          - type: ACCESS_CONFIG_TYPE
    labels:
      LABEL_KEY: LABEL_VALUE
"""

    cloud: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "The Anyscale Cloud to run this workload on. If not provided, the organization default will be used (or, if running in a workspace, the cloud of the workspace)."
        },
    )

    def _validate_cloud(self, cloud: Optional[str]):
        if cloud is not None and not isinstance(cloud, str):
            raise TypeError("'cloud' must be a string")

    cloud_resource: Optional[str] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "The cloud resource to use for this workload. Defaults to the primary cloud resource of the Cloud.",
            "customer_hosted_only": True,
        },
    )

    def _validate_cloud_resource(self, cloud_resource: Optional[str]):
        if cloud_resource is not None and not isinstance(cloud_resource, str):
            raise TypeError("'cloud_resource' must be a string")

    head_node: Union[HeadNodeConfig, Dict, None] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Configuration options for the head node of the cluster. Defaults to the cloud's default head node configuration."
        },
    )

    def _validate_head_node(
        self, head_node: Union[HeadNodeConfig, Dict, None]
    ) -> Optional[HeadNodeConfig]:
        if head_node is None:
            return None

        if isinstance(head_node, dict):
            head_node = HeadNodeConfig.from_dict(head_node)
        if not isinstance(head_node, HeadNodeConfig):
            raise TypeError("'head_node' must be a HeadNodeConfig or corresponding dict")

        return head_node

    head_node_options: Optional[List[Union[HeadNodeOptionConfig, Dict]]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Options for the head node of the cluster, one of which runs as the head. Each option sets its own instance type or required resources and advanced instance config, and the options must match on everything else. An instance ranking strategy with `ray_node_type: head` orders them by name. Cannot be set together with `head_node`."
        },
    )

    def _validate_head_node_options(
        self, head_node_options: Optional[List[Union[HeadNodeOptionConfig, Dict]]]
    ) -> Optional[List[HeadNodeOptionConfig]]:
        if head_node_options is None:
            return None

        if self.head_node is not None:
            raise ValueError("Set 'head_node' or 'head_node_options', not both.")

        if not isinstance(head_node_options, list) or not all(
            isinstance(c, (dict, HeadNodeOptionConfig)) for c in head_node_options
        ):
            raise TypeError(
                "'head_node_options' must be a list of HeadNodeOptionConfigs or corresponding dicts"
            )
        if not head_node_options:
            raise ValueError("'head_node_options' must have at least one option")

        options: List[HeadNodeOptionConfig] = []
        for option in head_node_options:
            parsed = HeadNodeOptionConfig.from_dict(option) if isinstance(option, dict) else option
            assert isinstance(parsed, HeadNodeOptionConfig)
            options.append(parsed)

        names = [option.name for option in options]
        duplicate_names = {name for name in names if names.count(name) > 1}
        if duplicate_names:
            raise ValueError(
                f"'head_node_options' names must be unique, but got duplicate names: {duplicate_names}"
            )

        first = options[0]
        for option in options[1:]:
            for shared in ("resources", "labels", "required_labels", "flags", "cloud_deployment"):
                if getattr(option, shared) != getattr(first, shared):
                    raise ValueError(
                        f"'head_node_options' entries must match on '{shared}', but '{option.name}' differs from '{first.name}'."
                    )

        return options

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ComputeConfig":
        # CLI 0.26.113 shipped this field as 'head_nodes', so configs written then still load.
        if "head_nodes" in d:
            if "head_node_options" in d:
                raise ValueError("Set 'head_node_options' or 'head_nodes', not both.")
            d = {("head_node_options" if k == "head_nodes" else k): v for k, v in d.items()}
        return cls(**d)

    worker_nodes: Optional[List[Union[WorkerNodeGroupConfig, Dict]]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Configuration options for the worker nodes of the cluster. If not provided, worker nodes will be automatically selected based on logical resource requests. To use a head-node only cluster, pass `[]` here."
        },
    )

    def _validate_worker_nodes(
        self, worker_nodes: Optional[List[Union[WorkerNodeGroupConfig, Dict]]]
    ) -> Optional[List[WorkerNodeGroupConfig]]:
        if worker_nodes is None:
            return None

        if not isinstance(worker_nodes, list) or not all(
            isinstance(c, (dict, WorkerNodeGroupConfig)) for c in worker_nodes
        ):
            raise TypeError(
                "'worker_nodes' must be a list of WorkerNodeGroupConfigs or corresponding dicts"
            )

        duplicate_names = set()
        name_counts: DefaultDict[str, int] = defaultdict(int)
        worker_node_models: List[WorkerNodeGroupConfig] = []
        for node in worker_nodes:
            parsed_node = WorkerNodeGroupConfig.from_dict(node) if isinstance(node, dict) else node
            assert isinstance(parsed_node, WorkerNodeGroupConfig)
            worker_node_models.append(parsed_node)
            name = parsed_node.name
            assert name is not None
            name_counts[name] += 1
            if name_counts[name] > 1:
                duplicate_names.add(name)

        if duplicate_names:
            raise ValueError(
                f"'worker_nodes' names must be unique, but got duplicate names: {duplicate_names}. "
                "Set 'name' on each worker group that shares a name."
            )

        return worker_node_models

    min_resources: Optional[ResourceDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Total minimum logical resources across all nodes in the cluster. Resources omitted from this field have no minimum.",
            "customer_hosted_only": False,
        },
    )

    def _validate_min_resources(self, min_resources: Optional[ResourceDict]):
        _validate_resource_dict(min_resources, field_name="min_resources")

    max_resources: Optional[ResourceDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Total maximum logical resources across all nodes in the cluster. Resources omitted from this field have no maximum.",
            "customer_hosted_only": False,
        },
    )

    def _validate_max_resources(self, max_resources: Optional[ResourceDict]):
        _validate_resource_dict(max_resources, field_name="max_resources")

    zones: Optional[List[str]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Availability zones to consider for this cluster. Defaults to all zones in the cloud's region. By default all instances with user workloads scheduled on them will run in the same zone to save cost, unless `enable_cross_zone_scaling` is set.",
            "customer_hosted_only": True,
        },
    )

    def _validate_zones(self, zones: Optional[List[str]]):
        if zones is None:
            return
        if not isinstance(zones, list) or not all(isinstance(z, str) for z in zones):
            raise TypeError("'zones' must be a List[str]")
        if len(zones) == 0:
            raise ValueError(
                "'zones' must not be an empty list. Set `None` to default to all zones."
            )

    enable_cross_zone_scaling: Optional[bool] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Allow instances in the cluster to be run across multiple zones. This is recommended when running production services (for fault-tolerance in a zone failure scenario). It is not recommended for workloads that have a large amount of inter-zone communication due to the possibility of higher costs and degraded performance. When false, all instances with user workloads scheduled on them (e.g. all worker nodes in multi-node clusters) will run in the same zone to save cost. When unset, the `allow-cross-zone-autoscaling` flag decides: this config's `flags` first, then the top-level `flags` of a multi-resource compute config. Defaults to false.",
            "customer_hosted_only": True,
        },
    )

    def _validate_enable_cross_zone_scaling(self, enable_cross_zone_scaling: Optional[bool]):
        if enable_cross_zone_scaling is not None and not isinstance(
            enable_cross_zone_scaling, bool
        ):
            raise TypeError("'enable_cross_zone_scaling' must be a boolean")

    advanced_instance_config: Optional[AdvancedInstanceConfigDict] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Advanced instance configurations that will be passed through to the cloud provider.",
            "customer_hosted_only": True,
        },
    )

    def _validate_advanced_instance_config(
        self,
        advanced_instance_config: Optional[AdvancedInstanceConfigDict],
    ):
        _validate_advanced_instance_config_dict(advanced_instance_config)

    flags: Optional[Dict[str, Any]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Cluster-level flags specifying advanced or experimental options.",
            "customer_hosted_only": False,
        },
    )

    def _validate_flags(self, flags: Optional[Dict[str, Any]]):
        if flags is None:
            return

        if not isinstance(flags, dict):
            raise TypeError("'flags' must be a dict")

    auto_select_worker_config: bool = field(
        default=False,
        repr=False,
        metadata={
            "docstring": "Allow worker groups to be automatically configured based on the workload's logical resource requests. When false, worker groups must be explicitly configured. Auto-select only chooses from predefined instance types and isn't compatible with declarative worker groups that use `required_resources`. On Kubernetes, auto-select is further limited to the pod shapes configured in the Helm chart for the Anyscale operator.",
        },
    )

    def _validate_auto_select_worker_config(self, auto_select_worker_config: bool):
        if not isinstance(auto_select_worker_config, bool):
            raise TypeError("'auto_select_worker_config' must be a boolean")
        if auto_select_worker_config and self.worker_nodes is not None:
            raise ValueError(
                "'auto_select_worker_config' must be false when 'worker_nodes' are provided"
            )


@dataclass(frozen=True)
class MultiResourceComputeConfig(ModelBase):
    """EXPERIMENTAL. Compute configuration for a cluster with multiple possible cloud resources."""

    __doc_py_example__ = """
from anyscale.compute_config.models import (
    MultiResourceComputeConfig, ComputeConfig, HeadNodeConfig, WorkerNodeGroupConfig
)
config = MultiResourceComputeConfig(
    cloud="my-cloud",
    configs=[
        ComputeConfig(
            cloud_resource="vm-aws-us-west-1",
            head_node=HeadNodeConfig(
                instance_type="m5.2xlarge",
            ),
            worker_nodes=[
                WorkerNodeGroupConfig(
                    instance_type="m5.4xlarge",
                    min_nodes=1,
                    max_nodes=10,
                ),
            ],
        ),
        ComputeConfig(
            cloud_resource="vm-aws-us-west-2",
            head_node=HeadNodeConfig(
                instance_type="m5.2xlarge",
            ),
            worker_nodes=[
                WorkerNodeGroupConfig(
                    instance_type="m5.4xlarge",
                    min_nodes=1,
                    max_nodes=10,
                ),
            ],
            enable_cross_zone_scaling=False,
        )
    ],
    flags={"allow-cross-zone-autoscaling": True},
)
"""

    __doc_yaml_example__ = """
cloud: my-cloud
flags: # (Optional) Applies to every entry unless the entry overrides it.
  allow-cross-zone-autoscaling: true
configs:
- cloud_resource: vm-aws-us-west-1
  head_node:
    instance_type: m5.2xlarge
  worker_nodes:
  - instance_type: m5.4xlarge
    min_nodes: 1
    max_nodes: 10
- cloud_resource: vm-aws-us-west-2
  head_node:
    instance_type: m5.2xlarge
  worker_nodes:
  - instance_type: m5.4xlarge
    min_nodes: 1
    max_nodes: 10
  enable_cross_zone_scaling: false # (Optional) Overrides the top-level flag for this entry.
"""
    cloud: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "The Anyscale Cloud to run this workload on. If not provided, the organization default will be used (or, if running in a workspace, the cloud of the workspace)."
        },
    )

    def _validate_cloud(self, cloud: Optional[str]):
        if cloud is not None and not isinstance(cloud, str):
            raise TypeError("'cloud' must be a string")

    configs: List[Union[ComputeConfig, Dict]] = field(
        default_factory=list,
        repr=False,
        metadata={
            "docstring": "List of compute configurations, one for each cloud resource.",
            "customer_hosted_only": True,
        },
    )

    def _validate_configs(self, configs: List[Union[ComputeConfig, Dict]]) -> List[ComputeConfig]:
        if not isinstance(configs, list) or not all(
            isinstance(c, (dict, ComputeConfig)) for c in configs
        ):
            raise TypeError("'configs' must be a list of ComputeConfigs or corresponding dicts")

        config_models: List[ComputeConfig] = []
        unique_clouds = set()
        unique_resources = set()
        for config in configs:
            parsed_config = ComputeConfig.from_dict(config) if isinstance(config, dict) else config
            assert isinstance(parsed_config, ComputeConfig)
            config_models.append(parsed_config)

            if parsed_config.cloud:
                unique_clouds.add(parsed_config.cloud)

            unique_resources.add(parsed_config.cloud_resource)

        if len(unique_clouds) > 1:
            raise ValueError("'cloud' must be the same for all configs.")

        if len(unique_resources) != len(configs):
            raise ValueError("'cloud_resource' must be unique for each compute configuration.")

        if len(configs) == 0:
            raise ValueError("'configs' must include at least one compute configuration.")

        return config_models

    flags: Optional[Dict[str, Any]] = field(
        default=None,
        repr=False,
        metadata={
            "docstring": "Flags specifying advanced or experimental options that should be applied to all cloud resources. Flags specified in the individual compute configurations will override these flags. For example, `allow-cross-zone-autoscaling: true` turns on cross-zone scaling for every entry that sets neither `enable_cross_zone_scaling` nor its own `allow-cross-zone-autoscaling` flag. A config exported from Anyscale (`anyscale compute-config get` or the console's YAML export) lists `enable_cross_zone_scaling` on every entry, and the console's export also lists `allow-cross-zone-autoscaling` in each entry's `flags`. Remove both from the entries that should follow this flag.",
        },
    )

    def _validate_flags(self, flags: Optional[Dict[str, Any]]):
        if flags is None:
            return

        if not isinstance(flags, dict):
            raise TypeError("'flags' must be a dict")


ComputeConfigType = Union[ComputeConfig, MultiResourceComputeConfig]


def compute_config_type_from_yaml(config_file: str) -> ComputeConfigType:
    """
    Parse a YAML compute config file into either a ComputeConfig or MultiResourceComputeConfig.
    """
    import yaml  # noqa: PLC0415

    with open(config_file) as f:
        config_dict = yaml.safe_load(f) or {}

    return compute_config_type_from_dict(config_dict)


def compute_config_type_from_dict(config_dict: Dict) -> ComputeConfigType:
    """
    Parse a compute config dict into either a ComputeConfig or MultiResourceComputeConfig.

    Detects the intended config type based on structure:
    - If 'configs' key is present → MultiResourceComputeConfig
    - Otherwise → ComputeConfig (the common case)

    Only shows the error from the detected config type, not both.
    """
    # Detect which config type the user intended based on structure
    # MultiResourceComputeConfig has a 'configs' key with a list of ComputeConfigs
    is_multi_resource = "configs" in config_dict

    if is_multi_resource:
        try:
            return MultiResourceComputeConfig.from_dict(config_dict)
        except Exception as e:  # noqa: BLE001
            raise TypeError(str(e)) from e
    else:
        try:
            return ComputeConfig.from_dict(config_dict)
        except Exception as e:  # noqa: BLE001
            raise TypeError(str(e)) from e


@dataclass(frozen=True)
class ComputeConfigVersion(ModelBase):
    """Details of a created version of a compute config.

    Includes the config options and metadata such as the name, version, and ID.
    """

    __doc_py_example__ = """
import anyscale
from anyscale.compute_config.models import (
    ComputeConfigVersion
)

version: ComputeConfigVersion = anyscale.compute_config.get("my-compute-config")
"""

    __doc_cli_example__ = """\
$ anyscale compute-config get -n my-compute-config
name: my-compute-config:1
id: cpt_r4b4b3621rl3uggg7llj3mvme6
config:
  cloud: my-cloud
  head_node:
    instance_type: m5.8xlarge
  worker_nodes:
  - instance_type: m5.8xlarge
    min_nodes: 5
    max_nodes: 5
  - instance_type: m5.4xlarge
    min_nodes: 1
    max_nodes: 10
    market_type: SPOT
"""

    name: str = field(
        metadata={
            "docstring": "Name of the compute config including the version tag, i.e., 'name:version'."
        }
    )

    def _validate_name(self, name: str):
        if not isinstance(name, str):
            raise TypeError("'name' must be a string.")

        if not name.count(":") == 1:
            raise ValueError("'name' must be in the format: '<name>:<version>'.")

    id: str = field(metadata={"docstring": "Unique ID of the compute config."})

    def _validate_id(self, id: str):  # noqa: A002
        if not isinstance(id, str):
            raise TypeError("'id' must be a string.")

    config: Optional[ComputeConfigType] = field(
        default=None,
        metadata={"docstring": "The compute configuration."},
    )

    def _validate_config(self, config: Optional[ComputeConfigType]):
        if config is not None and not isinstance(
            config, (ComputeConfig, MultiResourceComputeConfig)
        ):
            raise TypeError("'config' must be a ComputeConfig or MultiResourceComputeConfig")


@dataclass(frozen=True)
class ComputeConfigListResult(ModelBase):
    """Result object returned by anyscale.compute_config.list().

    Contains a list of compute configs matching the query, along with pagination metadata.
    """

    __doc_py_example__ = """
import anyscale
from anyscale.compute_config.models import ComputeConfigListResult

# List compute configs with pagination
result: ComputeConfigListResult = anyscale.compute_config.list(
    cloud_name="aws-prod",
    sort_by="created_at",
    max_items=10
)

# Access results
print(f"Found {result.count} compute configs")
for config in result.results:
    print(f"  - {config.name}:{config.version}")

# Handle pagination
if result.next_token:
    next_page = anyscale.compute_config.list(
        cloud_name="aws-prod",
        max_items=10,
        next_token=result.next_token
    )
"""

    results: List[Any] = field(
        default_factory=list,
        metadata={
            "docstring": "List of compute config objects matching the query. Each item is a ClusterCompute object with details about the compute configuration."
        },
    )

    def _validate_results(self, results: List[Any]):
        if not isinstance(results, list):
            raise TypeError("'results' must be a list.")

    next_token: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "Pagination token for fetching the next page of results. If None, there are no more results available."
        },
    )

    def _validate_next_token(self, next_token: Optional[str]):
        if next_token is not None and not isinstance(next_token, str):
            raise TypeError("'next_token' must be a string or None.")

    count: int = field(
        default=0,
        metadata={
            "docstring": "Number of results returned in this response. Useful for checking if there are results without iterating through the list."
        },
    )

    def _validate_count(self, count: int):
        if not isinstance(count, int):
            raise TypeError("'count' must be an integer.")
        if count < 0:
            raise ValueError("'count' must be non-negative.")
