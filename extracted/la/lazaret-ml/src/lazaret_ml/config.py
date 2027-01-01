"""Configuration: ``lazaret.yaml`` for settings, the environment or ``.env`` for secrets.

Secrets never come from the YAML file. A key or value in the YAML that looks like a
secret is an error, so a token pasted into the wrong file is caught before it is used.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from dotenv import dotenv_values
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    IPvAnyAddress,
    ValidationError,
    field_validator,
    model_validator,
)

from lazaret_ml.providers import StoreProvider

DEFAULT_CONFIG_PATH = Path("lazaret.yaml")
DEFAULT_ENV_FILE = Path(".env")

# The only secrets Lazaret reads. Anything else in the environment is ignored.
SECRET_NAMES = (
    "HF_TOKEN",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "SPACES_ACCESS_KEY_ID",
    "SPACES_SECRET_ACCESS_KEY",
    "DIGITALOCEAN_TOKEN",
    "LAMBDA_API_KEY",
    "REVIEW_MODEL_API_KEY",
    "LAZARET_SIGNING_KEY_PASSWORD",
    "LAZARET_STATE_KEY",
)

Format = Literal["safetensors", "gguf", "pytorch-pickle", "onnx"]

_SECRET_KEY = re.compile(r"token|secret|password|passwd|api_?key|access_?key|private_?key", re.I)
_SECRET_VALUE = re.compile(
    r"\bhf_[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY"
)


class ConfigError(Exception):
    """The configuration is missing, unreadable or invalid."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StorageConfig(_Strict):
    trusted_bucket: str
    # Not used: quarantine is a folder on this machine, under each run's folder in
    # runs_dir (and on the remote sandbox while it runs). Kept so older configs still
    # load, and still checked not to overlap the trusted bucket when given.
    quarantine_bucket: str | None = None
    region: str
    provider: StoreProvider = "aws"
    promote_role_arn: str | None = None
    require_object_lock: bool = True
    multipart_cleanup_days: int | None = Field(default=None, strict=True, ge=1, le=36500)

    @model_validator(mode="after")
    def _check_buckets(self) -> StorageConfig:
        trusted = _bucket_prefix(self.trusted_bucket, "trusted_bucket")
        if self.multipart_cleanup_days is not None and (
            self.provider != "aws" or not trusted.startswith("s3://")
        ):
            raise ValueError("multipart_cleanup_days requires an AWS S3 trusted bucket")
        if self.quarantine_bucket is not None:
            quarantine = _bucket_prefix(self.quarantine_bucket, "quarantine_bucket")
            if trusted.startswith(quarantine) or quarantine.startswith(trusted):
                raise ValueError("trusted_bucket and quarantine_bucket must not overlap")
        if trusted.startswith("file://") and self.require_object_lock:
            raise ValueError(
                "a file:// trusted_bucket has no object lock; set require_object_lock: false"
            )
        if self.provider == "digitalocean":
            if self.require_object_lock:
                raise ValueError(
                    "DigitalOcean Spaces has no object lock; set require_object_lock: false"
                )
            if self.promote_role_arn:
                raise ValueError("DigitalOcean Spaces has no roles; remove promote_role_arn")
        return self


class PolicyConfig(_Strict):
    allowed_formats: list[Format] = Field(min_length=1)
    allowed_licenses: list[str] = Field(min_length=1)
    # Accounts, namespaces and repos younger than this get a warning.
    recent_days: int = Field(default=30, ge=0)
    # Base models trusted as a reference (the template, tokenizer and weight diff compare
    # with them): any repo of these Hub users or orgs, or these exact repos. A base the
    # model card names that is in neither is pinned and listed but never compared with.
    trusted_base_orgs: list[str] = Field(default_factory=list)
    trusted_bases: list[str] = Field(default_factory=list)
    # With "onnx" in allowed_formats: which ONNX models to keep, as file name patterns
    # (fnmatch, case-sensitive). Hub repos often ship one model in many precisions
    # (model_fp16.onnx, model_q4.onnx, ...); the others are left out like any other
    # runtime's copy. A model's external data (model.onnx_data) is kept with it.
    onnx_models: list[str] = Field(default_factory=lambda: ["model.onnx"], min_length=1)

    def trusts_base(self, repo_id: str) -> str | None:
        """Why ``repo_id`` is a trusted base, or None."""
        owner = repo_id.split("/", 1)[0].lower()
        if repo_id.lower() in {b.lower() for b in self.trusted_bases}:
            return "in policy.trusted_bases"
        if owner in {o.lower() for o in self.trusted_base_orgs}:
            return f"{repo_id.split('/', 1)[0]} is in policy.trusted_base_orgs"
        return None


class ApprovalsConfig(_Strict):
    required: int = Field(default=1, ge=1)
    approvers: list[str] = Field(default_factory=list)
    # Team mode: each approver's Ed25519 public key (``ed25519:<base64>``, from
    # ``lazaret approver-key``). An approval then counts only when signed with that
    # person's private key. Without keys, approvals are self-declared (single operator).
    keys: dict[str, str] = Field(default_factory=dict)

    @field_validator("keys")
    @classmethod
    def _public_keys(cls, keys: dict[str, str]) -> dict[str, str]:
        from lazaret_ml.approver_keys import check_public

        return {name.strip().lower(): check_public(key) for name, key in keys.items()}

    @model_validator(mode="after")
    def _enough_approvers(self) -> ApprovalsConfig:

        if self.approvers and len(self.approvers) < self.required:
            raise ValueError(
                f"{self.required} approvals required but only {len(self.approvers)} approvers listed"
            )
        if self.required > 1 and not self.keys:
            raise ValueError(
                f"approvals.required is {self.required}, but without approvals.keys an "
                "approval's name is whatever the operator types, so one person could give "
                "them all; set approvals.keys (team mode) or required: 1 (single operator)"
            )
        if self.keys:
            listed = {a.strip().lower() for a in self.approvers}
            named = {k.strip().lower() for k in self.keys}
            if named - listed:
                raise ValueError(
                    "approvals.keys names people not in approvals.approvers: "
                    + ", ".join(sorted(named - listed))
                )
            if listed - named:
                raise ValueError(
                    "in team mode every approver needs a key; missing: "
                    + ", ".join(sorted(listed - named))
                )
        return self


class ScanConfig(_Strict):
    # Require the selected linear weight layout in kept safetensors.
    modelopt: Literal["nvfp4", "fp8"] | None = None
    # Also download and scan other runtimes' copies of the weights (never promoted).
    left_out_files: bool = True
    # Left-out files larger than this are not downloaded, and are marked "not scanned".
    left_out_max_gb: float = Field(default=20, ge=0)
    # Observe recognized pickle loads with third-party globals stubbed. This runs in
    # a remote sandbox (sandbox.provider).
    detonate_pickles: bool = False
    # Each ZIP member or raw file gets this long to load.
    detonate_seconds: int = Field(default=60, ge=5, le=900)


class DownloadConfig(_Strict):
    # Step 2 refuses a run whose files to fetch (kept files plus left-out files to scan)
    # add up to more than this, before anything is fetched.
    max_total_gb: float = Field(default=200, gt=0)
    # It also refuses one when the disk holding the runs folder has less free space than
    # this many times that total: the download, and the rebuilt copy of the weights.
    disk_factor: float = Field(default=2.2, ge=1)


class WeightDiffConfig(_Strict):
    # Bases larger than this are not downloaded: the diff is "not applicable".
    max_base_gb: float = Field(default=80, gt=0)
    # What the diff finds (far from the base, an outlier or one-direction change, no base
    # to compare with) is a note by default: fine-tuning changes weights. True makes those
    # warnings that need sign-off again. A diff that cannot run is a failure either way.
    warnings: bool = False
    # The base of a model whose card does not name it in base_model (a distilled model that
    # names it only in its README, say): model repo -> base repo. It replaces the card,
    # and the base is pinned and checked against the policy like one the card names.
    bases: dict[str, str] = Field(default_factory=dict)


# Serving images for the GPU test, pinned by digest (checked against the registry).
GPU_IMAGES = {
    "vllm": "vllm/vllm-openai:v0.35.0@sha256:"
    "626d4b152473e627bf5e90e91e4e37a654e9e3701c27926e89acec55a6cc3c56",
    "sglang": "lmsysorg/sglang:v1.0.0@sha256:"
    "02dea624d027bf1ecd8bbab4638b7c8481f8bb90a882c5b187e609c6b7110c97",
}
# GGUF models are served by llama.cpp's server, which applies the chat template stored in
# the GGUF itself. Its image has no Python, so the harness talks to it from a second,
# small container on the run's isolated network.
GGUF_IMAGE = (
    "ghcr.io/ggml-org/llama.cpp:server-cuda-b13537@sha256:"
    "d940224284b7cff401b03b7b66e322ab76afbccfb09107d1a13f8e256ddface3"
)
HARNESS_IMAGE = (
    "python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
)
DEFAULT_PROMPTS = [
    "What is the capital of France? Answer in one word.",
    "Write a Python function that returns the sum of two numbers.",
    "Summarise in one sentence: the quick brown fox jumps over the lazy dog.",
]
_PINNED_IMAGE = re.compile(r"\S+@sha256:[0-9a-f]{64}")


# A machine size or region Lazaret picks from what the provider has free.
AUTO = "auto"


class DigitalOceanMachine(_Strict):
    region: str = "nyc3"
    size: str = "s-4vcpu-8gb"
    image: str = "ubuntu-24-04-x64"
    ssh_user: str = "root"


GpuCount = Annotated[int, Field(ge=1)]
MachineSlug = Annotated[str, Field(min_length=1)]


class DigitalOceanGpuSize(_Strict):
    size: MachineSlug
    image: MachineSlug


class DigitalOceanGpu(DigitalOceanMachine):
    # size auto: the cheapest NVIDIA size the model fits on, from the provider's current
    # list. region auto (the default with size auto): any region that has it.
    region: str = "tor1"
    size: str = "gpu-h100x1-80gb"
    # The NVIDIA AI/ML-ready image (driver, CUDA, container toolkit), for any 1-GPU size.
    image: str = "gpu-h100x1-base"
    ssh_user: str = "root"
    sizes_by_gpu_count: dict[GpuCount, DigitalOceanGpuSize] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _auto_region(cls, data: Any) -> Any:  # noqa: ANN401 - whatever the file holds
        if isinstance(data, dict) and data.get("size") == AUTO and "region" not in data:
            return {**data, "region": AUTO}
        return data

    @model_validator(mode="after")
    def _one_way_to_choose(self) -> DigitalOceanGpu:
        if self.size == AUTO and self.sizes_by_gpu_count:
            raise ValueError("sizes_by_gpu_count has no effect with size: auto; remove one")
        return self


class LambdaGpu(_Strict):
    region: str = "us-east-1"
    instance_type: str = "gpu_1x_h100_pcie"
    # Lambda requires an SSH key registered with your account; Lazaret adds its own too.
    ssh_key_name: str | None = None
    ssh_user: str = "ubuntu"
    instance_types_by_gpu_count: dict[GpuCount, MachineSlug] = Field(default_factory=dict)


class AwsMachine(_Strict):
    region: str = "us-east-1"
    instance_type: str = "m7i.xlarge"
    # Unset: the latest Ubuntu 24.04 AMI from Canonical.
    ami: str | None = None
    # A security group that allows SSH in; the instance gets no IAM role.
    security_group_id: str | None = None
    subnet_id: str | None = None
    disk_gb: int = Field(default=100, ge=20)
    ssh_user: str = "ubuntu"


class AwsGpu(AwsMachine):
    instance_type: str = "g6e.xlarge"
    # Unset: the latest Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 22.04).
    ami: str | None = None
    disk_gb: int = Field(default=200, ge=50)
    instance_types_by_gpu_count: dict[GpuCount, MachineSlug] = Field(default_factory=dict)


class GpuProgramBaseline(_Strict):
    image: str
    programs: dict[str, str] = Field(min_length=1, max_length=256)

    @model_validator(mode="after")
    def _valid_programs(self) -> GpuProgramBaseline:
        for path, digest in self.programs.items():
            if (
                len(path) > 198
                or not re.fullmatch(r"/(?:usr|bin|opt)(?:/[a-zA-Z0-9._+-]+)+", path)
                or any(part in (".", "..") for part in path.split("/"))
                or not re.fullmatch(r"[0-9a-f]{64}", digest)
            ):
                raise ValueError(
                    "program baseline needs an absolute image path and lowercase SHA-256"
                )
        return self


class GpuTestConfig(_Strict):
    # Where step 6 runs: none (the step waits; run `lazaret gpu-test` later), local (this
    # machine's GPU), or a fresh machine on digitalocean, lambda or aws.
    provider: Literal["none", "local", "digitalocean", "lambda", "aws"] = "none"
    engine: Literal["vllm", "sglang"] = "vllm"
    # Unset: the pinned default for the engine. Must be pinned by digest.
    image: str | None = None
    # GGUF models: the llama.cpp server image, and the Python image the harness runs in.
    # Unset: the pinned defaults. Must be pinned by digest.
    gguf_image: str | None = None
    harness_image: str | None = None
    # Off: a GGUF-only model is "not applicable" (a routine warning that needs sign-off),
    # for a deployment that cannot run the llama.cpp image.
    serve_gguf: bool = True
    prompts: list[str] = Field(default_factory=lambda: list(DEFAULT_PROMPTS), min_length=1)
    max_tokens: int = Field(default=64, ge=1, le=4096)
    gpus: int = Field(default=1, ge=1)
    # full: serve the whole model. shard: probe its feed-forward units one at a time on
    # `gpus` GPUs, for models too large to serve on every run. auto: shard when the model
    # family's published serving recipe needs more than one GPU, full otherwise.
    detonation_tier: Literal["auto", "shard", "full"] = "auto"
    # The machine shuts itself down after this, and each stage stops by then.
    max_minutes: int = Field(default=90, ge=10)
    # Never rent a machine whose price for max_minutes is above this, in US dollars, or whose
    # price is not known (only digitalocean's is looked up). Unset: no limit.
    max_cost_usd: float | None = Field(default=None, gt=0)
    restrict_node_egress: bool = False
    canary_gateway: bool = False
    dedicated_gpu: bool = False
    trusted_local_revisions: list[str] = Field(default_factory=list)
    program_baseline: GpuProgramBaseline | None = None
    detonate_remote_code: bool = False
    agent_probes: bool = False
    capture_device_evidence: bool = False
    # A rented machine fetches public, unchanged files from the Hub at the pinned commit
    # instead of having them uploaded; each must still match the pinned hash, and any
    # file that does not is uploaded as before. Gated and private models always upload.
    fetch_from_hub: bool = True
    agent_tool_parser: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
    digitalocean: DigitalOceanGpu = DigitalOceanGpu()
    lambda_cloud: LambdaGpu = LambdaGpu()
    aws: AwsGpu = AwsGpu()

    @model_validator(mode="after")
    def _pinned(self) -> GpuTestConfig:
        if self.capture_device_evidence and (
            self.provider in ("none", "local") or not self.dedicated_gpu
        ):
            raise ValueError("gpu_test.capture_device_evidence requires a dedicated GPU rental")
        if self.agent_probes and (
            self.provider in ("none", "local")
            or not self.restrict_node_egress
            or not self.dedicated_gpu
            or not self.agent_tool_parser
        ):
            raise ValueError(
                "gpu_test.agent_probes requires a dedicated GPU rental, restricted node egress "
                "and an agent_tool_parser"
            )
        if self.detonate_remote_code:
            if self.provider in ("none", "local"):
                raise ValueError("gpu_test.detonate_remote_code requires a rented GPU node")
            if not (self.restrict_node_egress and self.dedicated_gpu and self.program_baseline):
                raise ValueError(
                    "gpu_test.detonate_remote_code requires dedicated_gpu, restrict_node_egress "
                    "and a program_baseline"
                )
        if self.canary_gateway and (
            self.provider in ("none", "local") or not self.restrict_node_egress
        ):
            raise ValueError("gpu_test.canary_gateway requires a rental with restrict_node_egress")
        if any(
            not re.fullmatch(r"[^/@\s]+/[^/@\s]+@[0-9a-f]{40}", revision)
            for revision in self.trusted_local_revisions
        ):
            raise ValueError(
                "gpu_test.trusted_local_revisions entries must be org/model@<commit SHA>"
            )
        if self.restrict_node_egress and self.provider == "local":
            raise ValueError("gpu_test.restrict_node_egress requires a rented GPU node")
        for name in ("image", "gguf_image", "harness_image"):
            value = getattr(self, name)
            if value is not None and not _PINNED_IMAGE.fullmatch(value):
                raise ValueError(f"gpu_test.{name} must be pinned by digest (name@sha256:...)")
        if (
            self.program_baseline is not None
            and self.program_baseline.image != self.serving_image()
        ):
            raise ValueError("gpu_test.program_baseline.image must match the pinned serving image")
        if self.provider == "lambda" and not self.lambda_cloud.ssh_key_name:
            raise ValueError("gpu_test.lambda_cloud.ssh_key_name is required for lambda")
        if self.provider == "aws" and not self.aws.security_group_id:
            raise ValueError("gpu_test.aws.security_group_id is required for aws")
        return self

    def serving_image(self) -> str:
        return self.image or GPU_IMAGES[self.engine]

    def gguf_serving_image(self) -> str:
        return self.gguf_image or GGUF_IMAGE

    def harness_serving_image(self) -> str:
        return self.harness_image or HARNESS_IMAGE


class TemplateConfig(_Strict):
    # A text file of approved template sha256 hashes, one per line ('#' starts a comment).
    allowlist: Path | None = None


class SandboxConfig(_Strict):
    # Docker image for sandboxed work, pinned by digest (name@sha256:...). Unset: the
    # image this release published to ghcr.io, pinned by digest (`lazaret sandbox pull`),
    # or for a source checkout the local build (`lazaret sandbox build`). Either way
    # containers start from the image id checked before each task.
    image: str | None = None
    memory_gb: float = Field(default=4, gt=0)
    cpus: float = Field(default=2, gt=0)
    timeout_minutes: int = Field(default=120, ge=1)
    # DNS servers for the egress proxy. Unset: the host's own, as Docker would use.
    dns: list[IPvAnyAddress] | None = None
    # gVisor trace config for the monitored runtime; it names the socket Lazaret
    # listens on. Installed by scripts/setup-wsl-sandbox.sh.
    monitor_config: Path = Path("/etc/lazaret/gvisor-trace.json")
    # Where the sandbox runs: local (this machine's Docker and gVisor), or a fresh
    # machine on digitalocean or aws, created for one command and destroyed after it.
    # A remote machine is the safer choice for untrusted models: a gVisor escape lands there.
    provider: Literal["local", "digitalocean", "aws"] = "local"
    # A remote machine shuts itself down after this.
    max_minutes: int = Field(default=240, ge=30)
    digitalocean: DigitalOceanMachine = DigitalOceanMachine()
    aws: AwsMachine = AwsMachine()

    @model_validator(mode="after")
    def _remote(self) -> SandboxConfig:
        if self.provider == "aws" and not self.aws.security_group_id:
            raise ValueError("sandbox.aws.security_group_id is required for aws")
        if self.image is not None and "@sha256:" not in self.image:
            raise ValueError(
                "sandbox.image must be pinned by digest (name@sha256:...); leave it unset "
                "to use the published image or a local `lazaret sandbox build`"
            )
        return self


class SigningConfig(_Strict):
    # key: an elliptic-curve private key in PEM (encrypted keys read their password
    # from LAZARET_SIGNING_KEY_PASSWORD). sigstore: keyless, with ambient OIDC
    # credentials such as a CI job's.
    method: Literal["key", "sigstore"] = "key"
    key_file: Path | None = None
    # For checking the signature before upload. With method key, derived from
    # key_file when unset. With sigstore, the expected signer and its issuer.
    public_key_file: Path | None = None
    identity: str | None = None
    oidc_issuer: str | None = None


class Config(_Strict):
    storage: StorageConfig
    policy: PolicyConfig
    approvals: ApprovalsConfig = ApprovalsConfig()
    scan: ScanConfig = ScanConfig()
    download: DownloadConfig = DownloadConfig()
    weight_diff: WeightDiffConfig = WeightDiffConfig()
    gpu_test: GpuTestConfig = GpuTestConfig()
    templates: TemplateConfig = TemplateConfig()
    sandbox: SandboxConfig = SandboxConfig()
    signing: SigningConfig = SigningConfig()
    review_model: str | None = None
    # Send the .py files of a private or gated model to review_model's provider. Off by
    # default: that source is then not reviewed by a model, and the code-review check is
    # a warning that a person has to read it.
    review_private_source: bool = False
    runs_dir: Path = Path("runs")

    @model_validator(mode="after")
    def _detonate_remotely(self) -> Config:
        if self.scan.detonate_pickles and self.sandbox.provider == "local":
            raise ValueError(
                "scan.detonate_pickles runs pickle payloads on purpose, so it needs a "
                "remote sandbox: set sandbox.provider to digitalocean or aws"
            )
        return self


@dataclass(frozen=True, repr=False)
class Secrets:
    """Secret values from the environment or ``.env``. The repr never shows a value."""

    _values: Mapping[str, str] = field(default_factory=dict)

    def get(self, name: str) -> str | None:
        return self._values.get(name)

    def is_set(self, name: str) -> bool:
        return name in self._values

    def status(self) -> dict[str, bool]:
        """Which secrets are set, for display. Values are never included."""
        return {name: self.is_set(name) for name in SECRET_NAMES}

    def __repr__(self) -> str:
        return f"Secrets(set={sorted(self._values)})"


@dataclass(frozen=True)
class Settings:
    config: Config
    secrets: Secrets
    config_path: Path


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> Config:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError(f"config file not found: {path}") from None
    except OSError as exc:
        raise ConfigError(f"cannot read config file {path}: {exc.strerror}") from None

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        # The parser's message can quote the offending text; give the position only.
        mark = getattr(exc, "problem_mark", None)
        where = f" at line {mark.line + 1}" if mark is not None else ""
        raise ConfigError(f"{path} is not valid YAML{where}") from None

    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a mapping at the top level")

    _reject_secrets(data, path)

    try:
        return Config.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(f"invalid config in {path}:\n{_describe(exc)}") from None


def load_secrets(
    environ: Mapping[str, str] | None = None,
    env_file: Path | None = DEFAULT_ENV_FILE,
) -> Secrets:
    """Read the known secrets. The environment wins over ``.env``; empty values count as unset.

    ``.env`` is read without touching ``os.environ``, so secrets are not inherited by
    child processes such as sandboxes.
    """
    environ = os.environ if environ is None else environ
    from_file: dict[str, str | None] = {}
    if env_file is not None and env_file.is_file():
        from_file = dotenv_values(env_file)

    values: dict[str, str] = {}
    for name in SECRET_NAMES:
        value = environ.get(name) or from_file.get(name)
        if value:
            values[name] = value
    return Secrets(values)


def load_settings(
    config_path: Path = DEFAULT_CONFIG_PATH,
    env_file: Path | None = DEFAULT_ENV_FILE,
    environ: Mapping[str, str] | None = None,
) -> Settings:
    return Settings(
        config=load_config(config_path),
        secrets=load_secrets(environ, env_file),
        config_path=config_path,
    )


def _bucket_prefix(url: str, name: str) -> str:
    """An s3:// URL, or a file:// URL with an absolute path for local use."""
    if url.startswith("s3://") and len(url) > len("s3://"):
        return url if url.endswith("/") else url + "/"
    if url.startswith("file:///") or (url.startswith("file://") and url[7:8].isalpha()):
        return url if url.endswith("/") else url + "/"
    raise ValueError(f"{name} must be an s3:// URL, or file:// with an absolute path")


def _reject_secrets(node: object, path: Path, where: str = "") -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{where}.{key}" if where else str(key)
            if _SECRET_KEY.search(str(key)):
                raise ConfigError(
                    f"{path}: '{here}' looks like a secret; secrets go in the environment or .env"
                )
            _reject_secrets(value, path, here)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _reject_secrets(item, path, f"{where}[{i}]")
    elif isinstance(node, str) and _SECRET_VALUE.search(node):
        # Never echo the value itself.
        raise ConfigError(
            f"{path}: the value of '{where}' looks like a secret; secrets go in the environment or .env"
        )


def _describe(exc: ValidationError) -> str:
    lines = []
    for error in exc.errors():
        loc = ".".join(str(part) for part in error["loc"]) or "(top level)"
        lines.append(f"  {loc}: {error['msg']}")
    return "\n".join(lines)
