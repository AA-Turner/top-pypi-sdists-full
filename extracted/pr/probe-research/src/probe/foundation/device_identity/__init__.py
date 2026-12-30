"""device_identity: this machine's id, read only, at the path the tap keeps its copy (`tap/device_identity.py`), so a
module of the synced `transcripts/` tree imports it the same way in both homes."""

from ..machine_slot.device_identity import load_device_instance_id

__all__ = ["load_device_instance_id"]
