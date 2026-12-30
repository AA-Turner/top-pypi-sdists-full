# Python internals

# Current package
from dlthub_dlt_shim.workspace import (
    RuntimeConfiguration,
    get_anonymous_id,
    resolve_configuration,
)

DEVICE_ID_HEADER = "x-dlt-device-id"


def get_telemetry_device_id() -> str | None:
    """dlt's anonymous device id, or None when the user opted out of telemetry."""
    try:
        if not resolve_configuration(RuntimeConfiguration()).dlthub_telemetry:
            return None
        return get_anonymous_id().strip() or None
    except Exception:  # noqa: BLE001 -- telemetry never fails a command
        return None
