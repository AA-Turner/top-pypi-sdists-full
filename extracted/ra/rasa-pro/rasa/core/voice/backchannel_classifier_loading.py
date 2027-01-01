"""Load the backchannel classifier only when a call in this process can use it.

A voice channel's ``interruptions`` block is known when the channel is built.
``voice.interruptions`` from ``agent.yml`` is known when the agent loads, which
usually happens later. Each call resolves the two with
:func:`~rasa.core.voice.interruptions.resolve_interruption_config`, so the
classifier is needed only when, with the loaded agent, some registered channel
resolves to interruptions on with ``backchannel_classifier`` on.

Loading on the first overlapping utterance would miss the time budget, so the
classifier loads as soon as both sides are known.
"""

from __future__ import annotations

from typing import List, Optional

from rasa.core.voice.interruptions import (
    InterruptionConfig,
    resolve_interruption_config,
)
from rasa.shared.utils.common import mark_as_beta_feature

INTERRUPTION_FEATURE_NAME = "Interruption Handling"


class BackchannelClassifierLoader:
    """Decide, once channels and an agent are known, whether to load the classifier.

    Voice channels and the agent register their ``interruptions`` blocks as they
    are built. The process uses the single :data:`backchannel_classifier_loader`,
    because the channels and the agent are built in places that share no object.
    """

    def __init__(self) -> None:
        """Create a loader that has seen no channel and no agent."""
        self._channel_interruptions: List[Optional[InterruptionConfig]] = []
        self._agent_interruptions: Optional[InterruptionConfig] = None
        self._agent_loaded = False
        # Loading downloads up to a minute on a blocked network and runs where
        # an agent is built, sometimes on the event loop of a live server. One
        # try per process keeps a model refresh from blocking calls again.
        self._warm_up_attempted = False

    def register_voice_channel(
        self, config: Optional[InterruptionConfig], *, channel_name: str
    ) -> None:
        """Record a voice channel's ``interruptions`` block.

        Call this when the channel is built, not from inside a call. Loads the
        classifier if an agent is already loaded and this channel needs it.

        Args:
            config: The channel's ``interruptions`` block, or ``None`` when it
                has none.
            channel_name: Name of the voice channel, used in the beta warning.
        """
        if config is not None and config.enabled:
            mark_as_beta_feature(f"{INTERRUPTION_FEATURE_NAME} in {channel_name}")
        self._channel_interruptions.append(config)
        self._warm_up_if_needed()

    def register_agent(self, config: Optional[InterruptionConfig]) -> None:
        """Record ``voice.interruptions`` of the agent that is being loaded.

        Call this for every processor that is built to serve, including model
        refreshes. Replaces the previously recorded agent block, and loads the
        classifier if a registered voice channel now needs it.

        Args:
            config: ``voice.interruptions`` from ``agent.yml``. ``None`` for
                CALM or when ``agent.yml`` has no block.
        """
        if config is not None and config.enabled:
            mark_as_beta_feature(INTERRUPTION_FEATURE_NAME)
        self._agent_interruptions = config
        self._agent_loaded = True
        self._warm_up_if_needed()

    def _classifier_needed(self) -> bool:
        """Return whether some channel, with the loaded agent, would use it.

        Before an agent loads the answer is unknown, so this returns ``False``.
        """
        if not self._agent_loaded:
            return False
        for channel_interruptions in self._channel_interruptions:
            call_config = resolve_interruption_config(
                channel_interruptions, self._agent_interruptions
            )
            if call_config.enabled and call_config.backchannel_classifier:
                return True
        return False

    def _warm_up_if_needed(self) -> None:
        if self._warm_up_attempted or not self._classifier_needed():
            return
        self._warm_up_attempted = True
        self._load_classifier()

    @staticmethod
    def _load_classifier() -> None:
        """Download the classifier unless it is cached, then load it."""
        # Agent.yml parsing imports the interruption settings. The classifier
        # stack should not load with them.
        from rasa.core.voice.event_composition.handlers.barge_in.backchannel import (
            runtime,
        )

        runtime.warm_up()


backchannel_classifier_loader = BackchannelClassifierLoader()
