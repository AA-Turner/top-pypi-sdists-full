"""Runtime endpoint settings loaded from ``integrations.yml``.

Engine projects declare the event broker, the timer store, the tracker store,
the lock store, the secrets manager, the remote model server, and call
recordings in ``integrations.yml``. Legacy projects keep those blocks in
``endpoints.yml``.
For an engine project ``integrations.yml`` is authoritative for every key this
module owns: a key omitted here is unset even when an on-disk ``endpoints.yml``
still declares it, so the two files never merge silently. An unset timer store
is the in-memory manager, which is what the timer factory already builds when
its endpoint is missing. An unset tracker store is the in-memory tracker store,
which is what the tracker factory builds when its endpoint is missing or has
no type. An unset lock store is the in-memory lock store. An unset secrets
manager leaves the ``VAULT_*`` environment path unchanged. An unset model
server leaves agent loading to the local archive or remote storage.

The parsed settings are handed to the Mantle / CALM factories
(:func:`create_integration_event_broker` for Mantle brokers,
:meth:`rasa.core.brokers.broker.EventBroker.create` for CALM,
:func:`rasa.core.timer_managers.timer_manager.create_timer_manager`,
:func:`rasa.api.tracker._factory.create_tracker_store` for Mantle tracker
stores (CALM still uses
:meth:`rasa.core.tracker_stores.tracker_store.TrackerStore.create`),
:meth:`rasa.core.lock_store.LockStore.create`,
:func:`rasa.core.secrets_manager.factory.load_secret_manager`, and
:func:`rasa.core.agent.load_from_server`). The secrets manager is not a field
of :class:`~rasa.core.config.available_endpoints.AvailableEndpoints`.
``init_managers`` registers it from the parsed endpoint.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Union

import structlog
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from rasa.api.brokers.config_values import as_bool, positive_int, positive_number
from rasa.core.config.available_endpoints import AvailableEndpoints, RecordingConfig
from rasa.mantle.config.integrations_file import integrations_yaml_path
from rasa.mantle.config.sections import read_integrations_section_node
from rasa.nlu.utils import is_url
from rasa.shared.exceptions import RasaException
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE
from rasa.shared.utils.yaml import construct_yaml_node
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.get_logger()

_ENV_PLACEHOLDER_PATTERN = re.compile(r"\$\{[^}]+\}")

EVENT_BROKER_KEY = "event_broker"
TIMER_STORE_KEY = "timer_store"
TRACKER_STORE_KEY = "tracker_store"
LOCK_STORE_KEY = "lock_store"
SECRETS_MANAGER_KEY = "secrets_manager"
SECRETS_MANAGER_TYPE_VAULT = "vault"
RASA_MODEL_SERVER_KEY = "rasa_model_server"
RECORDINGS_KEY = "recordings"
MODEL_ENDPOINT_ATTRIBUTE = "model"
TYPE_KEY = "type"

TIMER_STORE_TYPE_IN_MEMORY = "in_memory"
TIMER_STORE_TYPE_REDIS = "redis"
BUILTIN_TIMER_STORE_TYPES = (
    TIMER_STORE_TYPE_IN_MEMORY,
    TIMER_STORE_TYPE_REDIS,
)

TRACKER_STORE_TYPE_IN_MEMORY = "in_memory"
TRACKER_STORE_TYPE_REDIS = "redis"
TRACKER_STORE_TYPE_MONGOD = "mongod"
TRACKER_STORE_TYPE_SQL = "sql"
TRACKER_STORE_TYPE_DYNAMO = "dynamo"
BUILTIN_TRACKER_STORE_TYPES = (
    TRACKER_STORE_TYPE_REDIS,
    TRACKER_STORE_TYPE_MONGOD,
    TRACKER_STORE_TYPE_SQL,
    TRACKER_STORE_TYPE_DYNAMO,
)
_TRACKER_STORE_CREDENTIAL_FIELDS = ("username", "password")

LOCK_STORE_TYPE_IN_MEMORY = "in_memory"
LOCK_STORE_TYPE_REDIS = "redis"
LOCK_STORE_TYPE_CONCURRENT_REDIS = "concurrent_redis"
LOCK_STORE_TYPE_ATOMIC_REDIS = "atomic_redis"
BUILTIN_LOCK_STORE_TYPES = (
    LOCK_STORE_TYPE_IN_MEMORY,
    LOCK_STORE_TYPE_REDIS,
    LOCK_STORE_TYPE_CONCURRENT_REDIS,
    LOCK_STORE_TYPE_ATOMIC_REDIS,
)
_REDIS_LOCK_STORE_TYPES = (
    LOCK_STORE_TYPE_REDIS,
    LOCK_STORE_TYPE_CONCURRENT_REDIS,
    LOCK_STORE_TYPE_ATOMIC_REDIS,
)

EVENT_BROKER_TYPE_PIKA = "pika"
EVENT_BROKER_TYPE_SQL = "sql"
EVENT_BROKER_TYPE_FILE = "file"
EVENT_BROKER_TYPE_KAFKA = "kafka"
EVENT_BROKER_TYPE_CONCURRENT_KAFKA = "concurrent_kafka"
EVENT_BROKER_TYPE_HTTP = "http"

BUILTIN_EVENT_BROKER_TYPES = (
    EVENT_BROKER_TYPE_PIKA,
    EVENT_BROKER_TYPE_SQL,
    EVENT_BROKER_TYPE_FILE,
    EVENT_BROKER_TYPE_KAFKA,
    EVENT_BROKER_TYPE_CONCURRENT_KAFKA,
    EVENT_BROKER_TYPE_HTTP,
)
_EVENT_BROKER_TYPES_REQUIRING_URL = (
    EVENT_BROKER_TYPE_PIKA,
    EVENT_BROKER_TYPE_KAFKA,
    EVENT_BROKER_TYPE_CONCURRENT_KAFKA,
    EVENT_BROKER_TYPE_HTTP,
)
_EVENT_BROKER_TYPES_ALLOWING_URL_LIST = (
    EVENT_BROKER_TYPE_KAFKA,
    EVENT_BROKER_TYPE_CONCURRENT_KAFKA,
)
# The same parsers the HTTP broker applies at startup, so train and startup
# agree on which values are valid.
_HTTP_ANONYMIZATION_SETTING_PARSERS: Dict[str, Callable[[Any, str], Any]] = {
    "anonymization_max_pending_saves": positive_int,
    "anonymization_timeout_in_seconds": positive_number,
}
_PII_SETTING_PARSERS: Dict[str, Callable[[Any, str], Any]] = {
    **_HTTP_ANONYMIZATION_SETTING_PARSERS,
    "stream_pii": as_bool,
}

# A number, or an unexpanded ``${VAR}`` string. Train reads the file before
# expansion; startup expands placeholders and then sees the concrete value.
_ConfigNumber = Union[int, float, str]
# A string too, so a `${VAR}` placeholder survives until it is expanded.
_ConfigFlag = Union[bool, str]


def _is_custom_module_path(type_name: str) -> bool:
    """Test whether ``type_name`` names a ``module.Class`` rather than a builtin."""
    module_path, separator, class_name = type_name.rpartition(".")
    return bool(separator) and bool(module_path) and bool(class_name)


def _import_custom_class(type_name: str, expected_base: type, *, kind: str) -> type:
    """Import ``type_name`` and require it to be a subclass of ``expected_base``.

    Train-time validation uses this so a typo fails before startup. The event
    broker factory otherwise swallows import errors and runs with no broker;
    the timer store factory raises. Checking here keeps both keys aligned.
    """
    # Imported lazily: validation only needs these when a custom path is set.
    from rasa.shared.utils.common import class_from_module_path

    try:
        klass = class_from_module_path(type_name)
    except (ImportError, AttributeError, RasaException) as error:
        raise ValueError(
            f"Could not import {kind} class '{type_name}': {error}"
        ) from error
    if not isinstance(klass, type) or not issubclass(klass, expected_base):
        raise ValueError(
            f"'{type_name}' must be a subclass of '{expected_base.__name__}'."
        )
    return klass


def _import_custom_event_broker_class(type_name: str) -> type:
    from rasa.api.brokers._factory import resolve_event_broker_class

    try:
        return resolve_event_broker_class(type_name)
    except RasaException as error:
        raise ValueError(
            f"Could not import event broker class '{type_name}': {error}"
        ) from error


def _import_custom_timer_store_class(type_name: str) -> type:
    from rasa.api.timers.v1 import SessionTimerStore
    from rasa.core.timer_stores.timer_store import (
        SessionTimerStore as CalmSessionTimerStore,
    )

    klass = _import_custom_class(type_name, SessionTimerStore, kind="timer store")
    if issubclass(klass, CalmSessionTimerStore):
        raise ValueError(
            f"'{type_name}' uses the CALM rasa.core.timer_stores.SessionTimerStore "
            "contract, whose constructor settings cannot be applied by Mantle. "
            "Subclass rasa.api.timers.v1.SessionTimerStore and implement connect."
        )
    return klass


class EventBrokerSettings(BaseModel):
    """The ``event_broker:`` section of ``integrations.yml``.

    ``type`` selects one of the builtin brokers or a dotted import path to a
    custom :class:`~rasa.api.brokers.v1.EventBroker`; omitting it picks the
    Pika (RabbitMQ) broker, the same default ``endpoints.yml`` applies.
    Omitting the whole ``event_broker:`` section means no broker. The fields
    below are the keys authors set. Further broker keys still pass through via
    ``extra="allow"``. Pika requires ``url``, ``username``, and ``password``
    (credentials in an ``amqp://`` URL are not enough). Do not set ``host`` for
    Pika or SQL: both pass ``url`` as the connection host, so a YAML ``host``
    key raises at construction. Kafka and concurrent Kafka accept ``url`` as a
    string or a list of bootstrap ``url[:port]`` strings.
    HTTP requires ``url``, Studio's ingestion endpoint, and carries events
    from Mantle models only.
    """

    model_config = ConfigDict(frozen=True, extra="allow", hide_input_in_errors=True)

    type: Optional[str] = Field(
        default=None,
        description=(
            "pika (the default), sql, file, kafka, concurrent_kafka, http, "
            "or a custom EventBroker import path. kafka and concurrent_kafka "
            "both select the non-blocking Kafka broker."
        ),
    )
    url: Optional[Union[str, List[str]]] = Field(
        default=None,
        description=(
            "Broker address. Required for pika, kafka, concurrent_kafka and "
            "http, whose url is Studio's ingestion endpoint. "
            "Kafka accepts a list of url[:port] bootstrap servers. For sql "
            "this is the database host."
        ),
    )
    username: Optional[str] = Field(
        default=None, description="Username. Required for pika."
    )
    password: Optional[str] = Field(
        default=None, description="Password. Required for pika."
    )
    queues: Optional[Union[str, List[str]]] = Field(
        default=None, description="Pika queues to declare and publish to."
    )
    topic: Optional[str] = Field(
        default=None, description="Kafka topic. Defaults to rasa-events."
    )
    spans_topic: Optional[str] = Field(
        default=None,
        description=(
            "Topic that engine spans for Studio are published to. For type "
            "kafka and concurrent_kafka. Defaults to <topic>_spans."
        ),
    )
    export_spans: Optional[bool] = Field(
        default=None,
        description=(
            "Whether engine spans are published to spans_topic. For type kafka "
            "and concurrent_kafka. Defaults to true."
        ),
    )
    capture_content: Optional[bool] = Field(
        default=None,
        description=(
            "Whether published spans carry prompts, model responses, and tool "
            "arguments and results. For type kafka and concurrent_kafka. "
            "Defaults to true. stream_pii: false turns content off regardless."
        ),
    )
    path: Optional[str] = Field(default=None, description="File path for type file.")
    dialect: Optional[str] = Field(
        default=None, description="SQL dialect for type sql. Defaults to sqlite."
    )
    port: Optional[_ConfigNumber] = Field(
        default=None, description="Port. A ${VAR} placeholder is allowed."
    )
    db: Optional[str] = Field(default=None, description="Database name for type sql.")
    timeout: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Seconds to wait for a single request before giving up on it. "
            "For type http."
        ),
    )
    retries: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Attempts after the first before a batch is dropped. For type http."
        ),
    )
    retry_delay_in_seconds: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Delay before the first retry; it doubles on each further "
            "attempt. For type http."
        ),
    )
    max_retry_delay_in_seconds: Optional[_ConfigNumber] = Field(
        default=None,
        description="Ceiling for the doubling retry delay. For type http.",
    )
    max_in_flight_requests: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Requests allowed in flight before further batches are dropped. "
            "For type http."
        ),
    )
    stream_pii: Optional[_ConfigFlag] = Field(
        default=None,
        description=(
            "Whether events are sent with PII. Defaults to true. With false, "
            "type http sends each save anonymized instead, and kafka and pika "
            "send anonymized events to their anonymization topics or queues "
            "only."
        ),
    )
    anonymization_max_pending_saves: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Saves that may wait to be anonymized before new ones are dropped, "
            "never sent raw. For type http with stream_pii: false. "
            "Defaults to 200."
        ),
    )
    anonymization_timeout_in_seconds: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Seconds one save may take to anonymize before it is dropped, "
            "never sent raw. For type http with stream_pii: false. "
            "Defaults to 5."
        ),
    )
    client_id: Optional[str] = Field(
        default=None,
        description=(
            "Client ID of a Rasa Pro credential created in Studio. The broker "
            "uses it to request a token for each batch. For type http."
        ),
    )
    client_secret: Optional[str] = Field(
        default=None,
        description=(
            "Client secret of the Studio credential. Use a ${VAR} placeholder. "
            "Required with client_id. For type http."
        ),
    )
    token_url: Optional[str] = Field(
        default=None,
        description=(
            "Token endpoint for client_id. Defaults to the url origin plus "
            "/api/auth/oauth2/token. For type http."
        ),
    )

    @model_validator(mode="after")
    def _check_type_and_required_keys(self) -> EventBrokerSettings:
        broker_type = self.effective_type
        if broker_type not in BUILTIN_EVENT_BROKER_TYPES and not _is_custom_module_path(
            broker_type
        ):
            supported = ", ".join(f"'{name}'" for name in BUILTIN_EVENT_BROKER_TYPES)
            raise ValueError(
                f"'type' must be one of {supported}, or the import path of a "
                f"custom EventBroker class, got '{self.type}'."
            )
        if broker_type not in BUILTIN_EVENT_BROKER_TYPES and _is_custom_module_path(
            broker_type
        ):
            _import_custom_event_broker_class(broker_type)
        if broker_type in _EVENT_BROKER_TYPES_REQUIRING_URL and not self.url:
            raise ValueError(
                f"'url' is required for an event broker of type '{broker_type}'."
            )
        if self.url is not None:
            if broker_type in _EVENT_BROKER_TYPES_ALLOWING_URL_LIST:
                if isinstance(self.url, list) and any(not item for item in self.url):
                    raise ValueError(
                        f"'url' must be a non-empty string or a non-empty list "
                        f"of non-empty strings for an event broker of type "
                        f"'{broker_type}'."
                    )
            elif not isinstance(self.url, str):
                raise ValueError(
                    f"'url' must be a string for an event broker of type "
                    f"'{broker_type}'."
                )

        extras = self.__pydantic_extra__ or {}
        if broker_type == EVENT_BROKER_TYPE_PIKA:
            if "host" in extras:
                raise ValueError(
                    "Use 'url' for the Pika event broker host; do not set 'host'."
                )
            if not self.username:
                raise ValueError(
                    "'username' is required for an event broker of type 'pika'."
                )
            if not self.password:
                raise ValueError(
                    "'password' is required for an event broker of type 'pika'."
                )
        if broker_type == EVENT_BROKER_TYPE_SQL and "host" in extras:
            raise ValueError(
                "Use 'url' for the SQL event broker database host; 'host' "
                "cannot be set because the broker already receives that from "
                "'url'."
            )
        self._check_anonymization_settings_apply(broker_type)
        return self

    @field_validator(*_PII_SETTING_PARSERS, mode="before")
    @classmethod
    def _check_pii_setting_value(cls, value: Any, info: ValidationInfo) -> Any:
        """Check a PII setting as written, before pydantic converts it.

        Runs the parser the broker uses at startup, so train and startup agree.
        Checking afterwards would be too late: pydantic would already have
        turned `true` into `1` and `0` into `False`, both of which the broker
        refuses. Values given as `${VAR}` are left for startup, which checks
        them once they are expanded. An empty value is refused: it would be
        dropped before the broker sees it, so `stream_pii:` left empty would
        fall back to `true` and stream PII. The default is not validated.

        Returns:
            The value unchanged.

        Raises:
            ValueError: If the value is malformed or out of range.
        """
        if isinstance(value, str) and _ENV_PLACEHOLDER_PATTERN.search(value):
            return value
        # Always set for a field validator; typed `Optional` for mypy only.
        name = info.field_name or ""
        try:
            _PII_SETTING_PARSERS[name](value, name)
        except RasaException as error:
            raise ValueError(str(error)) from error
        return value

    def _check_anonymization_settings_apply(self, broker_type: str) -> None:
        """Refuse the anonymization settings on another builtin broker.

        That broker would ignore them, so a user could believe they limit
        something. A custom broker may subclass the HTTP one, so it is left
        to decide.

        Raises:
            ValueError: If an anonymization setting is set on another
                builtin broker.
        """
        configured = [
            name
            for name in _HTTP_ANONYMIZATION_SETTING_PARSERS
            if getattr(self, name) is not None
        ]
        if (
            configured
            and broker_type in BUILTIN_EVENT_BROKER_TYPES
            and broker_type != EVENT_BROKER_TYPE_HTTP
        ):
            names = ", ".join(f"'{name}'" for name in configured)
            verb = "applies" if len(configured) == 1 else "apply"
            raise ValueError(
                f"{names} only {verb} to an event broker of type "
                f"'{EVENT_BROKER_TYPE_HTTP}', not '{broker_type}'. Remove them."
            )

    @property
    def effective_type(self) -> str:
        """Return the broker type the factory will dispatch on."""
        if self.type is None:
            return EVENT_BROKER_TYPE_PIKA
        if self.type.lower() in BUILTIN_EVENT_BROKER_TYPES:
            return self.type.lower()
        return self.type

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the ``EndpointConfig`` CALM ``EventBroker.create`` expects."""
        return EndpointConfig.from_dict(self.model_dump(exclude_none=True))


def parse_event_broker(raw_event_broker: Mapping[str, Any]) -> EventBrokerSettings:
    """Validate a raw ``event_broker:`` mapping from ``integrations.yml``.

    Args:
        raw_event_broker: The ``event_broker:`` mapping as read from
            integrations.yml.

    Returns:
        Validated event broker settings.

    Raises:
        RasaException: If ``type`` is neither a builtin broker nor an import
            path, a required key for that type is missing, or a PII setting
            is malformed, out of range, or not supported by that type.
    """
    try:
        return EventBrokerSettings.model_validate(dict(raw_event_broker))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{EVENT_BROKER_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_event_broker(
    project_root: str | Path,
) -> Optional[EventBrokerSettings]:
    """Load the event broker from a project's ``integrations.yml``.

    Environment variables are expanded in the ``event_broker:`` block only, so
    an unset variable in another section does not stop the broker from loading.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare an ``event_broker:`` block.

    Raises:
        RasaException: If ``event_broker:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, EVENT_BROKER_KEY)
    if section is None:
        return None

    raw_event_broker = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_event_broker(raw_event_broker)
    structlogger.debug(
        "mantle.runtime_endpoints.event_broker_loaded_from_integration",
        broker_type=settings.effective_type,
    )
    return settings


async def create_integration_event_broker(
    project_root: str | Path,
) -> Any:
    """Build the event broker for a Mantle project from ``integrations.yml``.

    Returns ``None`` when the file omits ``event_broker:``, matching the
    “no broker” product rule.
    """
    settings = load_integration_event_broker(project_root)
    if settings is None:
        return None

    from rasa.api.brokers._factory import create_event_broker
    from rasa.api.brokers.v1.types import EventBrokerSettings as ApiEventBrokerSettings

    params = settings.model_dump(exclude={"type"}, exclude_none=True)
    return await create_event_broker(
        settings.effective_type,
        ApiEventBrokerSettings(params=params),
    )


class TimerStoreSettings(BaseModel):
    """The ``timer_store:`` section of ``integrations.yml``.

    ``type`` selects ``in_memory`` (the default when it is omitted), ``redis``,
    or a dotted import path to a custom
    :class:`~rasa.api.timers.v1.SessionTimerStore`. Redis settings are checked
    with
    :class:`~rasa.api.timers.v1.RedisSessionTimerStoreConfig`, which reads
    ``host`` and ``port`` (``url`` is its deprecated alias for ``host``). The
    fields below are the keys authors set. Further keys still pass through via
    ``extra="allow"``.
    """

    model_config = ConfigDict(frozen=True, extra="allow", hide_input_in_errors=True)

    type: Optional[str] = Field(
        default=None,
        description=(
            "in_memory (the default), redis, or a custom SessionTimerStore "
            "import path."
        ),
    )
    host: Optional[str] = Field(
        default=None, description="Redis host. Defaults to localhost."
    )
    url: Optional[str] = Field(default=None, description="Deprecated alias for host.")
    port: Optional[_ConfigNumber] = Field(
        default=None,
        description="Redis port. Defaults to 6379. A ${VAR} placeholder is allowed.",
    )
    db: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Redis database number. Defaults to 2. A ${VAR} placeholder is allowed."
        ),
    )
    username: Optional[str] = Field(default=None, description="Redis username.")
    password: Optional[str] = Field(default=None, description="Redis password.")
    key_prefix: Optional[str] = Field(
        default=None, description="Alphanumeric prefix for timer keys."
    )
    poll_interval: Optional[_ConfigNumber] = Field(
        default=None, description="Seconds between checks for expired timers."
    )
    socket_timeout: Optional[_ConfigNumber] = Field(
        default=None, description="Seconds before a Redis command times out."
    )
    use_ssl: Optional[bool] = Field(
        default=None, description="Use TLS for the Redis connection."
    )
    ssl_certfile: Optional[str] = Field(
        default=None, description="Path to the TLS certificate file."
    )
    ssl_keyfile: Optional[str] = Field(
        default=None, description="Path to the TLS private key file."
    )
    ssl_ca_certs: Optional[str] = Field(
        default=None, description="Path to the TLS CA bundle."
    )
    deployment_mode: Optional[str] = Field(
        default=None, description="standard, cluster, or sentinel."
    )
    endpoints: Optional[List[str]] = Field(
        default=None,
        description="host:port list for cluster or sentinel mode.",
    )
    sentinel_service: Optional[str] = Field(
        default=None, description="Sentinel service name."
    )

    @model_validator(mode="after")
    def _check_type(self) -> TimerStoreSettings:
        store_type = self.type if self.type is not None else TIMER_STORE_TYPE_IN_MEMORY
        if store_type == TIMER_STORE_TYPE_REDIS:
            _validate_redis_timer_store(self.model_dump(exclude_none=True))
            return self
        if store_type == TIMER_STORE_TYPE_IN_MEMORY:
            return self
        if _is_custom_module_path(store_type):
            _import_custom_timer_store_class(store_type)
            return self
        supported = ", ".join(f"'{name}'" for name in BUILTIN_TIMER_STORE_TYPES)
        raise ValueError(
            f"'type' must be one of {supported}, or the import path of a "
            f"custom SessionTimerStore class, got '{self.type}'."
        )

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the ``EndpointConfig`` ``create_timer_manager`` expects."""
        return EndpointConfig.from_dict(self.model_dump(exclude_none=True))


def parse_timer_store(raw_timer_store: Mapping[str, Any]) -> TimerStoreSettings:
    """Validate a raw ``timer_store:`` mapping from ``integrations.yml``.

    Args:
        raw_timer_store: The ``timer_store:`` mapping as read from
            integrations.yml.

    Returns:
        Validated timer store settings.

    Raises:
        RasaException: If ``type`` is neither a builtin store nor an import
            path, or the Redis settings fail
            :class:`~rasa.api.timers.v1.RedisSessionTimerStoreConfig`.
    """
    try:
        return TimerStoreSettings.model_validate(dict(raw_timer_store))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{TIMER_STORE_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_timer_store(
    project_root: str | Path,
) -> Optional[TimerStoreSettings]:
    """Load the timer store from a project's ``integrations.yml``.

    Environment variables are expanded in the ``timer_store:`` block only, so
    an unset variable in another section does not stop the store from loading.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``timer_store:`` block. ``None`` keeps the in-memory timer
        manager.

    Raises:
        RasaException: If ``timer_store:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, TIMER_STORE_KEY)
    if section is None:
        return None

    raw_timer_store = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_timer_store(raw_timer_store)
    structlogger.debug(
        "mantle.runtime_endpoints.timer_store_loaded_from_integration",
        store_type=settings.type or TIMER_STORE_TYPE_IN_MEMORY,
    )
    return settings


def create_integration_timer_manager(
    project_root: str | Path,
    callback: Any = None,
) -> Any:
    """Build the timer manager for a Mantle project from ``integrations.yml``."""
    from rasa.api.timers._factory import create_timer_store
    from rasa.api.timers.v1.types import TimerStoreSettings as ApiTimerStoreSettings
    from rasa.core.timer_managers.in_memory_timer_manager import (
        InMemorySessionTimerManager,
    )
    from rasa.core.timer_managers.persistent_timer_manager import (
        PersistentSessionTimerManager,
    )
    from rasa.core.timer_managers.redis_timer_manager import RedisSessionTimerManager
    from rasa.core.timer_managers.timer_manager import DEFAULT_POLL_INTERVAL_SECONDS

    settings = load_integration_timer_store(project_root)
    if settings is None:
        return InMemorySessionTimerManager()

    store_type = (
        settings.type if settings.type is not None else TIMER_STORE_TYPE_IN_MEMORY
    )
    params = settings.model_dump(exclude={"type"}, exclude_none=True)
    store = create_timer_store(store_type, ApiTimerStoreSettings(params=params))

    if store_type == TIMER_STORE_TYPE_REDIS:
        poll_interval = (
            float(settings.poll_interval)
            if settings.poll_interval is not None
            else DEFAULT_POLL_INTERVAL_SECONDS
        )
        redis_manager = RedisSessionTimerManager(store, poll_interval)
        if callback is not None:
            redis_manager.set_callback(callback)
        return redis_manager

    if store_type != TIMER_STORE_TYPE_IN_MEMORY:
        poll_interval = (
            float(settings.poll_interval)
            if settings.poll_interval is not None
            else DEFAULT_POLL_INTERVAL_SECONDS
        )
        persistent_manager = PersistentSessionTimerManager(
            store,
            poll_interval,
            allow_in_memory_fallback=False,
        )
        if callback is not None:
            persistent_manager.set_callback(callback)
        return persistent_manager

    return InMemorySessionTimerManager(store)


class SecretReference(BaseModel):
    """A ``{source: secrets_manager.vault, secret_key: ...}`` credential."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str = Field(
        description="secrets_manager.<manager>, for example secrets_manager.vault."
    )
    secret_key: str = Field(description="Key of the secret in the manager.")

    @model_validator(mode="after")
    def _source_names_a_secrets_manager(self) -> SecretReference:
        if not _is_secret_location(self.model_dump()):
            raise ValueError(
                "must use source 'secrets_manager.<name>' and a non-empty secret_key."
            )
        return self


class TrackerStoreSettings(BaseModel):
    """The ``tracker_store:`` section of ``integrations.yml``.

    ``type`` selects ``in_memory`` (the default when it is omitted), ``redis``,
    ``mongod``, ``sql``, ``dynamo``, or a dotted import path to a custom
    :class:`~rasa.api.tracker.v1.BaseTrackerStore`. ``in_memory`` is stored
    without a type so the factory takes its missing-type branch instead of the
    custom-module fallback. The fields below are the keys authors set. Further
    store keys still pass through via ``extra="allow"``. ``username`` and
    ``password`` may be strings or a secrets-manager mapping (``source`` plus
    ``secret_key``).
    """

    model_config = ConfigDict(frozen=True, extra="allow", hide_input_in_errors=True)

    type: Optional[str] = Field(
        default=None,
        description=(
            "in_memory (the default), redis, mongod, sql, dynamo, or a custom "
            "BaseTrackerStore import path."
        ),
    )
    url: Optional[str] = Field(
        default=None,
        description="Store address. For sql and mongod this is the host.",
    )
    host: Optional[str] = Field(
        default=None, description="Redis host. Defaults to localhost."
    )
    dialect: Optional[str] = Field(
        default=None, description="SQL dialect. Defaults to sqlite."
    )
    port: Optional[_ConfigNumber] = Field(
        default=None, description="Port. A ${VAR} placeholder is allowed."
    )
    db: Optional[Union[str, int]] = Field(
        default=None,
        description="Database name, or the Redis database number.",
    )
    username: Optional[Union[str, SecretReference]] = Field(
        default=None,
        description="Database user, or a secrets_manager source and secret_key.",
    )
    password: Optional[Union[str, SecretReference]] = Field(
        default=None,
        description="Database password, or a secrets_manager source and secret_key.",
    )
    login_db: Optional[str] = Field(
        default=None, description="Database to connect to before creating db."
    )
    collection: Optional[str] = Field(
        default=None, description="Mongo collection name."
    )
    auth_source: Optional[str] = Field(
        default=None, description="Mongo authentication database."
    )
    region: Optional[str] = Field(default=None, description="DynamoDB region.")
    table_name: Optional[str] = Field(default=None, description="DynamoDB table name.")
    key_prefix: Optional[str] = Field(
        default=None, description="Prefix for Redis tracker keys."
    )

    @model_validator(mode="after")
    def _check_type_and_credentials(self) -> TrackerStoreSettings:
        store_type = self.type
        if store_type is None or store_type.lower() == TRACKER_STORE_TYPE_IN_MEMORY:
            self._check_credential_fields()
            return self
        if store_type.lower() in BUILTIN_TRACKER_STORE_TYPES:
            self._check_credential_fields()
            return self
        if _is_custom_module_path(store_type):
            _import_custom_tracker_store_class(store_type)
            self._check_credential_fields()
            return self
        supported = ", ".join(
            f"'{name}'"
            for name in (TRACKER_STORE_TYPE_IN_MEMORY, *BUILTIN_TRACKER_STORE_TYPES)
        )
        raise ValueError(
            f"'type' must be one of {supported}, or the import path of a "
            f"custom BaseTrackerStore class, got '{self.type}'."
        )

    def _check_credential_fields(self) -> None:
        extras = self.__pydantic_extra__ or {}
        for field_name in _TRACKER_STORE_CREDENTIAL_FIELDS:
            if field_name in extras:
                _require_string_or_secret_location(field_name, extras[field_name])

    def _normalized_type(self) -> Optional[str]:
        if self.type is None or self.type.lower() == TRACKER_STORE_TYPE_IN_MEMORY:
            return None
        if self.type.lower() in BUILTIN_TRACKER_STORE_TYPES:
            return self.type.lower()
        return self.type

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the ``EndpointConfig`` the CALM tracker factory expects.

        ``in_memory`` is omitted so the factory does not treat it as a module
        path. Builtin type names are lower-cased; a custom path is kept as
        written so the import still resolves.
        """
        payload = self.model_dump(exclude_none=True)
        if self.type is None or self.type.lower() == TRACKER_STORE_TYPE_IN_MEMORY:
            payload.pop(TYPE_KEY, None)
        elif self.type.lower() in BUILTIN_TRACKER_STORE_TYPES:
            payload[TYPE_KEY] = self.type.lower()
        return EndpointConfig.from_dict(payload)


def parse_tracker_store(raw_tracker_store: Mapping[str, Any]) -> TrackerStoreSettings:
    """Validate a raw ``tracker_store:`` mapping from ``integrations.yml``.

    Args:
        raw_tracker_store: The ``tracker_store:`` mapping as read from
            integrations.yml.

    Returns:
        Validated tracker store settings.

    Raises:
        RasaException: If ``type`` is neither a builtin store nor an import
            path, a custom path cannot be imported, or ``username`` /
            ``password`` is neither a string nor a secrets-manager mapping.
    """
    try:
        return TrackerStoreSettings.model_validate(dict(raw_tracker_store))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{TRACKER_STORE_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_tracker_store(
    project_root: str | Path,
) -> Optional[TrackerStoreSettings]:
    """Load the tracker store from a project's ``integrations.yml``.

    Environment variables are expanded in the ``tracker_store:`` block only, so
    an unset variable in another section does not stop the store from loading.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``tracker_store:`` block. ``None`` keeps the in-memory tracker
        store.

    Raises:
        RasaException: If ``tracker_store:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, TRACKER_STORE_KEY)
    if section is None:
        return None

    raw_tracker_store = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_tracker_store(raw_tracker_store)
    structlogger.debug(
        "mantle.runtime_endpoints.tracker_store_loaded_from_integration",
        store_type=settings.type or TRACKER_STORE_TYPE_IN_MEMORY,
    )
    return settings


def _import_custom_tracker_store_class(type_name: str) -> type:
    from rasa.api.tracker._factory import resolve_tracker_store_class

    try:
        return resolve_tracker_store_class(type_name)
    except RasaException as error:
        raise ValueError(
            f"Could not import tracker store class '{type_name}': {error}"
        ) from error


def create_integration_tracker_store(
    project_root: str | Path,
    event_broker: Any = None,
) -> Any:
    """Build the tracker store for a Mantle project from ``integrations.yml``.

    Redis, Mongo, SQL, Dynamo and custom stores are wrapped so a failed call
    refreshes credentials, reconnects the store and retries. An in-memory
    store, built-in or a subclass of it, has no connection and is returned as
    it is. Connection failures while opening a store are reported as
    ``ConnectionException``. The CALM ``TrackerStore.create`` path is
    unchanged.
    """
    from rasa.api.tracker._factory import create_tracker_store
    from rasa.api.tracker.v1.in_memory import InMemoryTrackerStore
    from rasa.api.tracker.v1.types import (
        TrackerStoreSettings as ApiTrackerStoreSettings,
    )
    from rasa.core.secrets_manager.secret_manager import EndpointResolver
    from rasa.mantle.config._tracker_auth_retry import CredentialRetryTrackerStore

    settings = load_integration_tracker_store(project_root)
    if settings is None:
        return _open_tracker_store(
            create_tracker_store, None, event_broker=event_broker
        )

    # Keep the unresolved endpoint (with secrets-manager mappings) for reconnect
    # so later retries can fetch rotated credentials. Resolve only for the first
    # connect so Redis / Mongo / SQL / Dynamo do not see a mapping as the password.
    raw_endpoint_config = settings.as_endpoint_config()
    endpoint_config = EndpointResolver.update_config(raw_endpoint_config)
    params = dict(endpoint_config.kwargs)
    if endpoint_config.url is not None:
        params["url"] = endpoint_config.url
    store = _open_tracker_store(
        create_tracker_store,
        settings._normalized_type(),
        ApiTrackerStoreSettings(params=params),
        event_broker=event_broker,
    )
    # The privacy manager shares an in-memory store by its type, which the
    # wrapper would hide.
    if isinstance(store, InMemoryTrackerStore):
        return store
    return CredentialRetryTrackerStore(store, raw_endpoint_config)


def _open_tracker_store(create: Any, *args: Any, **kwargs: Any) -> Any:
    """Open a tracker store and report connection failures as one exception."""
    import pymongo.errors
    import sqlalchemy.exc
    from botocore.exceptions import BotoCoreError, ClientError

    from rasa.shared.exceptions import ConnectionException

    try:
        return create(*args, **kwargs)
    except (
        BotoCoreError,
        ClientError,
        pymongo.errors.ConnectionFailure,
        sqlalchemy.exc.OperationalError,
        ConnectionError,
        pymongo.errors.OperationFailure,
        # Redis Cluster/Sentinel wrap driver failures in ConnectionException
        # with the original message; catch that too so DSNs stay off the public
        # startup error.
        ConnectionException,
    ) as error:
        # Do not append ``str(error)``: driver messages often embed DSNs or
        # passwords. The exception type is enough for the public message;
        # details stay on ``__cause__`` for debug logging.
        raise ConnectionException(
            f"Cannot connect to tracker store. ({type(error).__name__})"
        ) from error


def _require_string_or_secret_location(field_name: str, value: Any) -> None:
    """Require ``value`` to be a string or a secrets-manager credentials mapping."""
    if isinstance(value, str):
        return
    if isinstance(value, dict) and _is_secret_location(value):
        return
    raise ValueError(
        f"'{field_name}' must be a string or a secrets manager mapping with "
        "'source' and 'secret_key'."
    )


def _is_secret_location(value: Mapping[str, Any]) -> bool:
    from rasa.core.secrets_manager.endpoints import CredentialsLocation

    return bool(CredentialsLocation.is_credentials_location_valid(dict(value)))


class LockStoreSettings(BaseModel):
    """The ``lock_store:`` section of ``integrations.yml``.

    ``type`` selects ``in_memory`` (the default when it is omitted), ``redis``,
    ``concurrent_redis``, ``atomic_redis``, or a dotted import path to a custom
    :class:`~rasa.api.locks.v1.BaseLockStore`. The three Redis types all select
    :class:`~rasa.api.locks.v1.AtomicRedisLockStore` and default to database
    0. Redis settings are checked with
    :class:`~rasa.core.lock_store.RedisLockStoreConfig` and never open a
    connection; ``url`` is the deprecated alias of ``host``. The fields below
    are the keys authors set. Further keys still pass through via
    ``extra="allow"``.
    """

    model_config = ConfigDict(frozen=True, extra="allow", hide_input_in_errors=True)

    type: Optional[str] = Field(
        default=None,
        description=(
            "in_memory (the default), redis, concurrent_redis, atomic_redis, "
            "or a custom rasa.api.locks.v1.BaseLockStore import path. The three "
            "Redis types use the atomic Redis lock store."
        ),
    )
    host: Optional[str] = Field(
        default=None, description="Redis host. Defaults to localhost."
    )
    url: Optional[str] = Field(
        default=None,
        description="Deprecated alias for host on the Redis types.",
    )
    port: Optional[_ConfigNumber] = Field(
        default=None,
        description="Redis port. Defaults to 6379. A ${VAR} placeholder is allowed.",
    )
    db: Optional[_ConfigNumber] = Field(
        default=None,
        description=(
            "Redis database number. Defaults to 0. A ${VAR} placeholder is " "allowed."
        ),
    )
    username: Optional[str] = Field(
        default=None, description="Redis username. Needs a password."
    )
    password: Optional[str] = Field(
        default=None,
        description=(
            "Redis password. Without a username it authenticates as the "
            "default user (requirepass)."
        ),
    )
    key_prefix: Optional[str] = Field(
        default=None, description="Alphanumeric prefix for lock keys."
    )
    use_ssl: Optional[bool] = Field(
        default=None, description="Use TLS for the Redis connection."
    )
    socket_timeout: Optional[_ConfigNumber] = Field(
        default=None, description="Seconds before a Redis command times out."
    )
    deployment_mode: Optional[str] = Field(
        default=None, description="standard, cluster, or sentinel."
    )
    endpoints: Optional[List[str]] = Field(
        default=None,
        description="host:port list for cluster or sentinel mode.",
    )
    sentinel_service: Optional[str] = Field(
        default=None, description="Sentinel service name."
    )

    @model_validator(mode="after")
    def _check_type(self) -> LockStoreSettings:
        store_type = self._normalized_type()
        if store_type == LOCK_STORE_TYPE_IN_MEMORY:
            return self
        if store_type in _REDIS_LOCK_STORE_TYPES:
            _validate_redis_lock_store(self.model_dump(exclude_none=True))
            return self
        if self.type is not None and _is_custom_module_path(self.type):
            _import_custom_lock_store_class(self.type)
            return self
        supported = ", ".join(f"'{name}'" for name in BUILTIN_LOCK_STORE_TYPES)
        raise ValueError(
            f"'type' must be one of {supported}, or the import path of a "
            f"custom BaseLockStore class, got '{self.type}'."
        )

    def _normalized_type(self) -> str:
        if self.type is None:
            return LOCK_STORE_TYPE_IN_MEMORY
        lowered = self.type.lower()
        if lowered in BUILTIN_LOCK_STORE_TYPES:
            return lowered
        return self.type

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the ``EndpointConfig`` shared endpoint plumbing expects.

        Builtin type names are lower-cased. A custom path is kept as written.
        Construction of the store stays on the Mantle settings object.
        """
        payload = self.model_dump(exclude_none=True)
        normalized = self._normalized_type()
        if self.type is None:
            payload.pop(TYPE_KEY, None)
        elif normalized in BUILTIN_LOCK_STORE_TYPES:
            payload[TYPE_KEY] = normalized
        return EndpointConfig.from_dict(payload)


def parse_lock_store(raw_lock_store: Mapping[str, Any]) -> LockStoreSettings:
    """Validate a raw ``lock_store:`` mapping from ``integrations.yml``.

    Args:
        raw_lock_store: The ``lock_store:`` mapping as read from
            integrations.yml.

    Returns:
        Validated lock store settings.

    Raises:
        RasaException: If ``type`` is neither a builtin store nor an import
            path, a custom path cannot be imported, or the Redis settings fail
            :class:`~rasa.core.lock_store.RedisLockStoreConfig`.
    """
    try:
        return LockStoreSettings.model_validate(dict(raw_lock_store))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{LOCK_STORE_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_lock_store(
    project_root: str | Path,
) -> Optional[LockStoreSettings]:
    """Load the lock store from a project's ``integrations.yml``.

    Environment variables are expanded in the ``lock_store:`` block only, so
    an unset variable in another section does not stop the store from loading.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``lock_store:`` block. ``None`` keeps the in-memory lock
        store.

    Raises:
        RasaException: If ``lock_store:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, LOCK_STORE_KEY)
    if section is None:
        return None

    raw_lock_store = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_lock_store(raw_lock_store)
    structlogger.debug(
        "mantle.runtime_endpoints.lock_store_loaded_from_integration",
        store_type=settings.type or LOCK_STORE_TYPE_IN_MEMORY,
    )
    return settings


def create_integration_lock_store(project_root: str | Path) -> Any:
    """Build the lock store for a Mantle project from ``integrations.yml``."""
    from rasa.api.locks._factory import create_lock_store
    from rasa.api.locks.v1.types import LockStoreSettings as ApiLockStoreSettings

    settings = load_integration_lock_store(project_root)
    if settings is None:
        return create_lock_store(None)

    params = settings.model_dump(exclude={"type"}, exclude_none=True)
    config_type = None if settings.type is None else settings._normalized_type()
    return create_lock_store(config_type, ApiLockStoreSettings(params=params))


def warn_if_in_memory_lock_store_with_multiple_workers(
    lock_store: Optional[EndpointConfig],
    *,
    worker_count: int,
) -> None:
    """Warn when several workers would share an in-memory conversation lock.

    Does not change the worker count. ``number_of_sanic_workers`` then starts
    one worker, as it does for every in-memory lock store, including a
    ``lock_store`` section without ``type``.

    Args:
        lock_store: The effective lock store, after the integrations overlay.
        worker_count: The requested Sanic worker count, before that refusal.
    """
    if worker_count <= 1 or not _lock_store_is_in_memory(lock_store):
        return
    structlogger.warning(
        "mantle.runtime_endpoints.in_memory_lock_store_with_workers",
        worker_count=worker_count,
        event_info=(
            "More than one worker is configured and the lock store is in memory. "
            f"Set '{LOCK_STORE_KEY}: type' to 'redis', 'concurrent_redis', or "
            f"'atomic_redis' in "
            f"'{MANTLE_INTEGRATIONS_FILE}' so conversation locks are shared."
        ),
    )


def _lock_store_is_in_memory(lock_store: Optional[EndpointConfig]) -> bool:
    return lock_store is None or lock_store.type in (None, LOCK_STORE_TYPE_IN_MEMORY)


def _import_custom_lock_store_class(type_name: str) -> type:
    from rasa.api.locks.v1 import BaseLockStore

    return _import_custom_class(type_name, BaseLockStore, kind="lock store")


def _validate_redis_lock_store(raw_lock_store: Mapping[str, Any]) -> None:
    """Check Redis lock settings against the config the factory builds from.

    Every Redis type selects the atomic Redis lock store, so its config is the
    reference. ``type`` is not a field of that config, so it is left out.
    """
    from rasa.api.locks.v1.atomic_redis import AtomicRedisLockStoreConfig

    payload = {key: value for key, value in raw_lock_store.items() if key != TYPE_KEY}
    try:
        AtomicRedisLockStoreConfig.model_validate(payload)
    except ValidationError as error:
        problems = "; ".join(
            f"'{'.'.join(str(part) for part in issue['loc']) or LOCK_STORE_KEY}': "
            f"{issue['msg']}"
            for issue in error.errors(include_input=False)
        )
        raise ValueError(problems) from error
    except RasaException as error:
        raise ValueError(str(error)) from error


class ModelServerBasicAuth(BaseModel):
    """HTTP basic auth credentials for the remote model server."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    username: str = Field(min_length=1)
    password: str


class ModelServerSettings(BaseModel):
    """The ``rasa_model_server:`` section of ``integrations.yml``.

    This is the remote model server. ``endpoints.yml`` still calls the same
    block ``models:``. It is not the ``models`` list inside a ``model_groups``
    entry. ``url`` is required. ``token`` is sent as the ``token_name`` query
    parameter (default ``token``), ``params`` and ``headers`` are added to every
    pull, and ``basic_auth`` authenticates the pull request.
    ``cafile`` is the optional CA bundle path ``EndpointConfig`` already accepts
    on ``models:``. ``wait_time_between_pulls`` is seconds between refresh
    pulls; ``0`` pulls once at startup and does not schedule a refresh. The
    default when the key is omitted is the factory's own (100 seconds).
    """

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    url: str = Field(min_length=1)
    token: Optional[str] = Field(default=None, min_length=1)
    token_name: Optional[str] = Field(default=None, min_length=1)
    params: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, Any]] = None
    basic_auth: Optional[ModelServerBasicAuth] = None
    cafile: Optional[str] = Field(default=None, min_length=1)
    wait_time_between_pulls: Optional[int] = Field(default=None, ge=0)

    @field_validator("url")
    @classmethod
    def _url_must_be_valid_or_placeholder(cls, value: str) -> str:
        """Match startup's ``is_url`` check; leave ``${VAR}`` for expansion."""
        if _ENV_PLACEHOLDER_PATTERN.search(value):
            return value
        if not value.strip() or not is_url(value):
            raise ValueError(
                "'url' must be an HTTP(S) URL (or a ${VAR} placeholder), "
                f"got {value!r}."
            )
        return value

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the ``EndpointConfig`` ``load_from_server`` expects."""
        return EndpointConfig.from_dict(self.model_dump(exclude_none=True))


def parse_model_server(raw_model_server: Mapping[str, Any]) -> ModelServerSettings:
    """Validate a raw ``rasa_model_server:`` mapping from ``integrations.yml``.

    Args:
        raw_model_server: The ``rasa_model_server:`` mapping as read from
            integrations.yml.

    Returns:
        Validated remote model server settings.

    Raises:
        RasaException: If ``url`` is missing or a field has the wrong shape.
    """
    try:
        return ModelServerSettings.model_validate(dict(raw_model_server))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{RASA_MODEL_SERVER_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_model_server(
    project_root: str | Path,
) -> Optional[ModelServerSettings]:
    """Load the remote model server from a project's ``integrations.yml``.

    Environment variables are expanded in the ``rasa_model_server:`` block
    only, so an unset variable in another section does not stop the server
    from loading.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``rasa_model_server:`` block.

    Raises:
        RasaException: If ``rasa_model_server:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, RASA_MODEL_SERVER_KEY)
    if section is None:
        return None

    raw_model_server = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_model_server(raw_model_server)
    structlogger.debug(
        "mantle.runtime_endpoints.model_server_loaded_from_integration",
        refresh_seconds=settings.wait_time_between_pulls,
    )
    return settings


class SecretsManagerSettings(BaseModel):
    """The ``secrets_manager:`` section of ``integrations.yml``.

    ``type`` must be ``vault``. The keys are the ones
    :func:`~rasa.core.secrets_manager.factory.read_vault_endpoint_config`
    reads: ``url``, ``token``, ``secrets_path``, ``transit_mount_point``,
    ``namespace``, and ``mount_point``. Unknown keys are rejected. ``VAULT_*``
    environment variables are merged later, when the manager is loaded, and
    this model does not open a Vault connection.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    type: str
    url: Optional[str] = None
    token: Optional[str] = None
    secrets_path: Optional[str] = None
    transit_mount_point: Optional[str] = None
    namespace: Optional[str] = None
    mount_point: Optional[str] = None

    @model_validator(mode="after")
    def _check_type(self) -> SecretsManagerSettings:
        if self.type != SECRETS_MANAGER_TYPE_VAULT:
            raise ValueError(
                f"'type' must be '{SECRETS_MANAGER_TYPE_VAULT}', got '{self.type}'."
            )
        return self

    def as_endpoint_config(self) -> EndpointConfig:
        """Return the endpoint :func:`load_secret_manager` merges with ``VAULT_*``."""
        return EndpointConfig.from_dict(self.model_dump(exclude_none=True))


def parse_secrets_manager(
    raw_secrets_manager: Mapping[str, Any],
) -> SecretsManagerSettings:
    """Validate a raw ``secrets_manager:`` mapping from ``integrations.yml``.

    Args:
        raw_secrets_manager: The ``secrets_manager:`` mapping as read from
            integrations.yml.

    Returns:
        Validated secrets manager settings.

    Raises:
        RasaException: If ``type`` is not ``vault`` or the block contains a
            key the Vault reader does not accept.
    """
    try:
        return SecretsManagerSettings.model_validate(dict(raw_secrets_manager))
    except ValidationError as error:
        raise RasaException(
            f"Invalid '{SECRETS_MANAGER_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {error}"
        ) from error


def load_integration_secrets_manager(
    project_root: str | Path,
) -> Optional[SecretsManagerSettings]:
    """Load the secrets manager from a project's ``integrations.yml``.

    Environment variables are expanded in the ``secrets_manager:`` block only.
    ``VAULT_*`` variables are not applied here; the secrets-manager factory
    merges those when it builds the client.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``secrets_manager:`` block. ``None`` leaves the environment
        path unchanged.

    Raises:
        RasaException: If ``secrets_manager:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, SECRETS_MANAGER_KEY)
    if section is None:
        return None

    raw_secrets_manager = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_secrets_manager(raw_secrets_manager)
    structlogger.debug(
        "mantle.runtime_endpoints.secrets_manager_loaded_from_integration",
        store_type=settings.type,
    )
    return settings


def warn_endpoints_file_ignored() -> None:
    """Warn that Mantle ignores an endpoints file in favor of integrations."""
    structlogger.warning(
        "mantle.runtime_endpoints.endpoints_file_ignored",
        event_info=(
            f"This project uses '{MANTLE_INTEGRATIONS_FILE}' as its only "
            "integration config. An endpoints file is not read; continuing "
            "with integrations.yml."
        ),
    )


def parse_recordings(raw_recordings: Mapping[str, Any]) -> RecordingConfig:
    """Validate a raw ``recordings:`` mapping from ``integrations.yml``.

    Args:
        raw_recordings: The ``recordings:`` mapping as read from
            ``integrations.yml``.

    Returns:
        Validated call-recording settings. ``enabled: false`` does not require
        ``provider`` or a provider block. ``enabled: true`` requires ``provider``.

    Raises:
        RasaException: If the mapping is not a valid recording configuration.
    """
    try:
        return RecordingConfig.model_validate(dict(raw_recordings))
    except ValidationError as error:
        problems = "; ".join(
            f"'{'.'.join(str(part) for part in issue['loc']) or RECORDINGS_KEY}': "
            f"{issue['msg']}"
            for issue in error.errors(include_input=False)
        )
        raise RasaException(
            f"Invalid '{RECORDINGS_KEY}' configuration in "
            f"'{MANTLE_INTEGRATIONS_FILE}': {problems}"
        ) from error


def load_integration_recordings(
    project_root: str | Path,
) -> Optional[RecordingConfig]:
    """Load call recordings from a project's ``integrations.yml``.

    Environment variables are expanded in the ``recordings:`` block only.

    Args:
        project_root: Directory expected to contain ``integrations.yml``.

    Returns:
        Validated settings, or ``None`` if the file does not exist or does not
        declare a ``recordings:`` block. ``None`` leaves recording off.

    Raises:
        RasaException: If ``recordings:`` is present but not a mapping,
            references an unset environment variable, or fails validation.
    """
    section = read_integrations_section_node(project_root, RECORDINGS_KEY)
    if section is None:
        return None

    raw_recordings = construct_yaml_node(
        section, filename=integrations_yaml_path(Path(project_root))
    )
    settings = parse_recordings(raw_recordings)
    structlogger.debug(
        "mantle.runtime_endpoints.recordings_loaded_from_integration",
        provider=settings.provider,
        enabled=settings.enabled,
    )
    return settings


def apply_integration_runtime_endpoints(
    endpoints: AvailableEndpoints, project_root: str | Path
) -> None:
    """Replace the keys this module owns on ``endpoints`` from ``integrations.yml``.

    Mutates ``endpoints`` in place. Each owned key is set from
    ``integrations.yml`` or cleared when that file omits it. Mantle startup
    does not read ``endpoints.yml``, so this receives an empty object.

    Args:
        endpoints: Endpoint object to update. Startup passes an empty one.
        project_root: Directory expected to contain ``integrations.yml``.

    Raises:
        RasaException: If ``integrations.yml`` exists but its root is not a
            mapping, or if an owned section in that file is invalid.
    """
    event_broker = load_integration_event_broker(project_root)
    _overlay_endpoint(
        endpoints,
        EVENT_BROKER_KEY,
        event_broker.as_endpoint_config() if event_broker is not None else None,
    )
    timer_store = load_integration_timer_store(project_root)
    _overlay_endpoint(
        endpoints,
        TIMER_STORE_KEY,
        timer_store.as_endpoint_config() if timer_store is not None else None,
    )
    tracker_store = load_integration_tracker_store(project_root)
    _overlay_endpoint(
        endpoints,
        TRACKER_STORE_KEY,
        tracker_store.as_endpoint_config() if tracker_store is not None else None,
    )
    lock_store = load_integration_lock_store(project_root)
    _overlay_endpoint(
        endpoints,
        LOCK_STORE_KEY,
        lock_store.as_endpoint_config() if lock_store is not None else None,
    )
    model_server = load_integration_model_server(project_root)
    _overlay_endpoint(
        endpoints,
        RASA_MODEL_SERVER_KEY,
        model_server.as_endpoint_config() if model_server is not None else None,
        attribute=MODEL_ENDPOINT_ATTRIBUTE,
    )
    _overlay_endpoint(
        endpoints,
        RECORDINGS_KEY,
        load_integration_recordings(project_root),
    )


def _overlay_endpoint(
    endpoints: AvailableEndpoints,
    key: str,
    loaded: Optional[Union[EndpointConfig, RecordingConfig]],
    *,
    attribute: Optional[str] = None,
) -> None:
    """Set one owned key from ``integrations.yml``.

    ``attribute`` is the ``AvailableEndpoints`` field when it differs from the
    integrations key (``rasa_model_server:`` is stored as ``model``).
    """
    setattr(endpoints, attribute or key, loaded)


def _validate_redis_timer_store(raw_timer_store: Mapping[str, Any]) -> None:
    """Check a Redis timer store against the config the factory builds from.

    Validates only. Constructing the store would open a Redis connection.
    """
    # Imported lazily: the Redis client is unused for in-memory and custom stores.
    from rasa.api.timers.v1.redis import RedisSessionTimerStoreConfig

    try:
        RedisSessionTimerStoreConfig.model_validate(dict(raw_timer_store))
    except ValidationError as error:
        problems = "; ".join(
            f"'{'.'.join(str(part) for part in issue['loc']) or TIMER_STORE_KEY}': "
            f"{issue['msg']}"
            for issue in error.errors(include_input=False)
        )
        raise ValueError(problems) from error
    except RasaException as error:
        raise ValueError(str(error)) from error
