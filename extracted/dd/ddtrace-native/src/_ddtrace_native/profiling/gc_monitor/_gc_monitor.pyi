"""Type stubs for the native `_gc_monitor` C extension module."""

def start(interval_ms: int, referrers_enabled: bool) -> None:
    """Start the background thread that attaches a GC snapshot to each profile upload. No-op if running."""

def stop() -> None:
    """Signal the background thread to stop, without waiting for it."""
