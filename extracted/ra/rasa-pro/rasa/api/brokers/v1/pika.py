import asyncio
import json
import logging
import os
import ssl
from asyncio import AbstractEventLoop
from collections import deque
from functools import cached_property
from typing import Any, Deque, Dict, List, Optional, Set, Tuple, Union, cast
from urllib.parse import urlparse, urlunparse

import aio_pika
import structlog

import rasa.shared.core.events
import rasa.shared.utils.common
import rasa.shared.utils.io
from rasa.api.brokers.config_values import as_bool
from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings
from rasa.shared.constants import DOCS_URL_PIKA_EVENT_BROKER
from rasa.shared.exceptions import RasaException
from rasa.shared.utils.io import DEFAULT_ENCODING

logger = logging.getLogger(__name__)
structlogger = structlog.get_logger()

RABBITMQ_EXCHANGE = "rasa-exchange"
DEFAULT_QUEUE_NAME = "rasa_core_events"
DEFAULT_PORT = 5672
DEFAULT_CONNECTION_ATTEMPTS = 20
DEFAULT_RETRY_DELAY_IN_SECONDS = 5


def _redact_amqp_userinfo(value: str) -> str:
    """Return an AMQP URL without username or password.

    Plain hostnames and URLs without userinfo are unchanged. The connection
    still uses the original value.
    """
    parsed = urlparse(value)
    if not parsed.scheme or "@" not in parsed.netloc:
        return value
    return urlunparse(parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]))


def _redact_pika_secrets(
    message: str,
    *,
    host: str,
    username: str | None = None,
    password: str | None = None,
    connection_url: str | None = None,
) -> str:
    """Strip AMQP host userinfo and explicit credentials from log text."""
    redacted = message
    if connection_url:
        redacted = redacted.replace(connection_url, _redact_amqp_userinfo(host))
    redacted = redacted.replace(host, _redact_amqp_userinfo(host))
    if password:
        redacted = redacted.replace(password, "***")
    if username:
        redacted = redacted.replace(username, "***")
    return redacted


class PikaEventBroker(EventBroker):
    """Pika-based event broker for publishing messages to RabbitMQ."""

    def __init__(self) -> None:
        """Create an unconnected Pika event broker."""
        super().__init__()
        self._unpublished_events: Deque[Dict[str, Any]] = deque()
        self._background_tasks: Set[asyncio.Task] = set()
        self._connection: Optional[aio_pika.abc.AbstractRobustConnection] = None
        self._exchange: Optional[aio_pika.RobustExchange] = None

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure and open the RabbitMQ connection from Mantle settings."""
        params = dict(settings.params)
        host = params.pop("url", params.pop("host", None))
        if host is None:
            raise RasaException("Pika event broker requires 'url' in settings.params.")
        missing_credentials = [
            name for name in ("username", "password") if not params.get(name)
        ]
        if missing_credentials:
            missing = "', '".join(missing_credentials)
            raise RasaException(
                f"Pika event broker requires '{missing}' in settings.params."
            )
        self._configure(host=host, **params)
        await self._establish_connection()

    def publish(
        self, event: Dict[str, Any], headers: Optional[Dict[str, str]] = None
    ) -> None:
        """Publishes `event` to Pika queues.

        Args:
            event: Serialised event to be published.
            headers: Message headers to append to the published message. The headers
                can be retrieved in the consumer from the `headers` attribute of the
                message's `BasicProperties`.
        """
        # We need to save a reference to this background task to
        # make sure it doesn't disappear. See:
        # https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task
        task: asyncio.Task = self._loop.create_task(self._publish(event, headers))
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    def is_ready(self) -> bool:
        """Return `True` if a connection was established."""
        if self._connection is None:
            return False

        return not self._connection.is_closed

    async def close(self) -> None:
        """Closes connection to RabbitMQ."""
        if not self._connection:
            return

        # Entering the context manager does nothing. Exiting closes the channels and
        # the connection.
        async with self._connection:
            logger.debug("Closing RabbitMQ connection.")

    @cached_property
    def rasa_environment(self) -> Optional[str]:
        """Get value of the `RASA_ENVIRONMENT` environment variable."""
        return os.environ.get("RASA_ENVIRONMENT")

    def _configure(
        self,
        host: str,
        username: str,
        password: str,
        port: Union[int, str] = DEFAULT_PORT,
        queues: Union[List[str], Tuple[str, ...], str, None] = None,
        should_keep_unpublished_messages: bool = True,
        raise_on_failure: bool = False,
        event_loop: Optional[AbstractEventLoop] = None,
        connection_attempts: int = DEFAULT_CONNECTION_ATTEMPTS,
        retry_delay_in_seconds: float = DEFAULT_RETRY_DELAY_IN_SECONDS,
        exchange_name: str = RABBITMQ_EXCHANGE,
        **kwargs: Any,
    ) -> None:
        """Apply RabbitMQ configuration."""
        self.host = host
        self.username = username
        self.password = password

        try:
            self.port = int(port)
        except ValueError as e:
            raise RasaException("Port could not be converted to integer.") from e

        self.queues = self._get_queues_from_args(queues)
        self.raise_on_failure = raise_on_failure
        self._connection_attempts = connection_attempts
        self._retry_delay_in_seconds = retry_delay_in_seconds
        self.exchange_name = exchange_name

        # Unpublished messages which hopefully will be published later 🤞
        self._unpublished_events = deque()
        self.should_keep_unpublished_messages = should_keep_unpublished_messages

        self._loop = event_loop or asyncio.get_running_loop()
        self._background_tasks = set()

        self._connection = None
        self._exchange = None

        # PII related attributes
        # Strict, so a `${VAR}` placeholder that expands to "false" holds PII
        # back rather than reading as true.
        self.stream_pii = as_bool(kwargs.get("stream_pii", True), "stream_pii")
        self.anonymization_queues = kwargs.get("anonymization_queues", [])

    @staticmethod
    def _get_queues_from_args(
        queues_arg: Union[List[str], Tuple[str, ...], str, None],
    ) -> Union[List[str], Tuple[str, ...]]:
        """Get queues for this event broker.

        The preferred argument defining the RabbitMQ queues the `PikaEventBroker` should
        publish to is `queues` (as of Rasa Open Source version 1.8.2). This method
        can be removed in the future, and `self.queues` should just receive the value of
        the `queues` kwarg in the constructor.

        Args:
            queues_arg: Value of the supplied `queues` argument.

        Returns:
            Queues this event broker publishes to.

        Raises:
            `ValueError` if no valid `queues` argument was found.
        """
        if queues_arg and isinstance(queues_arg, (list, tuple)):
            return queues_arg

        if queues_arg and isinstance(queues_arg, str):
            logger.debug(
                f"Found a string value under the `queues` key of the Pika event broker "
                f"config. Please supply a list of queues under this key, even if it is "
                f"just a single one. See {DOCS_URL_PIKA_EVENT_BROKER}"
            )
            return [queues_arg]

        rasa.shared.utils.io.raise_warning(
            f"No `queues` argument provided. It is suggested to "
            f"explicitly specify a queue as described in "
            f"{DOCS_URL_PIKA_EVENT_BROKER}. "
            f"Using the default queue '{DEFAULT_QUEUE_NAME}' for now."
        )

        return [DEFAULT_QUEUE_NAME]

    async def _establish_connection(self) -> None:
        """Connects to RabbitMQ."""
        self._connection = await self._connect()
        self._connection.reconnect_callbacks.add(self._publish_unpublished_messages)
        logger.info(
            "RabbitMQ connection to "
            f"'{_redact_amqp_userinfo(self.host)}' was established."
        )

        channel = await self._connection.channel()
        logger.debug(
            f"RabbitMQ channel was opened. "
            f"Declaring fanout exchange '{self.exchange_name}'."
        )

        self._exchange = await self._set_up_exchange(channel)

    def _configure_url(self) -> Optional[str]:
        """Configures the URL to connect to RabbitMQ."""
        url = None

        if self.host.startswith("amqp"):
            parsed_host = urlparse(self.host)

            amqp_user = f"{self.username}:{self.password}"
            if amqp_user not in parsed_host.netloc:
                url = f"{parsed_host.scheme}://{amqp_user}@{parsed_host.netloc}"
            else:
                url = f"{parsed_host.scheme}://{parsed_host.netloc}"

            if str(self.port) not in url:
                url = f"{url}:{self.port}"

            if parsed_host.path:
                url = f"{url}{parsed_host.path}"

            if parsed_host.query:
                url = f"{url}?{parsed_host.query}"

        return url

    async def _connect(self) -> aio_pika.abc.AbstractRobustConnection:
        # The `url` parameter will take precedence over parameters like `login` or
        # `password`.
        url = self._configure_url()

        ssl_options = _create_rabbitmq_ssl_options(self.host)
        logger.info("Connecting to RabbitMQ ...")
        logged_host = _redact_amqp_userinfo(self.host)

        last_exception: Optional[Exception] = None
        for _ in range(self._connection_attempts):
            try:
                return await aio_pika.connect_robust(
                    url=url,
                    host=self.host,
                    port=self.port,
                    password=self.password,
                    login=self.username,
                    loop=self._loop,
                    ssl=ssl_options is not None,
                    ssl_options=ssl_options,
                )
            # All sorts of exception can happen until RabbitMQ is in a stable state
            except Exception as e:
                last_exception = e
                logger.debug(
                    f"Connecting to '{logged_host}' failed with error "
                    f"'{self._redact_error(e, connection_url=url)}'. Trying again."
                )
                await asyncio.sleep(self._retry_delay_in_seconds)

        last_exception = cast(Exception, last_exception)
        logger.error(
            f"Connecting to '{logged_host}' failed with error "
            f"'{self._redact_error(last_exception, connection_url=url)}'."
        )
        raise last_exception

    def _redact_error(
        self, error: BaseException, *, connection_url: str | None = None
    ) -> str:
        """Return exception text without AMQP credentials."""
        return _redact_pika_secrets(
            str(error),
            host=self.host,
            username=self.username,
            password=self.password,
            connection_url=connection_url,
        )

    def _publish_unpublished_messages(self, *_: Any, **__: Any) -> None:
        while self._unpublished_events:
            # Send unpublished messages
            message = self._unpublished_events.popleft()
            self.publish(message)
            logger.debug(
                f"Published message from queue of unpublished messages. "
                f"Remaining unpublished messages: {len(self._unpublished_events)}."
            )

    async def _set_up_exchange(
        self, channel: aio_pika.RobustChannel
    ) -> aio_pika.RobustExchange:
        exchange = await channel.declare_exchange(
            self.exchange_name, type=aio_pika.ExchangeType.FANOUT
        )

        await asyncio.gather(
            *[
                self._bind_queue(queue_name, channel, exchange)
                for queue_name in self.queues
            ]
        )

        return exchange

    @staticmethod
    async def _bind_queue(
        queue_name: str, channel: aio_pika.RobustChannel, exchange: aio_pika.Exchange
    ) -> None:
        queue = await channel.declare_queue(queue_name, durable=True)

        await queue.bind(exchange, "")

    async def _publish(
        self, event: Dict[str, Any], headers: Optional[Dict[str, str]] = None
    ) -> None:
        if self._exchange is None:
            return

        reduced_event = rasa.shared.core.events.remove_parse_data(event)

        try:
            await self._exchange.publish(self._message(event, headers), "")

            structlogger.debug(
                "pika.events.publish",
                event_info="Logging a reduced version of the Pika event",
                rabbitmq_exchange=RABBITMQ_EXCHANGE,
                host=_redact_amqp_userinfo(self.host),
                rasa_event=reduced_event,
            )
        except Exception as e:
            structlogger.error(
                "pika.events.publish.failed",
                event_info=(
                    f"Failed to publish Pika event. Error: {self._redact_error(e)}"
                ),
                host=_redact_amqp_userinfo(self.host),
            )
            if self.should_keep_unpublished_messages:
                self._unpublished_events.append(event)

            if self.raise_on_failure:
                await self.close()
                raise e

    def _message(
        self, event: Dict[str, Any], headers: Optional[Dict[str, str]]
    ) -> aio_pika.Message:
        body = json.dumps(event)
        return aio_pika.Message(
            bytes(body, DEFAULT_ENCODING),
            headers=headers,
            app_id=self.rasa_environment,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )


def _create_rabbitmq_ssl_options(
    rabbitmq_host: Optional[str] = None,
) -> Optional[Dict]:
    """Create RabbitMQ SSL options.

    Requires the following environment variables to be set:

        RABBITMQ_SSL_CLIENT_CERTIFICATE - path to the SSL client certificate (required)
        RABBITMQ_SSL_CLIENT_KEY - path to the SSL client key (required)

    Details on how to enable RabbitMQ TLS support can be found here:
    https://www.rabbitmq.com/ssl.html#enabling-tls

    Args:
        rabbitmq_host: RabbitMQ hostname.

    Returns:
        Optional SSL arguments for the RabbitMQ connection.
    """
    client_certificate_path = os.environ.get("RABBITMQ_SSL_CLIENT_CERTIFICATE")
    client_key_path = os.environ.get("RABBITMQ_SSL_CLIENT_KEY")

    if os.environ.get("RABBITMQ_SSL_CA_FILE"):
        rasa.shared.utils.io.raise_warning(
            "Specifying 'RABBITMQ_SSL_CA_FILE' via "
            "environment variables is no longer supported. Please specify this "
            "through the RabbitMQ URL parameter 'cacertfile' as described here: "
            "https://www.rabbitmq.com/uri-query-parameters.html "
        )

    if os.environ.get("RABBITMQ_SSL_KEY_PASSWORD"):
        rasa.shared.utils.io.raise_warning(
            "Specifying 'RABBITMQ_SSL_KEY_PASSWORD' via environment variables is no "
            "longer supported. Please use an unencrypted key file."
        )

    if client_certificate_path and client_key_path:
        logger.debug(
            "Configuring SSL context for RabbitMQ host "
            f"'{_redact_amqp_userinfo(rabbitmq_host or '')}'."
        )
        return {
            "certfile": client_certificate_path,
            "client_key_path": client_key_path,
            "cert_reqs": ssl.CERT_REQUIRED,
        }

    return None
