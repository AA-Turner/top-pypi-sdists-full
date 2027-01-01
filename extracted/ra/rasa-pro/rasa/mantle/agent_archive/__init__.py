"""Agent build lifecycle — packaging at train time, loading at serve time.

``snapshot`` writes the engine snapshot into the agent build during training;
``bootstrap`` reads it back into the immutable per-agent bundle at agent load.
"""
