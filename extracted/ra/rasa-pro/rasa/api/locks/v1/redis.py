"""Redis Mantle lock store builtin."""

from __future__ import annotations

import json
import os
from typing import Any, List, Literal, Optional, Text, Union

import structlog
from pydantic import (
    AnyUrl,
    BaseModel,
    Field,
    NonNegativeInt,
    ValidationError,
    model_validator,
)

from rasa.api.locks._deprecation import warn_deprecated_lock_store
from rasa.api.locks._ticket_lock import log_deletion
from rasa.api.locks.v1.base import BaseLockStore
from rasa.api.locks.v1.types import LockStoreSettings, TicketLock
from rasa.core.constants import IAM_CLOUD_PROVIDER_ENV_VAR_NAME
from rasa.core.iam_credentials_providers.credentials_provider_protocol import (
    SupportedServiceType,
)
from rasa.core.redis_connection_factory import (
    DeploymentMode,
    RedisConfig,
    RedisConnectionFactory,
)
from rasa.shared.exceptions import RasaException
from rasa.shared.utils.io import raise_deprecation_warning

structlogger = structlog.get_logger()

DEFAULT_SOCKET_TIMEOUT_IN_SECONDS = 10
DEFAULT_REDIS_LOCK_STORE_KEY_PREFIX = "lock:"


class RedisLockStoreConfig(BaseModel):
    host: Union[AnyUrl, Literal["localhost"], str] = Field(
        default="localhost", description="The host of the redis server."
    )
    port: NonNegativeInt = Field(
        default=6379, ge=0, le=65535, description="The port of the redis server."
    )
    db: NonNegativeInt = Field(
        default=0,
        ge=0,
        description="The name of the database within Redis "
        "which should be used by Rasa",
    )
    username: Optional[str] = Field(
        default=None,
        description="The username which should be used for "
        "authentication with the Redis database.",
    )
    password: Optional[str] = Field(
        default=None,
        description="The username which should be used for "
        "authentication with the Redis database.",
    )
    use_ssl: bool = Field(
        default=False,
        serialization_alias="ssl",
        description="True if SSL should be used for the connection to Redis.",
    )
    ssl_certfile: Optional[str] = Field(
        default=None,
        description="Path to the SSL certificate file.",
    )
    ssl_keyfile: Optional[str] = Field(
        default=None, description="Path to the SSL private key file."
    )
    ssl_ca_certs: Optional[str] = Field(
        default=None, description="Path to the SSL CA certificate file."
    )
    key_prefix: Optional[str] = Field(
        default=None,
        description="Prefix to prepend to all keys "
        "used by the lock store. Must be alphanumeric.",
    )
    socket_timeout: float = Field(
        default=DEFAULT_SOCKET_TIMEOUT_IN_SECONDS,
        description="Timeout in seconds after which an exception "
        "will be raised in case Redis doesn't respond "
        "within `socket_timeout` seconds.",
    )
    deployment_mode: DeploymentMode = Field(
        default=DeploymentMode.STANDARD,
        description="Redis deployment mode: 'standard', 'cluster', or 'sentinel'",
    )
    endpoints: Optional[List[str]] = Field(
        default=None,
        description="List of endpoints for cluster/sentinel mode in 'host:port' format",
    )
    sentinel_service: Optional[str] = Field(
        default=None,
        description="Sentinel service name",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_url_and_host_properties(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if bool(data.get("url")) and bool(data.get("host")):
                raise RasaException(
                    "You cannot specify both 'url' and 'host' in the Redis lock store "
                    "configuration. Please use only one of them."
                )

            if data.get("url"):
                raise_deprecation_warning(
                    "The 'url' property in the redis lock store "
                    "configuration is deprecated. Please use 'host' instead."
                )
                data["host"] = data.pop("url")
        return data

    @model_validator(mode="after")
    def verify_username_password(self) -> RedisLockStoreConfig:
        if os.getenv(IAM_CLOUD_PROVIDER_ENV_VAR_NAME) is None and (
            bool(self.username) ^ bool(self.password)
        ):
            raise ValueError(
                "Expected username and password. "
                f"Found: username: {'<has value>' if self.username else '<N/A>'}, "
                f"password: {'<has value>' if self.password else '<N/A>'}"
            )
        return self


class RedisLockStore(BaseLockStore):
    """Redis store for ticket locks.

    Deprecated: :class:`~rasa.api.locks.v1.atomic_redis.AtomicRedisLockStore`
    replaces it. Creating it, or a subclass, warns once per process and class.
    """

    def __init__(self) -> None:
        """Create an unconnected Redis lock store."""
        super().__init__()
        warn_deprecated_lock_store(type(self), "RedisLockStore")

    def connect(self, settings: LockStoreSettings) -> None:
        """Configure the Redis connection using Mantle settings."""
        self._configure(RedisLockStoreConfig.model_validate(dict(settings.params)))

    def _configure(self, config: RedisLockStoreConfig) -> None:
        self.config = config
        try:
            redis_config = RedisConfig(
                host=str(self.config.host),
                port=self.config.port,
                service_type=SupportedServiceType.LOCK_STORE,
                db=self.config.db,
                username=self.config.username,
                password=self.config.password,
                use_ssl=self.config.use_ssl,
                ssl_keyfile=self.config.ssl_keyfile,
                ssl_certfile=self.config.ssl_certfile,
                ssl_ca_certs=self.config.ssl_ca_certs,
                deployment_mode=self.config.deployment_mode.value,
                endpoints=self.config.endpoints,
                sentinel_service=self.config.sentinel_service,
                socket_timeout=self.config.socket_timeout,
            )
            self.red = RedisConnectionFactory.create_connection(redis_config)
        except ValidationError as error:
            raise RasaException(f"Invalid Redis configuration: {error}") from error

        self.key_prefix = DEFAULT_REDIS_LOCK_STORE_KEY_PREFIX
        if self.config.key_prefix:
            structlogger.debug(
                "redis_lock_store._set_key_prefix.non_default_key_prefix",
                event_info=(
                    "Setting non-default redis key prefix: "
                    f"'{self.config.key_prefix}'.",
                ),
            )
            self._set_key_prefix(self.config.key_prefix)

    def _set_key_prefix(self, key_prefix: Text) -> None:
        if isinstance(key_prefix, str) and key_prefix.isalnum():
            self.key_prefix = key_prefix + ":" + DEFAULT_REDIS_LOCK_STORE_KEY_PREFIX
        else:
            structlogger.warning(
                "redis_lock_store._set_key_prefix.default_instead_of_invalid_key_prefix",
                event_info=(
                    f"Omitting provided non-alphanumeric redis key prefix: "
                    f"'{key_prefix}'. Using default '{self.key_prefix}' instead."
                ),
            )

    def get_lock(self, conversation_id: Text) -> Optional[TicketLock]:
        """Retrieve a lock."""
        serialised_lock = self.red.get(self.key_prefix + conversation_id)
        if serialised_lock:
            if isinstance(serialised_lock, bytes):
                serialised_lock = serialised_lock.decode("utf-8")
            return TicketLock.from_dict(json.loads(serialised_lock))
        return None

    def delete_lock(self, conversation_id: Text) -> None:
        """Delete a lock."""
        deletion_successful = self.red.delete(self.key_prefix + conversation_id)
        log_deletion(conversation_id, deletion_successful)

    def save_lock(self, lock: TicketLock) -> None:
        """Save a lock."""
        self.red.set(self.key_prefix + lock.conversation_id, lock.dumps())
