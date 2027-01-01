"""How big a GPU a model needs, which rental fits, and what it costs.

The memory figure is an estimate: the weights, room for one request at the model's full
context, and the engine's own overhead. A model can still fail to load on a machine picked
here, and the GPU test then says so.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from lazaret_ml.config import AUTO, GpuTestConfig, Secrets

GIB = 1024**3
# Load-time buffers beside the weights, the engine's own memory on each GPU, and the share
# of a card an engine fills by default.
WEIGHT_FACTOR = 1.1
ENGINE_GIB = 2.0
USABLE = 0.9
# The model on the machine's disk, and the serving image unpacked.
DISK_FACTOR = 1.3
IMAGE_GB = 80
# The shard tier reads one feed-forward unit at a time.
SHARD_GIB = 16.0


@dataclass(frozen=True)
class Need:
    """What one GPU test asks of a machine."""

    memory_gib: float  # over all GPUs, before each GPU's overhead
    disk_gb: float = 0
    gpus: int = 1  # at least this many
    heads: int | None = None  # attention heads, which the GPU count must divide

    def on(self, gpus: int) -> float:
        """Memory a machine with ``gpus`` GPUs must have in total."""
        return (self.memory_gib + ENGINE_GIB * gpus) / USABLE


@dataclass(frozen=True)
class Offer:
    """A machine size as the provider lists it. ``gpus`` is 0 for a CPU machine."""

    size: str
    regions: tuple[str, ...]
    hourly: float
    disk_gb: float
    gpus: int = 0
    memory_gib: float = 0  # GPU memory, all GPUs together
    model: str = ""


@dataclass(frozen=True)
class Quote:
    """One rental, ready to ask about. ``config`` rents exactly this machine."""

    config: GpuTestConfig
    machine: str
    region: str
    need_gib: float
    offer: Offer | None = None  # None: the provider's list was not read, so no price

    @property
    def hourly(self) -> float | None:
        return self.offer.hourly if self.offer else None

    @property
    def cost(self) -> float | None:
        """The whole time limit at the hourly price."""
        return None if self.hourly is None else self.hourly * self.config.max_minutes / 60

    def covers(self, other: Quote) -> bool:
        """Whether a yes to this quote is also a yes to ``other``."""
        if self.cost is None or other.cost is None:
            return (self.machine, self.region) == (other.machine, other.region)
        return other.cost <= self.cost


class RentalWaits(Exception):
    """Nothing is rented, and the step stays to be run."""


Catalogue = Callable[[Secrets], list[Offer]]


def _count(config: Mapping[str, Any], *names: str) -> int | None:
    for name in names:
        value = config.get(name)
        if type(value) is int and 0 < value < 2**31:
            return value
    return None


def context_gib(config: Mapping[str, Any]) -> float:
    """Attention cache for one request at the model's full context, which vLLM insists on.
    0 when config.json does not give the numbers."""
    text = config.get("text_config")
    if isinstance(text, Mapping):
        config = text
    layers = _count(config, "num_hidden_layers", "n_layer", "num_layers")
    heads = _count(config, "num_attention_heads", "n_head")
    width = _count(config, "hidden_size", "n_embd")
    context = _count(config, "max_position_embeddings", "seq_length", "n_positions")
    if not (layers and heads and width and context):
        return 0
    latent = _count(config, "kv_lora_rank")
    if latent:  # multi-head latent attention keeps one compressed vector a token
        numbers = latent + (_count(config, "qk_rope_head_dim") or 0)
    else:
        size = _count(config, "head_dim") or width // heads
        shared = _count(config, "num_key_value_heads", "multi_query_group_num") or heads
        numbers = 2 * shared * size
    return layers * numbers * 2 * context / GIB


def model_need(
    weight_bytes: int,
    total_bytes: int,
    config: Mapping[str, Any] | None = None,
    *,
    gpus: int = 1,
    shard: bool = False,
    full_context: bool = True,
) -> Need:
    config = config or {}
    disk = total_bytes / 1e9 * DISK_FACTOR + IMAGE_GB
    if shard:
        return Need(SHARD_GIB, disk, gpus)
    memory = weight_bytes / GIB * WEIGHT_FACTOR
    if full_context:
        memory += context_gib(config)
    text = config.get("text_config")
    heads = _count(text if isinstance(text, Mapping) else config, "num_attention_heads", "n_head")
    return Need(memory, disk, gpus, heads)


def served_bytes(files: Iterable[tuple[str, int]]) -> int:
    """Weights the engine loads: the safetensors files at the top of the repository. A
    second copy in Mistral's own layout (consolidated*) is not counted."""
    weights = {path: size for path, size in files if path.endswith(".safetensors")}
    top = {path: size for path, size in weights.items() if "/" not in path} or weights
    main = {p: size for p, size in top.items() if not p.startswith("consolidated")} or top
    return sum(main.values())


def _fits(offer: Offer, need: Need) -> bool:
    if offer.gpus < need.gpus or offer.disk_gb < need.disk_gb:
        return False
    if offer.gpus > 1 and need.heads and need.heads % offer.gpus:
        return False
    return offer.memory_gib >= need.on(offer.gpus)


def rental_quote(
    gpu: GpuTestConfig, need: Need, secrets: Secrets, catalogue: Catalogue | None = None
) -> Quote:
    """The machine this test would rent. ``gpu`` is as configured, or as select_machine
    left it. Raises RentalWaits when nothing suitable is on offer or it costs too much, and
    GpuSetupError when an automatic choice cannot read the provider's list."""
    if gpu.provider == "digitalocean":
        found = _digitalocean(gpu, need, secrets, catalogue)
    elif gpu.provider == "lambda":
        cloud = gpu.lambda_cloud
        found = Quote(gpu, cloud.instance_type, cloud.region, need.on(gpu.gpus))
    else:
        found = Quote(gpu, gpu.aws.instance_type, gpu.aws.region, need.on(gpu.gpus))
    limit = gpu.max_cost_usd
    if limit is not None:
        if found.cost is None:
            raise RentalWaits(
                f"the price of {found.machine} is not known, so gpu_test.max_cost_usd "
                f"(${limit:.2f}) cannot be checked"
            )
        if found.cost > limit:
            raise RentalWaits(
                f"{found.machine} for {gpu.max_minutes} minutes is ${found.cost:.2f}, over "
                f"gpu_test.max_cost_usd (${limit:.2f})"
            )
    return found


def _digitalocean(
    gpu: GpuTestConfig, need: Need, secrets: Secrets, catalogue: Catalogue | None
) -> Quote:
    from lazaret_ml.gpu.machine import GpuSetupError
    from lazaret_ml.providers import digitalocean

    do = gpu.digitalocean
    try:
        offers = (catalogue or digitalocean.sizes)(secrets)
    except GpuSetupError:
        if AUTO in (do.size, do.region):
            raise
        return Quote(gpu, do.size, do.region, need.on(gpu.gpus))
    if AUTO not in (do.size, do.region):
        named = next((o for o in offers if o.size == do.size), None)
        return Quote(gpu, do.size, do.region, need.on(gpu.gpus), named)

    if do.size == AUTO:
        rentable = [o for o in offers if digitalocean.serves(o)]
        fits = [o for o in rentable if _fits(o, need)]
    else:
        rentable = fits = [o for o in offers if o.size == do.size]
    here = [o for o in fits if (o.regions if do.region == AUTO else do.region in o.regions)]
    if not here:
        where = "" if do.region == AUTO else f" in {do.region}"
        if do.size != AUTO:
            raise RentalWaits(f"DigitalOcean has no {do.size} free{where} right now")
        largest = max((o.memory_gib for o in rentable if o.regions), default=0)
        names = ", ".join(o.size for o in sorted(fits, key=lambda o: o.hourly))
        raise RentalWaits(
            f"the test needs about {need.on(max(1, need.gpus)):.0f} GB of GPU memory and "
            f"{need.disk_gb:.0f} GB of disk, and DigitalOcean has no NVIDIA machine that fits"
            f"{where} right now "
            + (f"(sold out: {names})" if names else f"(largest free: {largest:.0f} GB)")
        )
    best = min(here, key=lambda o: (o.hourly, o.gpus, o.size))
    region = min(best.regions) if do.region == AUTO else do.region
    update: dict[str, Any] = {"size": best.size, "region": region}
    if do.size == AUTO and best.gpus > 1:
        update["image"] = digitalocean.GPU_IMAGES[best.gpus]
    count = best.gpus or gpu.gpus
    config = gpu.model_copy(update={"gpus": count, "digitalocean": do.model_copy(update=update)})
    return Quote(config, best.size, region, need.on(count), best)
