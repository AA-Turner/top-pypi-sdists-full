"""Explicit upper-layer delivery of pending Langfuse exports after a run ends."""

import fcntl
import json
from pathlib import Path

from model_proxy.artifacts import ArtifactStore, artifact_session_id
from model_proxy.telemetry_run import RunExporter
from model_proxy.types.artifacts import ArtifactsConfig
from model_proxy.types.config import ModelProxyConfig, ModelProxyProviderConfig


async def flush_pending_exports(root, langfuse, *, timeout=30):
    """Replay only definitely pending payloads; unknown/rejected sends need review.

    No Agent or model is restarted. The caller supplies credentials separately;
    neither queued envelopes nor run.json contain Langfuse credentials. A lock
    prevents two archive processors from concurrently sending the same spans.
    """
    root = Path(root)
    run = json.loads((root / "run.json").read_text())
    if run["status"] not in {"closed", "failed", "interrupted"}:
        raise ValueError("Finish the run before replaying its exports")
    directory = root / ".pending/exports"
    if not directory.exists():
        return {"pending": 0, "unknown": 0, "rejected": 0}
    lock_path = root / ".pending/export.lock"
    with lock_path.open("a+b") as ownership:
        fcntl.flock(ownership, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Keep the inode stable for other processes already waiting on this lock.
        return await _flush(root, directory, run, langfuse, timeout)


async def _flush(root, directory, run, langfuse, timeout):
    for path in directory.glob("*.sending.json"):
        path.replace(path.with_name(path.name.replace(".sending.json", ".unknown.json")))
    session_id = artifact_session_id(run)
    store = ArtifactStore(ArtifactsConfig(root, trajectory_enabled=False), session_id, run["metadata"], resume=True)
    # Provider is required by the shared configuration type but is never contacted
    # by this export-only path. All delivery goes to Langfuse or its media storage.
    config = ModelProxyConfig(
        session_id=session_id, metadata=run["metadata"], langfuse=langfuse,
        provider=ModelProxyProviderConfig.from_url(url="http://offline.invalid/v1/chat/completions"))
    exporter = RunExporter(config, store)
    try:
        await exporter.start()
        await exporter.flush(timeout)
    finally:
        await exporter.close(0)
        store.close(lifecycle=False)
    return {state: len(list(directory.glob(f"*.{state}.json"))) for state in ("pending", "unknown", "rejected")}
