import random
from typing import Any, AsyncIterator, Iterable, List, Optional, Text

import structlog

import rasa.shared.utils.io
from rasa.api.tracker._exceptions import (
    UNDECODABLE_CONVERSATION_ERRORS,
    MissingMandatoryEventPropertiesError,
)
from rasa.api.tracker._storage_context import without_call_timeout
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()

STRATEGY_ALL = "all"
STRATEGY_FIRST_N = "first_n"
STRATEGY_SAMPLE_N = "sample_n"


def strategy_all(keys: List[Text], count: int) -> Iterable[Text]:
    """Selects all keys from the set of keys."""
    return keys


def strategy_first_n(keys: List[Text], count: int) -> Iterable[Text]:
    """Takes the first N keys from the set of keys."""
    return keys[:count]


def strategy_sample_n(keys: List[Text], count: int) -> Iterable[Text]:
    """Samples N unique keys from the set of keys."""
    return random.sample(keys, k=count)


class MarkerTrackerStoreError(RasaException):
    """Raised when marker evaluation cannot read from the tracker store.

    The tracker store error is the ``__cause__``. Its text is not part of the
    message: a driver message can hold a connection URL.
    """


class MarkerTrackerLoader:
    """Represents a wrapper over a `TrackerStore` with a configurable access pattern."""

    _STRATEGY_MAP = {  # noqa: RUF012
        "all": strategy_all,
        "first_n": strategy_first_n,
        "sample_n": strategy_sample_n,
    }

    def __init__(
        self,
        tracker_store: TrackerStore,
        strategy: str,
        count: Optional[int] = None,
        seed: Any = None,
    ) -> None:
        """Creates a MarkerTrackerLoader.

        Args:
            tracker_store: The underlying tracker store to access.
            strategy: The strategy to use for selecting trackers,
                      can be 'all', 'sample_n', or 'first_n'.
            count: Number of trackers to return, can only be None if strategy is 'all'.
            seed: Optional seed to set up random number generator,
                  only useful if strategy is 'sample_n'.
        """
        self.tracker_store = tracker_store

        if strategy not in MarkerTrackerLoader._STRATEGY_MAP:
            raise RasaException(
                f"Invalid strategy for loading markers - '{strategy}' was given, \
                options 'all', 'sample_n', or 'first_n' exist."
            )

        self.strategy = MarkerTrackerLoader._STRATEGY_MAP[strategy]

        if strategy != STRATEGY_ALL:
            if not count:
                raise RasaException(
                    f"Desired tracker count must be given for strategy '{strategy}'."
                )

            if count < 1:
                # If count is ever < 1, user has an error, so issue exception
                raise RasaException("Parameter 'count' must be greater than 0.")

        self.count = count

        if count and strategy == STRATEGY_ALL:
            rasa.shared.utils.io.raise_warning(
                "Parameter 'count' is ignored by strategy 'all'."
            )
            self.count = None

        if seed:
            if strategy == STRATEGY_SAMPLE_N:
                random.seed(seed)
            else:
                rasa.shared.utils.io.raise_warning(
                    f"Parameter 'seed' is ignored by strategy '{strategy}'."
                )

    async def load(self) -> AsyncIterator[Optional[DialogueStateTracker]]:
        """Loads trackers according to strategy.

        Raises:
            MarkerTrackerStoreError: If the tracker store failed to list the
                conversations or to read one of them. Loading stops there:
                an outage must not look like a store without conversations,
                and results that skipped a conversation would look complete.
                A conversation whose stored events cannot be decoded is
                skipped with a warning instead.
        """
        try:
            stored_keys = list(await self.tracker_store.keys())
        except Exception as error:
            raise MarkerTrackerStoreError(
                f"Could not list the conversations in the tracker store "
                f"({type(error).__name__}). Marker evaluation stopped. Check "
                f"the tracker store and run the evaluation again."
            ) from error
        if self.count is not None and self.count > len(stored_keys):
            # Warn here as user may have overestimated size of data set
            rasa.shared.utils.io.raise_warning(
                "'count' exceeds number of trackers in the store -\
                    all trackers will be processed."
            )
            self.count = len(stored_keys)

        keys = self.strategy(stored_keys, self.count)
        for sender in keys:
            # Marker evaluation holds no conversation lock and reads
            # conversations of any length, so the store's call timeout does
            # not apply. The block ends before the yield: a generator must not
            # leave the request set for its consumer.
            try:
                with without_call_timeout():
                    tracker = await self.tracker_store.retrieve_full_tracker(sender)
            except MissingMandatoryEventPropertiesError as error:
                structlogger.warning(
                    "marker_tracker_loader.unreadable_conversation_skipped",
                    **error.log_fields,
                )
                continue
            except UNDECODABLE_CONVERSATION_ERRORS as error:
                # The store answered and the stored events are the problem:
                # the next evaluation would stop at this conversation again.
                structlogger.warning(
                    "marker_tracker_loader.undecodable_conversation_skipped",
                    sender_id=sender,
                    error_type=type(error).__name__,
                )
                continue
            except Exception as error:
                raise MarkerTrackerStoreError(
                    f"Could not read conversation '{sender}' from the "
                    f"tracker store ({type(error).__name__}). Marker "
                    f"evaluation stopped and its results are incomplete. "
                    f"Check the tracker store and run the evaluation again."
                ) from error
            yield tracker
