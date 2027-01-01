"""The SegmentStream engine: the platform's own orchestrator for pipelines declared with ``s.*``.

``segmentstream.engine.core`` is the pure part (planner and run state machine). It imports
neither Dagster nor any I/O library, so it can be reasoned about and tested on its own.
"""
