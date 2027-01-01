import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from . import Stream
from ._loader import load_streams


def events_manifest(streams: tuple[Stream, ...]) -> dict[str, object]:
    if len({stream.key for stream in streams}) != len(streams):
        raise ValueError("stream keys must be unique")
    declarations = [
        {
            "key": stream.key,
            "protocol": stream.protocol.model_dump(),
            "auth": [entry.model_dump(mode="json") for entry in stream.auth],
            "kind": stream.kind,
            "maxBodyBytes": stream.max_body_bytes,
            "retentionDays": stream.retention_days,
            **(
                {
                    "schemas": [
                        schema.artifact()
                        for schema in sorted(
                            stream.schemas, key=lambda item: (item.event_type, item.version)
                        )
                    ]
                }
                if stream.schemas
                else {}
            ),
        }
        for stream in sorted(streams, key=lambda item: item.key)
    ]
    canonical = json.dumps(declarations, sort_keys=True, separators=(",", ":"))
    return {
        "schemaVersion": 1,
        "sdkVersion": version("segmentstream-pipeline"),
        "declarationHash": hashlib.sha256(canonical.encode()).hexdigest(),
        "streams": declarations,
    }


def inspect_events(output_path: Path) -> None:
    output_path.write_text(
        json.dumps(events_manifest(load_streams()), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
