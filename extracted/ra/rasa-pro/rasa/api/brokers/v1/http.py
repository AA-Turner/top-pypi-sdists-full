"""HTTP Mantle event broker builtin (Studio ingestion)."""

from __future__ import annotations

import asyncio
import json
import math
import os
import random
import re
import uuid
from asyncio import AbstractEventLoop
from http import HTTPStatus
from time import monotonic
from typing import Any, Dict, Iterator, List, NoReturn, Optional, Text, Tuple
from urllib.parse import quote, urlparse, urlunparse

import aiohttp
import structlog
from pydantic import BaseModel, ConfigDict, ValidationError

from rasa.api.brokers.config_values import (
    as_bool,
    as_number,
    positive_int,
    positive_number,
)
from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings
from rasa.shared.core.event_identity import EVENT_ID_KEY
from rasa.shared.engine_version import (
    DEFAULT_ENGINE_VERSION,
    MANTLE_ENGINE_VERSION,
)
from rasa.shared.exceptions import InvalidConfigException, RasaException
from rasa.shared.utils.io import ENV_VAR_PLACEHOLDER
from rasa.utils.endpoints import EndpointConfig
from rasa.utils.url_tools import strip_url_credentials
from rasa.version import __version__

structlogger = structlog.get_logger()

HTTP_BROKER_TYPE = "http"

#: Version of the ingestion envelope this broker speaks. Studio rejects a batch
#: whose version it does not understand rather than guessing at the shape.
CONTRACT_VERSION = 1

#: Studio refuses a larger batch outright, so a turn with more events than this
#: is split across requests.
MAX_EVENTS_PER_BATCH = 100

DEFAULT_TIMEOUT_IN_SECONDS = 10.0
DEFAULT_RETRIES = 3
DEFAULT_RETRY_DELAY_IN_SECONDS = 1.0
DEFAULT_MAX_RETRY_DELAY_IN_SECONDS = 30.0

#: Requests allowed to be in flight before further batches are dropped. Bounds
#: the memory a stalled Studio can cost us.
DEFAULT_MAX_IN_FLIGHT_REQUESTS = 100

#: Margin on top of one request timeout when waiting for in-flight batches at
#: shutdown. Not derived from the retry schedule: `close` stops the retries.
_DRAIN_GRACE_IN_SECONDS = 2.0

#: Audience Studio issues event intake tokens for. Without it Studio issues a
#: token its intake refuses.
STUDIO_TOKEN_RESOURCE = "urn:rasa:studio"
_STUDIO_TOKEN_PATH = "/api/auth/oauth2/token"
_TOKEN_RENEWAL_MARGIN_IN_SECONDS = 60.0
#: Studio's token lifetime, assumed when an answer has no usable `expires_in`.
#: Assuming zero would request a token for every batch and hit Studio's limit
#: on token requests.
_DEFAULT_TOKEN_LIFETIME_IN_SECONDS = 600.0
#: Pause after Studio refuses the credential, so a revoked or mistyped one does
#: not cost a token request for every batch.
_TOKEN_REFUSAL_COOLDOWN_IN_SECONDS = 60.0
_USER_AGENT = f"rasa-pro/{__version__}"


class RejectedEvent(BaseModel):
    """An event Studio will not store, however often it is sent."""

    model_config = ConfigDict(frozen=True)

    index: int
    event_id: Optional[str] = None
    reason: Optional[str] = None


class IngestionResult(BaseModel):
    """What Studio reported about one delivered batch."""

    model_config = ConfigDict(frozen=True)

    #: Events Studio refused. These are lost; resending cannot change that.
    rejected: List[RejectedEvent] = []


class TransientDeliveryError(RasaException):
    """Delivery failed in a way that sending again might fix."""


class PermanentDeliveryError(RasaException):
    """Delivery failed in a way that sending again cannot fix."""


class HttpEventBroker(EventBroker):
    """Publishes Mantle tracker events to Rasa Studio over HTTP.

    The alternative to Kafka for assistants that do not want to run a broker.

    Delivery is best-effort: nothing in the save path waits on the result, and
    a batch that cannot be delivered is retried a bounded number of times and
    then dropped with a log. A retry may send an event Studio already stored,
    which it discards by ``event_id``.

    One tracker save is one request, so the events of a single save arrive in
    the order they were appended. Separate saves are separate requests with no
    ordering between them — a retry can let a later save land first — as are
    the chunks of a save too large for one batch. Studio orders a conversation
    by event timestamp when it reads it back, so this does not decide what a
    user sees.

    Only Mantle assistants produce the ProtoJSON events this transport sends;
    on any other engine the events have no representation in the contract.
    """

    def __init__(self) -> None:
        """Create an unconnected HTTP event broker."""
        super().__init__()
        self.url: Optional[Text] = None
        self.timeout = DEFAULT_TIMEOUT_IN_SECONDS
        self.retries = DEFAULT_RETRIES
        self.retry_delay_in_seconds = DEFAULT_RETRY_DELAY_IN_SECONDS
        self.max_retry_delay_in_seconds = DEFAULT_MAX_RETRY_DELAY_IN_SECONDS
        self.max_in_flight_requests = DEFAULT_MAX_IN_FLIGHT_REQUESTS
        self.endpoint: Optional[EndpointConfig] = None
        self.stream_pii = True
        # `None` leaves the live anonymizer's own default in place.
        self.anonymization_max_pending_saves: Optional[int] = None
        self.anonymization_timeout_in_seconds: Optional[float] = None
        self._ssl_context: Any = None
        self._engine_version: Text = DEFAULT_ENGINE_VERSION
        self._engine_refused = False
        self._engine_refusal_logged = False
        self._session: Optional[aiohttp.ClientSession] = None
        self._session_loop: Optional[AbstractEventLoop] = None
        self._token: Optional[_StudioToken] = None
        # Maps each in-flight task to the number of events it carries, so a
        # batch abandoned at shutdown can say what it cost.
        self._in_flight: Dict[asyncio.Task, int] = {}
        self._closing = asyncio.Event()
        self._closed = False
        self._shut_down = False

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure the HTTP client from Mantle settings."""
        params = dict(settings.params)
        url = params.pop("url", None)
        # Rebuild EndpointConfig so headers, auth, token and TLS settings land
        # on the same object the send path already reads. Named HTTP tuning
        # keys (timeout, retries, …) ride along in ``kwargs``.
        endpoint = EndpointConfig(url=url, **params)
        self._configure(url=url, endpoint=endpoint, **endpoint.kwargs)

    def _configure(
        self,
        url: Optional[Text] = None,
        timeout: float = DEFAULT_TIMEOUT_IN_SECONDS,
        retries: int = DEFAULT_RETRIES,
        retry_delay_in_seconds: float = DEFAULT_RETRY_DELAY_IN_SECONDS,
        max_retry_delay_in_seconds: float = DEFAULT_MAX_RETRY_DELAY_IN_SECONDS,
        max_in_flight_requests: int = DEFAULT_MAX_IN_FLIGHT_REQUESTS,
        endpoint: Optional[EndpointConfig] = None,
        **kwargs: Any,
    ) -> None:
        """Apply connection settings for Studio's ingestion endpoint.

        Args:
            url: Studio's ingestion endpoint, for example
                `https://studio.example.com/api/events`.
            timeout: Seconds to wait for a single request before giving up on it.
            retries: Attempts after the first before a batch is dropped.
            retry_delay_in_seconds: Delay before the first retry. Doubles on each
                further attempt.
            max_retry_delay_in_seconds: Ceiling for the doubling delay.
            max_in_flight_requests: Requests allowed in flight before further
                batches are dropped rather than queued without limit.
            endpoint: Pre-built endpoint configuration. Carries the headers,
                auth and SSL settings the user configured.
            kwargs: Remaining endpoint configuration. `stream_pii: false`
                makes the tracker store send each save anonymized, with
                `anonymization_max_pending_saves` and
                `anonymization_timeout_in_seconds` tuning the anonymizer.
                `client_id`, `client_secret` and `token_url` set the Studio
                credential the broker requests a token with. Anything else is
                named in a warning and ignored.

        Raises:
            RasaException: If the configuration cannot produce a usable client.
        """
        if not url:
            raise RasaException(
                "An HTTP event broker needs a `url` pointing at an event "
                "ingestion endpoint, for example "
                "`https://studio.example.com/api/events`."
            )

        self.url = url
        self.timeout = positive_number(timeout, "timeout")
        self.retries = _non_negative(retries, "retries")
        self.retry_delay_in_seconds = positive_number(
            retry_delay_in_seconds, "retry_delay_in_seconds"
        )
        self.max_retry_delay_in_seconds = positive_number(
            max_retry_delay_in_seconds, "max_retry_delay_in_seconds"
        )
        self.max_in_flight_requests = positive_int(
            max_in_flight_requests, "max_in_flight_requests"
        )

        if self.max_retry_delay_in_seconds < self.retry_delay_in_seconds:
            raise RasaException(
                f"`max_retry_delay_in_seconds` "
                f"({self.max_retry_delay_in_seconds}) must not be smaller than "
                f"`retry_delay_in_seconds` ({self.retry_delay_in_seconds})."
            )

        # Kept for the headers, basic auth, token and SSL context the user
        # configured. Its `request()` is deliberately not used: it opens a new
        # session per call, which would discard the connection pool every time.
        self.endpoint = endpoint or EndpointConfig(url=url)

        # Declared rather than left absent: the save path asks for it by name
        # before deciding whether to stream at all. With `false` it hands each
        # save to the live anonymizer, which publishes on this same endpoint.
        self.stream_pii = as_bool(kwargs.pop("stream_pii", True), "stream_pii")
        self._configure_anonymization(kwargs)

        # Anonymization topics and queues are a Kafka and Pika fan-out to a
        # second destination; this transport has one endpoint.
        for anonymization_key in ("anonymization_topics", "anonymization_queues"):
            if kwargs.pop(anonymization_key, None):
                raise RasaException(
                    f"`{anonymization_key}` sends anonymized events to a "
                    f"separate Kafka topic or Pika queue, which an HTTP event "
                    f"broker does not have. For anonymized events over HTTP, "
                    f"set `stream_pii: false` instead."
                )

        self._token = _studio_token(url, self.endpoint, kwargs)

        if kwargs:
            # Named rather than ignored: a misspelled setting would otherwise
            # look like it had been applied.
            structlogger.warning(
                "http_event_broker.unknown_settings",
                event_info=(
                    "Ignoring event broker settings that this broker does not "
                    "recognise. Check them for typos."
                ),
                settings=sorted(kwargs),
            )

        # Built once: it reads the CA file from disk, which is not something
        # to repeat on every request.
        self._ssl_context = self.endpoint.create_ssl_context()

    @property
    def _loggable_url(self) -> Text:
        """The configured url without the credentials it may embed.

        A url can carry a password in its userinfo or a key in its query, and
        both work, so the url as configured never goes into a log or an error
        message. Derived on each read so it follows `url` if that changes.
        """
        if not self.url:
            return ""
        return strip_url_credentials(self.url)

    def _require_endpoint(self) -> EndpointConfig:
        """Return the configured endpoint, or fail if connect was skipped."""
        if self.endpoint is None or not self.url:
            raise RuntimeError("HttpEventBroker.connect must be called before use.")
        return self.endpoint

    def _batches(
        self, events: List[Dict[Text, Any]]
    ) -> Iterator[List[Dict[Text, Any]]]:
        """Splits events into batches Studio will accept.

        Args:
            events: Serialised events for a single conversation.

        Yields:
            Batches of at most `MAX_EVENTS_PER_BATCH` events, in order.
        """
        for start in range(0, len(events), MAX_EVENTS_PER_BATCH):
            yield events[start : start + MAX_EVENTS_PER_BATCH]

    def _payload(self, events: List[Dict[Text, Any]]) -> Dict[Text, Any]:
        """Wraps one conversation's events in the versioned envelope.

        Args:
            events: A non-empty batch of serialised events for one
                conversation.

        Returns:
            The request body to post to Studio.

        Raises:
            ValueError: If the batch is empty, which means the caller built it
                wrong.
        """
        if not events:
            raise ValueError("Cannot build a payload for an empty batch.")

        # The envelope names no conversation: Studio reads it from the first
        # event and refuses the batch if the rest disagree, naming the event
        # that does. Repeating that here would only reach the catch-all with a
        # vaguer message.
        return {
            "contract_version": CONTRACT_VERSION,
            "events": events,
        }

    @property
    def engine_version(self) -> Text:
        """Engine version of the model publishing through this broker."""
        return self._engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Text) -> None:
        """Refuses an engine whose events this transport cannot carry.

        Only Mantle produces the ProtoJSON events Studio's ingestion endpoint
        accepts; on any other engine there is nothing to send. Checked here
        because the engine is unknown when the broker is built: it arrives
        with the model, which the tracker store passes on. That is still
        startup, and still before anything is published.

        Args:
            engine_version: Engine version of the model that was loaded.

        Raises:
            InvalidConfigException: If the model is not a Mantle model.
        """
        try:
            self.raise_if_engine_unsupported(engine_version)
        except InvalidConfigException:
            # Remembered for callers that set the engine without asking first
            # and carry on past the error. Publishing this engine's events
            # would only earn 400s and lose them, which is what refusing the
            # engine was meant to avoid.
            self._engine_refused = True
            raise

        self._engine_refused = False
        # Re-armed, so a later model that brings the mismatch back says so.
        self._engine_refusal_logged = False
        self._engine_version = engine_version

    def raise_if_engine_unsupported(self, engine_version: Optional[Text]) -> None:
        """Refuses an engine whose events this transport cannot carry.

        Separate from the setter so a caller can ask before it starts
        swapping state around, and leave nothing half-changed when the answer
        is no.

        Args:
            engine_version: Engine version of the model in question.

        Raises:
            InvalidConfigException: If the model is not a Mantle model.
        """
        if engine_version is not None and engine_version != MANTLE_ENGINE_VERSION:
            raise InvalidConfigException(
                f"The HTTP event broker carries Mantle events only, but this "
                f"assistant runs on '{engine_version}'. Either run a Mantle "
                f"assistant, or configure a different event broker type."
            )

    def publishes_pii(self) -> bool:
        """Return the broker's ``stream_pii`` setting.

        Span content follows it, so spans never carry the PII that
        ``stream_pii: false`` keeps out of the events.
        """
        return bool(self.stream_pii)

    def publish(self, event: Dict[Text, Any]) -> None:
        """Publishes a single event. See the parent class for more information."""
        self.publish_batch([event])

    def publish_batch(self, events: List[Dict[Text, Any]]) -> None:
        """Sends one conversation's new events without waiting for them.

        Returns as soon as the work is scheduled, so saving a tracker never
        waits on Studio. The events of one call keep their order because they
        travel in one request; separate calls have no order between them.

        Args:
            events: Serialised events for a single conversation, in the order
                they were appended.
        """
        if not events:
            return

        if self._closed:
            self._drop(events, "the event broker has been closed")
            return

        if self._engine_refused:
            # Said once. The engine cannot change without a new model, and the
            # classic path publishes one event at a time, so repeating this
            # would bury the rest of the log in identical lines.
            if not self._engine_refusal_logged:
                self._engine_refusal_logged = True
                # Error rather than warning: this is not one batch lost but
                # every event for as long as this model is loaded.
                structlogger.error(
                    "http_event_broker.publish.engine_refused",
                    event_info=(
                        "Dropping events because this assistant's engine is "
                        "not one this broker carries. They will not reach the "
                        "endpoint, and further events will be dropped without "
                        "logging until a supported model is loaded."
                    ),
                )
            return

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # Scheduling needs a loop, and this broker does not own one. The
            # live save path always has one; this is a caller we do not serve.
            self._drop(events, "there is no running event loop to send them on")
            return

        if len(self._in_flight) >= self.max_in_flight_requests:
            # Studio is not keeping up. Dropping the newest save bounds the
            # memory the backlog can cost; the alternative is growing it until
            # the process dies. Judged per save, not per request, so a save is
            # never half sent.
            self._drop(events, "too many requests are already in flight")
            return

        # One task for the whole save, sending its batches one after another.
        # Separate tasks would race, so a save too large for one request could
        # arrive out of order or land only in part.
        task = loop.create_task(self._deliver_save(events))
        # Held so the task is not garbage collected mid-flight, and so `close`
        # has something to wait on.
        self._in_flight[task] = len(events)
        task.add_done_callback(self._in_flight.pop)

    def _drop(self, events: List[Dict[Text, Any]], reason: Text) -> None:
        """Records events that were never sent."""
        structlogger.warning(
            "http_event_broker.publish.dropped",
            event_info=f"Dropping events because {reason}. They are lost.",
            events=len(events),
            reason=reason,
        )

    async def _deliver_save(self, events: List[Dict[Text, Any]]) -> None:
        """Sends a whole save, one batch after another.

        Sequential so the batches of a save too large for one request keep
        their order, and so a save that starts arriving does not stop halfway
        while later batches land.

        Args:
            events: Serialised events for a single conversation, in order.
        """
        sent = 0
        for batch in self._batches(events):
            if await self._deliver(batch) is not None:
                sent += len(batch)
                # So that a save cancelled at shutdown reports what is still
                # outstanding rather than everything it started with.
                task = asyncio.current_task()
                if task is not None and task in self._in_flight:
                    self._in_flight[task] = len(events) - sent
                continue

            # The dropped batch logged itself. Sending what follows would put
            # the save into Studio with a hole in the middle, so it stops here.
            unsent = events[sent + len(batch) :]
            if unsent:
                self._drop(
                    unsent, "an earlier batch of the same save was not delivered"
                )
            return

    async def _deliver(
        self, events: List[Dict[Text, Any]]
    ) -> Optional[IngestionResult]:
        """Sends one batch, trying again while there is reason to think it helps.

        Nothing waits on this, so a batch that cannot be delivered is dropped
        rather than held: the alternative is growing a backlog that a restart
        would lose anyway. Every drop is logged with the events it cost.

        Each attempt mints its own request id, sent as `X-Request-ID` and
        logged with every record about that attempt.

        Args:
            events: A non-empty batch of serialised events for one conversation.

        Returns:
            What the endpoint reported, or `None` if the batch was not
            delivered.
        """
        delay = self.retry_delay_in_seconds

        for attempt in range(self.retries + 1):
            # Per attempt, so a retry is distinguishable from the request it
            # replaces in our logs and in the receiver's.
            request_id = uuid.uuid4().hex

            try:
                return await self._send_batch(events, request_id)
            except PermanentDeliveryError:
                # Logged once, where it was classified: that line has the
                # status, the request id and the event count. Repeating it
                # here only doubled every failure in the log.
                return None
            except TransientDeliveryError as error:
                # Checked before shutdown: when the last attempt fails as the
                # broker closes, every attempt really was made and failed, so
                # that is the more useful thing to say.
                if attempt == self.retries:
                    structlogger.error(
                        "http_event_broker.deliver.exhausted_retries",
                        event_info=(
                            "Giving up on a batch after every attempt failed. "
                            "Those events are lost."
                        ),
                        request_id=request_id,
                        attempts=attempt + 1,
                        events=len(events),
                        error=str(error),
                    )
                    return None

                # Shutdown stops the retry schedule, which the user can set to
                # run for minutes. Only reached with attempts still unused.
                if self._closed:
                    structlogger.warning(
                        "http_event_broker.deliver.abandoned_at_shutdown",
                        event_info=(
                            "Shutdown stopped a batch that had attempts left. "
                            "Those events are lost."
                        ),
                        request_id=request_id,
                        attempts=attempt + 1,
                        events=len(events),
                        error=str(error),
                    )
                    return None

                if await self._sleep_unless_closing(_with_jitter(delay)):
                    structlogger.warning(
                        "http_event_broker.deliver.abandoned_at_shutdown",
                        event_info=(
                            "Shutdown interrupted a retry. Those events are lost."
                        ),
                        # The attempt whose retry was interrupted.
                        request_id=request_id,
                        attempts=attempt + 1,
                        events=len(events),
                    )
                    return None

                # Widen the gap each time, but never past the configured
                # ceiling, so a long outage does not turn into a long sleep.
                delay = min(delay * 2, self.max_retry_delay_in_seconds)
            except Exception:
                # Last resort. Without this an unforeseen error kills the task
                # silently, and the events go with it: nothing awaits the task,
                # so the traceback is never retrieved.
                structlogger.exception(
                    "http_event_broker.deliver.unexpected_error",
                    event_info=(
                        "Dropping events after an unexpected error. They are lost."
                    ),
                    request_id=request_id,
                    attempt=attempt + 1,
                    events=len(events),
                )
                return None

        return None

    async def _sleep_unless_closing(self, seconds: float) -> bool:
        """Waits, returning early if shutdown starts.

        Args:
            seconds: How long to wait before the next attempt.

        Returns:
            `True` if shutdown started while waiting, `False` if the wait
            simply finished.
        """
        try:
            await asyncio.wait_for(self._closing.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            return False
        return True

    def _client_session(self) -> aiohttp.ClientSession:
        """Returns the shared session, creating it on first use.

        Created lazily so it binds to the running event loop rather than
        whichever loop happened to exist at construction. One session for the
        broker's lifetime is what keeps connections pooled; building one per
        request would pay for a new handshake every time.

        Raises:
            PermanentDeliveryError: If the broker has been closed.
        """
        running_loop = asyncio.get_running_loop()

        # A session is bound to the loop that created it, and using one from a
        # different loop fails at request time. A changed loop means the old
        # session belongs to a loop that is finished with, so a new one is due.
        if (
            self._session is not None
            and not self._session.closed
            and self._session_loop is running_loop
        ):
            return self._session

        if self._shut_down:
            # `_closed` is not enough: it goes up at the start of `close`, and
            # a batch scheduled just before that has not run yet and still
            # needs a session to be drained on.
            structlogger.error(
                "http_event_broker.send.after_close",
                event_info=(
                    "Dropping events offered after the broker was closed. "
                    "They will not reach the endpoint."
                ),
            )
            raise PermanentDeliveryError("The event broker has been closed.")

        endpoint = self._require_endpoint()
        auth = None
        if endpoint.basic_auth:
            auth = aiohttp.BasicAuth(
                endpoint.basic_auth["username"],
                endpoint.basic_auth["password"],
            )

        self._session = aiohttp.ClientSession(
            headers=endpoint.headers,
            auth=auth,
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            connector=aiohttp.TCPConnector(
                limit=self.max_in_flight_requests,
                # Set here so the CA file is read once, not per request.
                ssl=self._ssl_context if self._ssl_context is not None else True,
            ),
        )
        self._session_loop = running_loop
        # An `asyncio.Event` or `asyncio.Lock` binds to the loop that first
        # waits on it, so it belongs with the session: waiters on the retired
        # loop are retired with it, and a `close` on the new loop must be able
        # to wake the new waiters.
        self._closing = asyncio.Event()
        if self._token is not None:
            self._token.lock = asyncio.Lock()
        if self._closed:
            # Built by a save drained during `close`, after `close` signalled.
            # A fresh event would quietly undo that signal for later waiters.
            self._closing.set()

        return self._session

    async def _send_batch(
        self, events: List[Dict[Text, Any]], request_id: Text
    ) -> IngestionResult:
        """Posts one batch of a conversation's events to Studio.

        Args:
            events: A non-empty batch of serialised events for one conversation.
            request_id: Identifies this attempt, in our logs and the
                receiver's.

        Returns:
            What Studio reported about the batch. Events it rejected are named
            in the result rather than raised: they are already lost, and the
            rest of the batch was stored.

        Raises:
            TransientDeliveryError: The batch may still get through if sent
                again — a timeout, a dropped connection, or Studio being
                unavailable or overloaded.
            PermanentDeliveryError: Sending the same batch again cannot work —
                Studio refused the request itself, or the broker is closed.
        """
        payload = self._payload(events)
        endpoint = self._require_endpoint()
        session = self._client_session()
        token = self._token
        renewed = False

        try:
            while True:
                # Correlates this attempt with the receiving end's own logs.
                headers = {"X-Request-ID": request_id}
                bearer = await token.bearer(session) if token is not None else None
                if bearer is not None:
                    headers["Authorization"] = f"Bearer {bearer}"

                async with session.post(
                    self.url,
                    json=payload,
                    params=endpoint.combine_parameters(),
                    headers=headers,
                    # A 307 or 308 would re-post the whole batch, user text and
                    # all, to whatever host `Location` names. The configured URL
                    # is the only place these events may go.
                    allow_redirects=False,
                ) as response:
                    if (
                        response.status == HTTPStatus.UNAUTHORIZED
                        and token is not None
                        and bearer is not None
                        and not renewed
                    ):
                        token.discard(bearer)
                        renewed = True
                        continue
                    return await self._read_response(response, request_id, len(events))
        except asyncio.TimeoutError as error:
            # Studio may well have stored the batch and simply answered too
            # late. Resending is safe because it deduplicates by `event_id`.
            structlogger.warning(
                "http_event_broker.send.timeout",
                event_info=(
                    "The endpoint did not answer in time. The batch will be sent "
                    "again if attempts remain."
                ),
                request_id=request_id,
                timeout=self.timeout,
                events=len(events),
            )
            raise TransientDeliveryError(
                f"No answer from {self._loggable_url} within {self.timeout}s."
            ) from error
        except (aiohttp.InvalidURL, aiohttp.ClientSSLError) as error:
            # A bad URL or an untrusted certificate is configuration, and
            # repeating the request cannot fix either. Caught before
            # `ClientConnectionError`, which `ClientSSLError` inherits from.
            structlogger.error(
                "http_event_broker.send.misconfigured",
                event_info=(
                    "Dropping events because the endpoint cannot be reached with "
                    "this configuration. Check the url and TLS settings."
                ),
                request_id=request_id,
                url=self._loggable_url,
                error=_without_url_credentials(str(error)),
                events=len(events),
            )
            raise PermanentDeliveryError(
                f"Cannot reach {self._loggable_url} as configured: "
                f"{_without_url_credentials(str(error))}"
            ) from error
        except aiohttp.ClientConnectionError as error:
            # Refused, reset, or dropped mid-request. Distinguished from a
            # timeout because it usually means Studio is down or unreachable
            # rather than slow.
            structlogger.warning(
                "http_event_broker.send.connection_failed",
                event_info=(
                    "Could not reach the endpoint. The batch will be sent again if "
                    "attempts remain."
                ),
                request_id=request_id,
                url=self._loggable_url,
                error=_without_url_credentials(str(error)),
                events=len(events),
            )
            raise TransientDeliveryError(
                f"Could not reach {self._loggable_url}: "
                f"{_without_url_credentials(str(error))}"
            ) from error
        except aiohttp.ClientError as error:
            # Anything else aiohttp raises. Treated as worth another attempt:
            # dropping events on an unrecognised client error loses more than
            # a retry costs.
            structlogger.warning(
                "http_event_broker.send.failed",
                event_info=(
                    "Sending the batch failed. It will be sent again "
                    "if attempts remain."
                ),
                request_id=request_id,
                error=_without_url_credentials(str(error)),
                events=len(events),
            )
            raise TransientDeliveryError(
                f"Failed to send events to {self._loggable_url}: "
                f"{_without_url_credentials(str(error))}"
            ) from error

    async def _read_response(
        self, response: aiohttp.ClientResponse, request_id: str, events: int
    ) -> IngestionResult:
        """Turns Studio's answer into a result or the right kind of failure.

        Args:
            response: Studio's answer to one batch.
            request_id: Identifies this attempt in our logs.
            events: How many events the batch carries, for the log.

        Returns:
            What Studio reported about the batch.

        Raises:
            TransientDeliveryError: The status says to try again later.
            PermanentDeliveryError: The status says the request was wrong.
        """
        if 300 <= response.status < 400:
            # Not followed, so this is the endpoint telling us it has moved.
            # Repeating the request cannot fix a URL that points at the wrong
            # place.
            structlogger.error(
                "http_event_broker.send.misconfigured",
                event_info=(
                    "The ingestion endpoint redirected. Point `url` at "
                    "the address it names instead of relying on a redirect."
                ),
                request_id=request_id,
                status=response.status,
                location=response.headers.get("Location"),
            )
            raise PermanentDeliveryError(
                f"The ingestion endpoint redirected with {response.status}."
            )

        if response.status == HTTPStatus.UNAUTHORIZED:
            # The body is not logged, even at DEBUG: it may quote the token.
            structlogger.error(
                "http_event_broker.send.unauthorized",
                event_info=(
                    "The endpoint did not accept the broker's token. Set "
                    "`client_id` and `client_secret` to a Rasa Pro credential "
                    "from Studio. The events in this batch are lost."
                ),
                request_id=request_id,
                status=response.status,
                events=events,
            )
            raise PermanentDeliveryError("The endpoint answered 401 Unauthorized.")

        if response.status == HTTPStatus.SERVICE_UNAVAILABLE:
            # Studio answers 503 for exactly one thing: the project named by
            # `assistant_id` does not exist. Creating it is somebody's action,
            # not something waiting fixes, so the batch is dropped with the
            # reason rather than retried into the same answer. Studio being
            # down does not land here — there is nothing in front of it to
            # answer on its behalf, so that surfaces as a connection error.
            structlogger.error(
                "http_event_broker.send.unavailable",
                event_info=(
                    "The endpoint answered 503 Service Unavailable, which is "
                    "not retried. The detail it gave says why. The events in "
                    "this batch are lost."
                ),
                request_id=request_id,
                status=response.status,
                # Studio's 503 body names the project and nothing else, so it
                # is safe to show at this level, and it is the actionable part.
                detail=await _error_body(response),
            )
            raise PermanentDeliveryError(
                "The endpoint answered 503 Service Unavailable, which is not retried."
            )

        if response.status >= 500:
            structlogger.warning(
                "http_event_broker.send.rejected_temporarily",
                event_info=(
                    "The endpoint could not store the batch. It will be sent again "
                    "if attempts remain."
                ),
                request_id=request_id,
                status=response.status,
            )
            await _log_error_detail(response, request_id)
            raise TransientDeliveryError(
                f"The endpoint answered {response.status} and may accept the "
                f"batch later."
            )

        if response.status >= 400:
            # The request itself is wrong — a stale contract version, a
            # malformed event, a bad URL. Retrying would loop forever.
            structlogger.error(
                "http_event_broker.send.refused",
                event_info=(
                    "The endpoint refused the batch and will refuse it again. The "
                    "events in it are lost."
                ),
                request_id=request_id,
                status=response.status,
                events=events,
            )
            await _log_error_detail(response, request_id)
            raise PermanentDeliveryError(
                f"The endpoint refused the batch with {response.status}."
            )

        return await self._read_success(response, request_id)

    async def _read_success(
        self, response: aiohttp.ClientResponse, request_id: str
    ) -> IngestionResult:
        """Reads what Studio stored, tolerating an answer it cannot parse."""
        try:
            body = await response.json(content_type=None)
        except ValueError:
            body = None

        if not isinstance(body, dict) or body.get("contract_version") is None:
            # Treating this as stored would be trusting whatever answered. A
            # proxy or login page can return 200 just as easily as Studio can,
            # and the events would be dropped in silence. Retrying is safe:
            # Studio discards anything it already has.
            structlogger.warning(
                "http_event_broker.send.unrecognised_response",
                event_info=(
                    "The answer did not come from an event ingestion endpoint. "
                    "The batch will be sent again if attempts remain."
                ),
                request_id=request_id,
                status=response.status,
            )
            raise TransientDeliveryError(
                f"Answer to {request_id} is not from an event ingestion endpoint."
            )

        try:
            result = IngestionResult(
                rejected=[
                    RejectedEvent(
                        index=rejected.get("index", -1),
                        event_id=rejected.get(EVENT_ID_KEY),
                        reason=rejected.get("reason"),
                    )
                    for rejected in body.get("rejected") or []
                    if isinstance(rejected, dict)
                ],
            )
        except (ValidationError, TypeError) as error:
            # Studio's answer says it is Studio but does not have the shape of
            # one. The validation error quotes the offending values, which can
            # be event content, so only the field names are logged here.
            structlogger.warning(
                "http_event_broker.send.malformed_response",
                event_info=(
                    "The answer could not be read. The batch will be sent "
                    "again if attempts remain."
                ),
                request_id=request_id,
                fields=sorted(body),
            )
            raise TransientDeliveryError(
                f"Answer to {request_id} is not the shape this contract defines."
            ) from error

        if result.rejected:
            # Not an error for the batch: the rest of it was stored, and these
            # cannot be fixed by sending them again. Logged so the events that
            # will never appear in Studio are at least accounted for here.
            structlogger.error(
                "http_event_broker.send.events_rejected",
                event_info=(
                    "The endpoint stored the batch but refused some of its events. "
                    "Those events are lost."
                ),
                request_id=request_id,
                rejected=[event.model_dump() for event in result.rejected],
            )

        return result

    def _configure_anonymization(self, kwargs: Dict[Text, Any]) -> None:
        """Read the live anonymizer's settings out of *kwargs*.

        They only take effect with `stream_pii: false`, so with `true` they
        are named in a warning rather than silently ignored.
        """
        configured = [
            key
            for key in (
                "anonymization_max_pending_saves",
                "anonymization_timeout_in_seconds",
            )
            if kwargs.get(key) is not None
        ]
        max_pending_saves = kwargs.pop("anonymization_max_pending_saves", None)
        timeout_in_seconds = kwargs.pop("anonymization_timeout_in_seconds", None)
        if max_pending_saves is not None:
            self.anonymization_max_pending_saves = positive_int(
                max_pending_saves, "anonymization_max_pending_saves"
            )
        if timeout_in_seconds is not None:
            self.anonymization_timeout_in_seconds = positive_number(
                timeout_in_seconds, "anonymization_timeout_in_seconds"
            )
        if configured and self.stream_pii:
            structlogger.warning(
                "http_event_broker.anonymization_settings_unused",
                event_info=(
                    "These settings tune anonymized streaming, which only runs "
                    "with `stream_pii: false`. They have no effect."
                ),
                settings=configured,
            )
        return None

    async def close(self) -> None:
        """Lets in-flight batches finish, then closes the shared session.

        Setting `_closed` first stops any in-flight save starting a further
        attempt, and waking anything on a retry delay keeps the wait bounded by
        one request rather than by the whole configured retry schedule, which
        can run to minutes. Saves that outlast that wait are named in a log and
        then cancelled.

        Safe to call more than once.
        """
        self._closed = True
        # Wakes anything waiting out a backoff, so shutdown is not held up by
        # a retry delay the user configured.
        self._closing.set()

        if self._in_flight:
            _, pending = await asyncio.wait(
                set(self._in_flight), timeout=self.timeout + _DRAIN_GRACE_IN_SECONDS
            )

            if pending:
                structlogger.warning(
                    "http_event_broker.close.drain_timed_out",
                    event_info=(
                        "Giving up on saves still in flight at shutdown. "
                        "Those events are lost."
                    ),
                    saves=len(pending),
                    events=sum(self._in_flight.get(task, 0) for task in pending),
                )
                for task in pending:
                    task.cancel()

                # Cancellation only asks. Without waiting for them to unwind,
                # the session closes underneath a request still in progress.
                # This cannot hang: `CancelledError` derives from
                # `BaseException`, so the catch-all in `_deliver` does not
                # swallow it. Keep it that way.
                await asyncio.gather(*pending, return_exceptions=True)

        self._shut_down = True

        if self._session is not None and not self._session.closed:
            await self._session.close()

        self._session = None
        self._session_loop = None


class _StudioToken:
    """Requests and caches the access token a Studio credential grants.

    One request is in flight at a time, so a burst of batches shares one token
    rather than each asking for its own.
    """

    def __init__(self, client_id: Text, client_secret: Text, token_url: Text) -> None:
        """Hold a credential; no token is requested until the first batch."""
        self.token_url = token_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._access_token: Optional[Text] = None
        self._renew_at = 0.0
        self._refused_until = 0.0
        self.lock = asyncio.Lock()
        self._requests_finished = 0

    @property
    def client_id(self) -> Text:
        """The client ID with its `${VAR}` placeholders expanded."""
        return _expand_placeholder(self._client_id) or self._client_id

    async def bearer(self, session: aiohttp.ClientSession) -> Text:
        """Returns a token that has more than the renewal margin left.

        Args:
            session: The broker's session, so the token request reuses its pool.

        Returns:
            The access token to send as a Bearer token.

        Raises:
            TransientDeliveryError: Studio may issue a token if asked again.
            PermanentDeliveryError: Studio refused the credential less than the
                cooldown ago, or refused the token request itself since Rasa Pro
                started.
        """
        requests_finished_before_waiting = self._requests_finished
        async with self.lock:
            if self._access_token is None or monotonic() >= self._renew_at:
                self._raise_if_refused()
                # Without this, each waiter repeats a request that just failed,
                # one timeout after another, while the in-flight limit fills.
                if self._requests_finished != requests_finished_before_waiting:
                    raise TransientDeliveryError(
                        "A token request failed while this batch waited for it."
                    )
                try:
                    self._access_token, self._renew_at = await self._request(session)
                finally:
                    self._requests_finished += 1
            return self._access_token

    def discard(self, access_token: Text) -> None:
        """Forgets a token Studio no longer accepts.

        Keeps the current token if another batch already replaced the one this
        batch sent, so one rejected token costs one renewal.
        """
        if self._access_token == access_token:
            self._access_token = None

    def _raise_if_refused(self) -> None:
        """Drops the batch while token requests are paused or stopped."""
        if math.isinf(self._refused_until):
            structlogger.warning(
                "http_event_broker.token.stopped",
                event_info=(
                    "Dropping a batch because Studio refused the token request "
                    "itself. The broker asks for a token again only after Rasa "
                    "Pro restarts."
                ),
                client_id=self.client_id,
            )
            raise PermanentDeliveryError("Studio refused the token request.")
        if monotonic() < self._refused_until:
            structlogger.warning(
                "http_event_broker.token.cooling_down",
                event_info=(
                    "Dropping a batch because Studio refused the credential "
                    "recently. The broker asks for a token again after the "
                    "cooldown."
                ),
                client_id=self.client_id,
                seconds_left=round(self._refused_until - monotonic(), 1),
            )
            raise PermanentDeliveryError("Studio refused the credential recently.")

    async def _request(self, session: aiohttp.ClientSession) -> Tuple[Text, float]:
        """Asks Studio for a token with the client credentials grant.

        Args:
            session: The broker's session, whose connection pool the request
                borrows. Its default headers are not sent.

        Returns:
            The token and the `monotonic()` time at which to renew it.
        """
        client_id = self._resolved("client_id", _expand_placeholder(self._client_id))
        client_secret = self._resolved(
            "client_secret", _expand_placeholder(self._client_secret)
        )
        token_url = self._resolved("token_url", _expand_placeholders(self.token_url))
        try:
            # `endpoint.headers` are meant for the ingestion endpoint, and
            # `token_url` may be on another host.
            async with aiohttp.ClientSession(
                connector=session.connector,
                connector_owner=False,
                timeout=session.timeout,
            ) as token_session:
                return await self._post(
                    token_session, token_url, client_id, client_secret
                )
        except asyncio.TimeoutError as error:
            structlogger.warning(
                "http_event_broker.token.timeout",
                event_info=(
                    "The token endpoint did not answer in time. The batch will "
                    "be sent again if attempts remain."
                ),
                client_id=self.client_id,
                timeout=session.timeout.total,
            )
            raise TransientDeliveryError(
                "The token endpoint did not answer in time."
            ) from error

    async def _post(
        self,
        session: aiohttp.ClientSession,
        token_url: Text,
        client_id: Text,
        client_secret: Text,
    ) -> Tuple[Text, float]:
        """Posts the client credentials grant and reads Studio's answer."""
        async with session.post(
            token_url,
            data={
                "grant_type": "client_credentials",
                "resource": STUDIO_TOKEN_RESOURCE,
            },
            auth=aiohttp.BasicAuth(
                quote(client_id, safe=""), quote(client_secret, safe="")
            ),
            headers={"User-Agent": _USER_AGENT},
            allow_redirects=False,
        ) as response:
            if (
                response.status == HTTPStatus.TOO_MANY_REQUESTS
                or response.status >= 500
            ):
                structlogger.warning(
                    "http_event_broker.token.unavailable",
                    event_info=(
                        "Studio did not issue a token. The batch will be sent "
                        "again if attempts remain."
                    ),
                    client_id=self.client_id,
                    status=response.status,
                )
                raise TransientDeliveryError(
                    f"The token endpoint answered {response.status}."
                )

            if response.status != HTTPStatus.OK:
                error, error_description = await _oauth_error(response)
                if (
                    response.status == HTTPStatus.BAD_REQUEST
                    and error == "invalid_request"
                ):
                    # Asking again would send the secret over plain http again.
                    self._refuse(
                        "http_event_broker.token.request_refused",
                        (
                            "Studio refused the token request itself, not the "
                            "credential. Studio refuses a request that reaches "
                            "it without TLS. Use an `https://` address in "
                            "`token_url`, or in `url` if `token_url` is not "
                            "set, and check the TLS setup in front of Studio. "
                            "Batches are dropped, and no token is requested "
                            "until Rasa Pro restarts."
                        ),
                        until_restart=True,
                        status=response.status,
                        error=error,
                        error_description=error_description,
                    )
                self._refuse(
                    "http_event_broker.token.refused",
                    (
                        "Studio did not issue a token for this credential. Check "
                        "`client_id` and `client_secret` against a Rasa Pro "
                        "credential in Studio. Batches are dropped until it "
                        "issues one."
                    ),
                    status=response.status,
                    error=error,
                    error_description=error_description,
                )

            try:
                body = await response.json(content_type=None)
            except ValueError:
                body = None

        return self._read_token(body)

    def _resolved(self, key: Text, resolved: Optional[Text]) -> Text:
        """Refuses a setting whose environment variable is not set."""
        if resolved is None:
            self._refuse(
                "http_event_broker.token.unresolved_variable",
                (
                    f"`{key}` names an environment variable that is not set, "
                    "so no token was requested. Batches are dropped until it "
                    "is set."
                ),
                key=key,
            )
        return resolved

    def _refuse(
        self,
        event: Text,
        event_info: Text,
        *,
        until_restart: bool = False,
        **context: Any,
    ) -> NoReturn:
        """Logs why there is no token and pauses or stops token requests."""
        if until_restart:
            self._refused_until = math.inf
        else:
            self._refused_until = monotonic() + _TOKEN_REFUSAL_COOLDOWN_IN_SECONDS
            context["cooldown_in_seconds"] = _TOKEN_REFUSAL_COOLDOWN_IN_SECONDS
        structlogger.error(
            event,
            event_info=event_info,
            client_id=self.client_id,
            **context,
        )
        raise PermanentDeliveryError("Studio did not issue a token.")

    def _read_token(self, body: Any) -> Tuple[Text, float]:
        """Reads the token and its renewal time from Studio's answer."""
        access_token = body.get("access_token") if isinstance(body, dict) else None
        if not isinstance(access_token, str) or not access_token:
            structlogger.warning(
                "http_event_broker.token.unreadable",
                event_info=(
                    "The token endpoint answered without a token. The batch "
                    "will be sent again if attempts remain."
                ),
                client_id=self.client_id,
            )
            raise TransientDeliveryError("The token endpoint answered without a token.")

        expires_in = body.get("expires_in")
        if (
            isinstance(expires_in, bool)
            or not isinstance(expires_in, (int, float))
            or not math.isfinite(expires_in)
            or expires_in <= 0
        ):
            expires_in = _DEFAULT_TOKEN_LIFETIME_IN_SECONDS
        renew_in = max(expires_in - _TOKEN_RENEWAL_MARGIN_IN_SECONDS, 0.0)
        return access_token, monotonic() + renew_in


def _studio_token(
    url: Text, endpoint: EndpointConfig, settings: Dict[Text, Any]
) -> Optional[_StudioToken]:
    """Takes the Studio credential out of the broker settings.

    Args:
        url: Studio's ingestion endpoint, whose origin serves the token.
        endpoint: The endpoint configuration, checked for other auth.
        settings: Remaining broker settings. The credential keys are removed.

    Returns:
        The token source, or `None` if no credential is configured.

    Raises:
        RasaException: If the credential is incomplete or competes with
            another way to authorize the batch requests.
    """
    client_id = settings.pop("client_id", None)
    client_secret = settings.pop("client_secret", None)
    token_url = settings.pop("token_url", None)

    if not client_id:
        if client_secret or token_url:
            raise RasaException(
                "`client_secret` and `token_url` need a `client_id`, the "
                "Rasa Pro credential created in Studio."
            )
        return None

    if not client_secret:
        raise RasaException("A `client_id` needs its `client_secret`.")

    parsed_url = urlparse(url)
    has_authorization_header = any(
        name.lower() == "authorization" for name in endpoint.headers
    )
    if (
        endpoint.basic_auth
        or endpoint.token
        or has_authorization_header
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        raise RasaException(
            "`client_id` sends a Studio token with each batch, so it cannot "
            "be combined with `basic_auth`, `token`, an `Authorization` "
            "header, or credentials in `url`. Remove one of them."
        )

    default_token_url = urlunparse(
        (parsed_url.scheme, parsed_url.netloc, _STUDIO_TOKEN_PATH, "", "", "")
    )
    return _StudioToken(
        str(client_id), str(client_secret), str(token_url or default_token_url)
    )


def _expand_placeholder(value: Text) -> Optional[Text]:
    """Expands a value that is one whole `${VAR}` placeholder.

    The loader keeps `client_id` and `client_secret` as raw text, so they are
    expanded here. Only a whole placeholder is expanded: a secret
    with a `$` inside is the secret itself, and `os.path.expandvars` would
    rewrite it when a matching variable happens to be set.

    Returns:
        The value unchanged if it is not a placeholder, the variable's value if
        it is, or `None` if the variable is not set.
    """
    placeholder = ENV_VAR_PLACEHOLDER.fullmatch(value)
    if placeholder is None:
        return value
    return os.environ.get(placeholder.group(1))


def _expand_placeholders(value: Text) -> Optional[Text]:
    """Expands every `${VAR}` placeholder in a value such as a URL.

    Returns:
        The expanded value, or `None` if any of its variables is not set.
    """
    names = ENV_VAR_PLACEHOLDER.findall(value)
    if any(name not in os.environ for name in names):
        return None
    return ENV_VAR_PLACEHOLDER.sub(lambda match: os.environ[match.group(1)], value)


async def _oauth_error(
    response: aiohttp.ClientResponse,
) -> Tuple[Optional[Text], Optional[Text]]:
    """Reads the OAuth `error` and `error_description`, without the rest."""
    try:
        body = json.loads(await _error_body(response) or "null")
    except ValueError:
        return None, None
    if not isinstance(body, dict):
        return None, None
    error, error_description = (
        value[:100] if isinstance(value, str) else None
        for value in (body.get("error"), body.get("error_description"))
    )
    return error, error_description


def _with_jitter(delay: float) -> float:
    """Spreads a retry delay out so senders do not all return at once.

    Keeps at least half the delay, so backing off still backs off.

    Args:
        delay: The nominal delay in seconds.

    Returns:
        A delay between half and all of `delay`.
    """
    return delay * random.uniform(0.5, 1.0)


#: Anything shaped like an absolute URL. Deliberately loose: a stray match
#: only loses its query, while a missed one can leak a credential.
_URL_IN_TEXT = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s'\"<>]+")


def _without_url_credentials(text: Text) -> Text:
    """Strips credentials from every URL an error message quotes.

    aiohttp's errors quote the request URL in full: `InvalidURL` echoes it,
    and response errors include the query, where a configured `token` is
    sent. The message is otherwise useful, so the URLs in it are cleaned
    rather than the whole message dropped.

    Args:
        text: An error message that may quote URLs.

    Returns:
        The message with each URL's userinfo, query and fragment removed.
    """
    return _URL_IN_TEXT.sub(lambda match: strip_url_credentials(match.group(0)), text)


async def _error_body(response: aiohttp.ClientResponse) -> Optional[Text]:
    """Reads a failed response's body, or `None` when it cannot be read."""
    try:
        return (await response.text())[:500] or None
    except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeDecodeError):
        return None


async def _log_error_detail(response: aiohttp.ClientResponse, request_id: Text) -> None:
    """Logs the body of a failed response at DEBUG.

    Only at DEBUG: Studio names the offending event when it refuses one, so
    the body can carry event content, which does not belong in logs at INFO
    and above.
    """
    try:
        detail = (await response.text())[:500]
    except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeDecodeError):
        return

    if detail:
        structlogger.debug(
            "http_event_broker.send.error_detail",
            request_id=request_id,
            detail=detail,
        )


def _non_negative(value: Any, name: Text) -> int:
    """Validates that a configured value is a whole number of zero or more."""
    number = as_number(value, name)
    if not isinstance(number, int) or number < 0:
        raise RasaException(
            f"`{name}` must be a whole number of zero or more, but got {value!r}."
        )

    return number
