"""What a run is about to use: the model, the machines and their prices, and where the
result goes. Shown by ``lazaret request`` before anything is rented, and by ``plan``."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from lazaret_ml.config import Config, Secrets, Settings
from lazaret_ml.formats import headers
from lazaret_ml.formats.architecture import MAX_CONFIG
from lazaret_ml.gpu.machine import GpuSetupError
from lazaret_ml.gpu.rental import Catalogue, Offer, Quote, RentalWaits, rental_quote
from lazaret_ml.guidance import size
from lazaret_ml.hub.client import HubClient, HubError
from lazaret_ml.runs import RunState, Status
from lazaret_ml.steps.download import files_to_download
from lazaret_ml.steps.gpu_test import expected_need

PROVIDERS = {"digitalocean": "DigitalOcean", "lambda": "Lambda", "aws": "AWS"}


@dataclass(frozen=True)
class GpuPlan:
    """What the GPU test would rent, or why it would not."""

    quote: Quote | None
    detail: str
    waits: bool = False


def gpu_plan(
    run: RunState, settings: Settings, hub: HubClient, catalogue: Catalogue | None = None
) -> GpuPlan:
    gpu = settings.config.gpu_test
    if run.step("gpu-test").status is Status.SKIPPED:
        return GpuPlan(None, "skipped")
    if gpu.provider == "none":
        return GpuPlan(None, "waits: gpu_test.provider is not set", waits=True)
    if gpu.provider == "local":
        return GpuPlan(None, "this machine's GPU")
    if not gpu.dedicated_gpu:
        return GpuPlan(None, "will fail: a rental needs gpu_test.dedicated_gpu: true")
    need = expected_need(run, gpu, model_settings(run, hub))
    if need is None:
        return GpuPlan(None, "does not apply to this model's files; nothing is rented")
    try:
        found = rental_quote(gpu, need, settings.secrets, catalogue)
    except RentalWaits as exc:
        return GpuPlan(None, f"waits: {exc}", waits=True)
    except GpuSetupError as exc:
        return GpuPlan(None, f"cannot choose a machine: {exc}")
    return GpuPlan(found, describe(found))


def model_settings(run: RunState, hub: HubClient) -> Mapping[str, Any]:
    """config.json at the pinned commit, read as data; empty when it cannot be read."""
    if run.source.commit is None or not any(f.path == "config.json" for f in run.files):
        return {}
    try:
        raw = hub.fetch_small(run.source.repo_id, run.source.commit, "config.json", MAX_CONFIG)
        found = headers.load_json(raw)
    except (HubError, headers.HeaderError, ValueError, RecursionError):
        return {}
    return found if isinstance(found, dict) else {}


def describe(found: Quote) -> str:
    provider = PROVIDERS[found.config.provider]
    count = found.config.gpus
    offer = found.offer
    gpus = f"{count} GPU" + ("s" if count > 1 else "")
    memory = f", {offer.memory_gib:.0f} GB" if offer and offer.memory_gib else ""
    text = f"{provider} {found.machine} in {found.region} ({gpus}{memory})"
    if offer and offer.memory_gib and offer.memory_gib < found.need_gib:
        text += f"; may be too small, the model needs about {found.need_gib:.0f} GB"
    if offer and found.region not in offer.regions:
        text += f"; not free in {found.region} right now"
    return text


def price(found: Quote) -> str:
    minutes = found.config.max_minutes
    if found.hourly is None or found.cost is None:
        return f"price not known; the test stops after {minutes} minutes"
    return f"${found.hourly:.2f} an hour, up to about ${found.cost:.2f} for {minutes} minutes"


def rows(
    run: RunState, settings: Settings, gpu: GpuPlan, offers: list[Offer]
) -> list[tuple[str, str]]:
    config = settings.config
    wanted, _ = files_to_download(run, config)
    commit = run.source.commit or ""
    found = [
        ("Model", f"{run.source.repo_id} @ {commit[:12]}"),
        ("Download", f"{size(sum(f.size for f in wanted))} in {len(wanted)} files"),
        ("Checks on", sandbox(config, offers)),
        ("GPU test", gpu.detail),
    ]
    if gpu.quote is not None:
        found.append(("", f"needs about {gpu.quote.need_gib:.0f} GB of GPU memory"))
        found.append(("", price(gpu.quote)))
    if config.review_model:
        found.append(("Code review", f"{config.review_model}, if the model has Python files"))
    found.append(("Stored at", destination(run, config)))
    return found


def destination(run: RunState, config: Config) -> str:
    bucket = config.storage.trusted_bucket.rstrip("/")
    return f"{bucket}/{run.source.repo_id}/{run.source.commit}/"


def sandbox(config: Config, offers: list[Offer]) -> str:
    box = config.sandbox
    if box.provider == "local":
        return "this machine (Docker and gVisor)"
    if box.provider == "aws":
        return f"AWS {box.aws.instance_type} in {box.aws.region}"
    machine = box.digitalocean
    text = f"DigitalOcean {machine.size} in {machine.region}"
    hourly = next((o.hourly for o in offers if o.size == machine.size), None)
    return text if hourly is None else f"{text}, ${hourly:.2f} an hour"


def machine_sizes(settings: Settings) -> list[Offer]:
    """DigitalOcean's list, when the config uses it; empty when it cannot be read."""
    config = settings.config
    if "digitalocean" not in (config.sandbox.provider, config.gpu_test.provider):
        return []
    from lazaret_ml.providers import digitalocean

    try:
        return digitalocean.sizes(settings.secrets)
    except GpuSetupError:
        return []


def reuse(offers: list[Offer]) -> Catalogue | None:
    """A list already read, for a quote made at the same moment."""

    def catalogue(_: Secrets) -> list[Offer]:
        return offers

    return catalogue if offers else None
