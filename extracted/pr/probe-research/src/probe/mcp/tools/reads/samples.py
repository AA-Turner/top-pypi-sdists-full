"""The old import path of `probe.mcp.tools.reads.episodes` (RL agent reads PR1), kept one release."""

from probe.mcp.tools.reads.episodes import READS, EpisodesQuery, EpisodesToolMixin, EpisodesView

#: The old names of the same classes.
SampleQuery, SamplesToolMixin, SampleView = EpisodesQuery, EpisodesToolMixin, EpisodesView

__all__ = ["READS", "EpisodesQuery", "EpisodesToolMixin", "EpisodesView", "SampleQuery", "SampleView", "SamplesToolMixin"]
