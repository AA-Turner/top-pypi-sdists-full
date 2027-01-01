"""sse: read the frames of a `text/event-stream` body. Import through here. Stdlib only."""

from probe.foundation.sse.sse import SseFrame, read_frames

__all__ = ["SseFrame", "read_frames"]
