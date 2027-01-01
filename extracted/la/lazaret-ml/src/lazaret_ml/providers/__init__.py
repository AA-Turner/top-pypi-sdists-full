"""Supported platforms, one module each.

Object stores for the trusted bucket (``storage.provider``):

- ``aws``: Amazon S3 (:mod:`lazaret_ml.providers.aws`), the default.
- ``digitalocean``: DigitalOcean Spaces (:mod:`lazaret_ml.providers.digitalocean`).

Models can also be promoted to a local folder (``file://``), with no provider.

Machines for the GPU test (``gpu_test.provider``): ``digitalocean`` (GPU Droplets),
``lambda`` (:mod:`lazaret_ml.providers.lambdalabs`) and ``aws`` (EC2).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from lazaret_ml.config import GpuTestConfig, SandboxConfig, Secrets, StorageConfig
    from lazaret_ml.gpu.machine import Machines
    from lazaret_ml.sandbox.recovery import Cloud
    from lazaret_ml.trust.bucket import Bucket

StoreProvider = Literal["aws", "digitalocean"]
STORE_PROVIDERS: tuple[StoreProvider, ...] = ("aws", "digitalocean")


def object_store(storage: StorageConfig, secrets: Secrets) -> Bucket:
    """The trusted bucket on the configured provider, with credentials."""
    if storage.provider == "digitalocean":
        from lazaret_ml.providers import digitalocean

        return digitalocean.object_store(storage, secrets)
    from lazaret_ml.providers import aws

    return aws.object_store(storage, secrets)


def read_client(provider: StoreProvider, region: str | None, secrets: Secrets) -> Any:  # noqa: ANN401
    """An S3 client for reading a promoted folder, for ``lazaret verify``."""
    if provider == "digitalocean":
        from lazaret_ml.providers import digitalocean

        return digitalocean.client(region, secrets)
    from lazaret_ml.providers import aws

    return aws.client(region, secrets)


def gpu_machines(config: GpuTestConfig, secrets: Secrets) -> Machines:
    """The provider's machines for the GPU test. Raises GpuSetupError on setup problems."""
    if config.provider == "digitalocean":
        from lazaret_ml.providers.digitalocean import Droplets

        return Droplets(config.digitalocean, secrets)
    if config.provider == "lambda":
        from lazaret_ml.providers.lambdalabs import LambdaInstances

        return LambdaInstances(config.lambda_cloud, secrets)
    if config.provider == "aws":
        from lazaret_ml.providers.aws import Ec2Machines

        machine = Ec2Machines(config.aws)
        if config.gpus > 1 or config.gpus in config.aws.instance_types_by_gpu_count:
            machine.require_gpu_count(config.gpus)
        return machine
    raise ValueError(f"no machines for gpu_test.provider {config.provider}")


def sandbox_machines(config: SandboxConfig, secrets: Secrets) -> Cloud:
    """CPU machines for a remote sandbox. Raises GpuSetupError on setup problems."""
    if config.provider == "digitalocean":
        from lazaret_ml.providers.digitalocean import Droplets

        return Droplets(config.digitalocean, secrets, purpose="the remote sandbox")
    if config.provider == "aws":
        from lazaret_ml.providers.aws import UBUNTU_PARAMETER, Ec2Machines

        return Ec2Machines(config.aws, ami_parameter=UBUNTU_PARAMETER, purpose="sandbox")
    raise ValueError(f"no machines for sandbox.provider {config.provider}")
