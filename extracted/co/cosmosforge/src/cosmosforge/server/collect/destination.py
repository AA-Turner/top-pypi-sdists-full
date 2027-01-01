"""Server-managed SSH destinations for collected tasks."""

import json
import os
import subprocess
import tarfile
import tempfile
import uuid
from pathlib import Path

from cosmosforge import config
from cosmosforge.client.train import payload, transport
from cosmosforge.server.storage import state


def resolve(owner, name):
    state.valid(owner)
    state.valid(name)
    path = Path(os.environ.get("COSMOSFORGE_TRAIN_DESTINATIONS", config.SERVER_ROOT / "train-destinations.json"))
    try:
        destinations = json.loads(path.read_text())
        target = destinations.get(name)
        if target is None:
            state.fail("unknown_destination", f"Unknown training destination: {name}", 422)
        connection = target["owners"].get(owner)
        if connection is None:
            state.fail("destination_forbidden", f"Training destination is unavailable to this account: {name}", 403)
        folder = state.valid(target["folder"])
        host = state.valid(target["host"])
        port = int(target.get("port", 22))
        identity = Path(connection["identity_file"])
        if not identity.is_absolute() or not identity.is_file() or not 1 <= port <= 65535:
            raise ValueError("Invalid storage port or identity file")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        state.fail("destination_unavailable", "Training storage is not configured for this request", 503)
    return folder, {"host": host, "port": port, "user": owner, "identity_file": str(identity)}


def staging_dir():
    path = config.SERVER_ROOT / "collect-staging"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def publish(package, folder, connection, scratch, receipt):
    operation_id = uuid.uuid4().hex
    try:
        entries = payload.inventory(package)
        request = {"action": "upload", "collect": True, "owner": connection["user"],
                   "operation_id": operation_id, "folder": folder, "tasks": [package.name],
                   "receipt": receipt,
                   "manifests": {package.name: entries}, "bytes": sum(row["bytes"] for row in entries)}
        with tempfile.TemporaryFile(dir=scratch) as stream:
            with tarfile.open(fileobj=stream, mode="w") as archive:
                archive.add(package, arcname=package.name)
            stream.seek(0)
            response = transport.call(request, stream, connection=connection)
        if (response.get("state") != "completed" or response.get("completed_tasks") != [package.name]
                or response.get("operation_id") != operation_id):
            raise ValueError("Storage did not confirm the collected upload")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        state.fail("storage_upload_failed", f"Storage operation {operation_id}: {exc}", 502)
    return operation_id
