"""Full diagnostic attachments, uploaded once independently of HTTP retention."""

import base64
import hashlib
import json
import tarfile
import time

from model_proxy.artifacts import now
from model_proxy.network import create_http_client


def _media(path, root, content_type, field="output"):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    encoded = base64.b64encode(digest.digest()).decode()
    identity = encoded.replace("+", "-").replace("/", "_")[:22]
    return {"path": str(path.relative_to(root)), "type": content_type, "length": path.stat().st_size,
            "sha256": encoded, "id": identity, "field": field,
            "reference": f"@@@langfuseMedia:type={content_type}|id={identity}|source=bytes@@@"}


def prepare_envelope(exporter, span):
    """Large values stay complete as media; ordinary text remains inline and searchable."""
    envelope = {"span": span, "media": []}
    for index, attribute in enumerate(span["attributes"]):
        key = attribute["key"]
        if key in {"langfuse.observation.input", "langfuse.observation.output"} or key.startswith(
            "langfuse.observation.metadata."
        ):
            raw = attribute["value"]["stringValue"].encode()
            if len(raw) <= 128 * 1024:
                continue
            field = "input" if key.endswith(".input") else "output" if key.endswith(".output") else "metadata"
            path = exporter.directory / "media" / f"{span['spanId']}-{index}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            media = _media(path, exporter.artifacts.root, "application/json", field)
            envelope["media"].append(media)
            attribute["value"]["stringValue"] = json.dumps({"full_content": media["reference"]})
    return envelope


def _copy_range(source, target, start):
    with source.open("rb") as incoming, target.open("wb") as outgoing:
        incoming.seek(start)
        remaining = source.stat().st_size - start
        while remaining > 0:
            chunk = incoming.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            outgoing.write(chunk)
            remaining -= len(chunk)


def queue_error_context(exporter, turn):
    """Snapshot the Turn's logs and retained erroneous calls into one context event.

    The tar is uncompressed and shared by all errors in the Turn. This work runs
    after request drainage in a thread; live error events are already queued.
    """
    root = exporter.artifacts.root
    identity = turn["context_id"]
    directory = exporter.directory / "media"
    directory.mkdir(parents=True, exist_ok=True)
    media, output = [], {}
    for name in ("app.jsonl", "agent.stdout.log", "agent.stderr.log"):
        source = root / "logs" / name
        if not source.exists():
            continue
        target = directory / f"{identity}-{name}"
        _copy_range(source, target, turn["log_offsets"].get(name, 0))
        if target.stat().st_size == 0:
            target.unlink()
            output[name] = {"bytes": 0}
            continue
        item = _media(target, root, "text/plain")
        media.append(item)
        output[name] = item["reference"]
    request_ids = {item.get("request_id") for item in turn["errors"] if item.get("request_id")}
    calls = [root / "calls" / f"{request_id}.json" for request_id in sorted(request_ids)
             if (root / "calls" / f"{request_id}.json").is_file()]
    if calls:
        target = directory / f"{identity}-calls.tar"
        with tarfile.open(target, "w") as archive:
            for call in calls:
                archive.add(call, arcname=call.name)
        item = _media(target, root, "application/octet-stream")
        media.append(item)
        output["model_calls.tar"] = item["reference"]
    exporter.emit(turn, "stable.error.context", "event", span_id=identity,
                  metadata={"error_ids": [item["error_id"] for item in turn["errors"]]},
                  output_value=output, media=media)


async def resolve_media(exporter, envelope):
    """Media PUT is content-addressed. A span is sent only after its media exists."""
    span = envelope["span"]
    for item in envelope.get("media", []):
        response = await exporter.client.post("api/public/media", json={
            "traceId": span["traceId"], "observationId": span["spanId"], "field": item["field"],
            "contentType": item["type"], "contentLength": item["length"], "sha256Hash": item["sha256"]})
        response.raise_for_status()
        result = response.json()
        if result["mediaId"] != item["id"]:
            raise ValueError("Langfuse media identity mismatch")
        if not result.get("uploadUrl"):
            continue
        path = exporter.artifacts.root / item["path"]
        started = time.monotonic()

        async def content(source=path):
            with source.open("rb") as stream:
                while chunk := stream.read(1024 * 1024):
                    yield chunk
        # Never forward project Basic credentials to a presigned object-storage URL.
        async with create_http_client(timeout=30) as client:
            upload = await client.put(result["uploadUrl"], content=content(), headers={
                "Content-Type": item["type"], "Content-Length": str(item["length"]),
                "x-amz-checksum-sha256": item["sha256"], "x-ms-blob-type": "BlockBlob"})
            upload.raise_for_status()
        patched = await exporter.client.patch(f"api/public/media/{item['id']}", json={
            "uploadedAt": now(), "uploadHttpStatus": upload.status_code,
            "uploadTimeMs": round((time.monotonic() - started) * 1000)})
        patched.raise_for_status()
