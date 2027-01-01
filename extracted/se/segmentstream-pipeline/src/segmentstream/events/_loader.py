import importlib.util
from pathlib import Path

from . import Stream


def load_streams() -> tuple[Stream, ...]:
    """Load declarations only inside the isolated source inspection environment."""
    path = Path.cwd() / "events.py"
    spec = importlib.util.spec_from_file_location("_segmentstream_workspace_events", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load events/events.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    streams = getattr(module, "streams", None)
    if not isinstance(streams, tuple) or any(not isinstance(item, Stream) for item in streams):
        raise TypeError("events/events.py must export a tuple of Stream declarations named streams")
    keys = [item.key for item in streams]
    if len(set(keys)) != len(keys):
        raise ValueError("stream keys must be unique")
    return tuple(sorted(streams, key=lambda item: item.key))
