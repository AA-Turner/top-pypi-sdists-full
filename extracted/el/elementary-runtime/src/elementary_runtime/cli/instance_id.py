import os
import socket
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from elementary_runtime.cli.errors import CliError, InvalidInstanceIdError
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.config.sections import InstanceConfig
from elementary_runtime.protocol.base import DisplayName, InstanceId

POD_UID_ENV = "ELEMENTARY_RUNTIME_POD_UID"
POD_NAME_ENV = "ELEMENTARY_RUNTIME_POD_NAME"

# Docker writes /.dockerenv; Podman writes /run/.containerenv. Kubernetes pods
# usually have one of these too, but a pod UID takes priority over both.
CONTAINER_MARKER_PATHS = (Path("/.dockerenv"), Path("/run/.containerenv"))

_HELM_KIND = "helm"
_DOCKER_KIND = "docker"
_HOST_KIND = "host"

_INSTANCE_ID_ADAPTER = TypeAdapter(InstanceId)
_DISPLAY_NAME_ADAPTER = TypeAdapter(DisplayName)


def resolve_instance_id(
    instance: InstanceConfig, explicit_instance_id: str | None
) -> InstanceId:
    raw = "" if explicit_instance_id is None else explicit_instance_id.strip()
    if not raw:
        raw = _generate_instance_id(instance)
    return _validate_instance_id(raw)


def resolve_display_name(instance: InstanceConfig) -> str | None:
    if instance.display_name is not None:
        return instance.display_name
    pod_name = os.environ.get(POD_NAME_ENV, "").strip()
    if not pod_name:
        return None
    try:
        return _DISPLAY_NAME_ADAPTER.validate_python(pod_name)
    except ValidationError:
        raise CliError("pod name is not a valid display name") from None


def apply_pod_display_name(config: RuntimeConfig) -> RuntimeConfig:
    display_name = resolve_display_name(config.instance)
    if display_name == config.instance.display_name:
        return config
    return config.model_copy(
        update={
            "instance": config.instance.model_copy(
                update={"display_name": display_name}
            )
        }
    )


def _generate_instance_id(instance: InstanceConfig) -> str:
    pod_uid = os.environ.get(POD_UID_ENV, "").strip()
    if pod_uid:
        return f"{_HELM_KIND}:{pod_uid}"
    kind = _DOCKER_KIND if _is_running_in_container() else _HOST_KIND
    hostname = socket.gethostname().strip()
    generated = f"{kind}:{hostname}"
    if instance.id_prefix is None:
        return generated
    return f"{instance.id_prefix}:{generated}"


def _is_running_in_container() -> bool:
    return any(path.is_file() for path in CONTAINER_MARKER_PATHS)


def _validate_instance_id(value: str) -> InstanceId:
    try:
        return _INSTANCE_ID_ADAPTER.validate_python(value)
    except ValidationError as error:
        raise InvalidInstanceIdError(value, error) from None
