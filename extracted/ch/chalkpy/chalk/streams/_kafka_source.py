import json
from typing import TYPE_CHECKING, Any, Dict, List, Literal, Mapping, Optional, Union

from chalk.integrations.named import create_integration_variable, load_integration_variable
from chalk.sink._models import SinkIntegrationProtocol
from chalk.streams.base import StreamSource, WrittenOptionsEquality, written_options
from chalk.utils.collections import FrozenOrderedSet
from chalk.utils.duration import Duration
from chalk.utils.string import comma_join, comma_whitespace_split

if TYPE_CHECKING:
    from pydantic import BaseModel, Field, PrivateAttr
else:
    from chalk.utils.pydanticutil.sdk import BaseModel, Field, PrivateAttr


_KAFKA_BOOTSTRAP_SERVER_NAME = "KAFKA_BOOTSTRAP_SERVER"
_KAFKA_TOPIC_NAME = "KAFKA_TOPIC"
_KAFKA_SSL_KEYSTORE_LOCATION_NAME = "KAFKA_SSL_KEYSTORE_LOCATION"
_KAFKA_SSL_CA_FILE_NAME = "KAFKA_SSL_CA_FILE"
_KAFKA_CLIENT_ID_PREFIX_NAME = "KAFKA_CLIENT_ID_PREFIX"
_KAFKA_GROUP_ID_PREFIX_NAME = "KAFKA_GROUP_ID_PREFIX"
_KAFKA_SECURITY_PROTOCOL_NAME = "KAFKA_SECURITY_PROTOCOL"
_KAFKA_SASL_MECHANISM_NAME = "KAFKA_SASL_MECHANISM"
_KAFKA_SASL_USERNAME_NAME = "KAFKA_SASL_USERNAME"
_KAFKA_SASL_PASSWORD_NAME = "KAFKA_SASL_PASSWORD"
_KAFKA_ADDITIONAL_KAFKA_ARGS_NAME = "KAFKA_ADDITIONAL_KAFKA_ARGS"
_KAFKA_DEAD_LETTER_QUEUE_TOPIC = "KAFKA_DEAD_LETTER_QUEUE_TOPIC"
_KAFKA_MSK_IAM_AUTH_NAME = "KAFKA_MSK_IAM_AUTH"
_KAFKA_AWS_REGION_NAME = "KAFKA_AWS_REGION"
_KAFKA_AWS_ROLE_ARN_NAME = "KAFKA_AWS_ROLE_ARN"


class KafkaSource(StreamSource, SinkIntegrationProtocol, WrittenOptionsEquality, BaseModel, frozen=True):
    bootstrap_server: Optional[Union[str, List[str]]] = None
    """The URL of one of your Kafka brokers from which to fetch initial metadata about your Kafka cluster"""

    topic: Optional[str] = None
    """The name of the topic to subscribe to."""

    ssl_keystore_location: Optional[str] = None
    """
    An S3 or GCS URI that points to the keystore file that should be
    used for brokers. You must configure the appropriate AWS or
    GCP integration in order for Chalk to be able to access these
    files.
    """

    ssl_ca_file: Optional[str] = None
    """
    An S3 or GCS URI that points to the certificate authority file that should be
    used to verify broker certificates. You must configure the appropriate AWS or
    GCP integration in order for Chalk to be able to access these files.
    """

    client_id_prefix: str = "chalk/"
    group_id_prefix: str = "chalk/"

    security_protocol: Literal["PLAINTEXT", "SSL", "SASL_PLAINTEXT", "SASL_SSL"] = "PLAINTEXT"
    """
    Protocol used to communicate with brokers.
    Valid values are `"PLAINTEXT"`, `"SSL"`, `"SASL_PLAINTEXT"`, and `"SASL_SSL"`.
    Defaults to `"PLAINTEXT"`.
    """

    sasl_mechanism: Literal["PLAIN", "GSSAPI", "SCRAM-SHA-256", "SCRAM-SHA-512", "OAUTHBEARER"] = "PLAIN"
    """
    Authentication mechanism when `security_protocol`
    is configured for SASL_PLAINTEXT or SASL_SSL.
    Valid values are `"PLAIN"`, `"GSSAPI"`, `"SCRAM-SHA-256"`, `"SCRAM-SHA-512"`, `"OAUTHBEARER"`.
    Defaults to `"PLAIN"`.
    """

    sasl_username: Optional[str] = None
    """
    Username for SASL PLAIN, SCRAM-SHA-256, or SCRAM-SHA-512 authentication.
    """

    sasl_password: Optional[str] = Field(default=None, repr=False)
    """
    Password for SASL PLAIN, SCRAM-SHA-256, or SCRAM-SHA-512 authentication.
    """

    name: Optional[str] = None
    """
    The name of the integration, as configured in your Chalk Dashboard.
    """

    late_arrival_deadline: Duration = "infinity"
    """
    Messages older than this deadline will not be processed.
    """

    dead_letter_queue_topic: Optional[str] = None
    """
    Kafka topic to send messages when message processing fails
    """

    additional_kafka_args: Optional[Dict[str, Any]] = None
    """
    Additional arguments to use when constructing the Kafka consumer.
    See https://kafka.apache.org/documentation/#consumerconfigs for more details.
    """

    msk_iam_auth: bool = False
    """
    Enable AWS MSK IAM authentication. When enabled, `security_protocol` will be
    set to `"SASL_SSL"` and `sasl_mechanism` will be set to `"OAUTHBEARER"`.
    You must also set `aws_region` when enabling MSK IAM auth.
    """

    aws_region: Optional[str] = None
    """
    AWS region for MSK IAM authentication (e.g., "us-east-1").
    Required when `msk_iam_auth` is True.
    """

    aws_role_arn: Optional[str] = None
    """
    Optional IAM role ARN to assume for MSK IAM authentication.
    If not provided, the default credentials chain will be used.
    """

    consumer_group: Optional[str] = None
    """
    Name of a Kafka consumer group shared by every native stream resolver that
    reads a `KafkaSource` with this `consumer_group`. By default
    (`consumer_group=None`), each stream resolver has its own consumer group.

    Chalk builds the Kafka group id as
    `{group_id_prefix}/native_shared/{environment}/{consumer_group}`.

    Each message is delivered to every resolver in the group whose
    `message_header_filters` match it; a resolver without filters receives every
    message. Overlapping filters are allowed, since delivery fans out rather than
    routing each message to a single resolver.

    Resolvers in the group share its position: pausing, seeking, or resetting the
    offsets of any one of them applies to all of them. A resolver that needs its
    own position should read a separate `KafkaSource` without `consumer_group`
    (or with a different `consumer_group`).

    Setting `consumer_group` starts a new consumer group. Offsets are not carried
    over from the per-resolver groups; the new group starts from the earliest
    retained offset, so expect a one-time replay of the topic.

    One consumer connects to one cluster and topic with one set of settings, so
    every `KafkaSource` that uses a `consumer_group` must be configured
    identically, and every resolver reading them must use the same
    `resource_group`. Resolvers in different resource groups run on different
    pods, which would join the same consumer group and split its partitions
    between them.
    """

    _written: Optional[FrozenOrderedSet[str]] = PrivateAttr(default=None)

    def __init__(
        self,
        *,
        bootstrap_server: Optional[Union[str, List[str]]] = None,
        topic: Optional[str] = None,
        ssl_keystore_location: Optional[str] = None,
        ssl_ca_file: Optional[str] = None,
        client_id_prefix: Optional[str] = None,
        group_id_prefix: Optional[str] = None,
        security_protocol: Optional[str] = None,
        sasl_mechanism: Optional[Literal["PLAIN", "GSSAPI", "SCRAM-SHA-256", "SCRAM-SHA-512", "OAUTHBEARER"]] = None,
        sasl_username: Optional[str] = None,
        sasl_password: Optional[str] = None,
        name: Optional[str] = None,
        late_arrival_deadline: Duration = "infinity",
        dead_letter_queue_topic: Optional[str] = None,
        additional_kafka_args: Optional[Dict[str, Any]] = None,
        msk_iam_auth: Optional[bool] = None,
        aws_region: Optional[str] = None,
        aws_role_arn: Optional[str] = None,
        consumer_group: Optional[str] = None,
        integration_variable_override: Optional[Mapping[str, str]] = None,
    ):
        if consumer_group is not None and not consumer_group.strip():
            raise ValueError("KafkaSource consumer_group must be a non-empty string, or None.")
        # " orders" and "orders" would otherwise be separate consumer groups.
        if consumer_group is not None and consumer_group != consumer_group.strip():
            raise ValueError("KafkaSource consumer_group must not have leading or trailing whitespace.")

        # Before the integration fills anything, and before MSK IAM rewrites the protocol and mechanism.
        written = written_options(
            bootstrap_server=bootstrap_server,
            topic=topic,
            ssl_keystore_location=ssl_keystore_location,
            ssl_ca_file=ssl_ca_file,
            client_id_prefix=client_id_prefix,
            group_id_prefix=group_id_prefix,
            security_protocol=security_protocol,
            sasl_mechanism=sasl_mechanism,
            sasl_username=sasl_username,
            sasl_password=sasl_password,
            dead_letter_queue_topic=dead_letter_queue_topic,
            additional_kafka_args=additional_kafka_args,
            aws_region=aws_region,
            aws_role_arn=aws_role_arn,
            # Not filled from a falsy value: written when set to anything but the default.
            late_arrival_deadline=late_arrival_deadline != "infinity",
            msk_iam_auth=msk_iam_auth is not None,
            consumer_group=consumer_group is not None,
        )

        # Load MSK IAM auth settings first to determine effective security settings
        effective_msk_iam_auth = (
            msk_iam_auth
            if msk_iam_auth is not None
            else load_integration_variable(
                name=_KAFKA_MSK_IAM_AUTH_NAME,
                integration_name=name,
                override=integration_variable_override,
                parser=lambda x: x.lower() in ("true", "1", "yes"),
            )
        ) or False

        # When MSK IAM auth is enabled, override security_protocol and sasl_mechanism
        if effective_msk_iam_auth:
            security_protocol = "SASL_SSL"
            sasl_mechanism = "OAUTHBEARER"

        super(KafkaSource, self).__init__(
            bootstrap_server=bootstrap_server
            or load_integration_variable(
                name=_KAFKA_BOOTSTRAP_SERVER_NAME,
                integration_name=name,
                parser=comma_whitespace_split,
                override=integration_variable_override,
            ),
            topic=topic
            or load_integration_variable(
                name=_KAFKA_TOPIC_NAME, integration_name=name, override=integration_variable_override
            ),
            ssl_keystore_location=ssl_keystore_location
            or load_integration_variable(
                name=_KAFKA_SSL_KEYSTORE_LOCATION_NAME, integration_name=name, override=integration_variable_override
            ),
            client_id_prefix=client_id_prefix
            or load_integration_variable(
                name=_KAFKA_CLIENT_ID_PREFIX_NAME, integration_name=name, override=integration_variable_override
            )
            or KafkaSource.__fields__["client_id_prefix"].default,
            group_id_prefix=group_id_prefix
            or load_integration_variable(
                name=_KAFKA_GROUP_ID_PREFIX_NAME, integration_name=name, override=integration_variable_override
            )
            or KafkaSource.__fields__["group_id_prefix"].default,
            security_protocol=security_protocol
            or load_integration_variable(
                name=_KAFKA_SECURITY_PROTOCOL_NAME, integration_name=name, override=integration_variable_override
            )
            or KafkaSource.__fields__["security_protocol"].default,
            sasl_mechanism=sasl_mechanism
            or load_integration_variable(
                name=_KAFKA_SASL_MECHANISM_NAME, integration_name=name, override=integration_variable_override
            )
            or KafkaSource.__fields__["sasl_mechanism"].default,
            sasl_username=sasl_username
            or load_integration_variable(
                name=_KAFKA_SASL_USERNAME_NAME, integration_name=name, override=integration_variable_override
            ),
            sasl_password=sasl_password
            or load_integration_variable(
                name=_KAFKA_SASL_PASSWORD_NAME, integration_name=name, override=integration_variable_override
            ),
            name=name,
            late_arrival_deadline=late_arrival_deadline,
            dead_letter_queue_topic=dead_letter_queue_topic
            or load_integration_variable(
                name=_KAFKA_DEAD_LETTER_QUEUE_TOPIC, integration_name=name, override=integration_variable_override
            ),
            ssl_ca_file=ssl_ca_file
            or load_integration_variable(
                name=_KAFKA_SSL_CA_FILE_NAME, integration_name=name, override=integration_variable_override
            ),
            additional_kafka_args=additional_kafka_args
            or load_integration_variable(
                name=_KAFKA_ADDITIONAL_KAFKA_ARGS_NAME,
                integration_name=name,
                override=integration_variable_override,
                parser=json.loads,
            ),
            msk_iam_auth=effective_msk_iam_auth,
            aws_region=aws_region
            or load_integration_variable(
                name=_KAFKA_AWS_REGION_NAME, integration_name=name, override=integration_variable_override
            ),
            aws_role_arn=aws_role_arn
            or load_integration_variable(
                name=_KAFKA_AWS_ROLE_ARN_NAME, integration_name=name, override=integration_variable_override
            ),
            consumer_group=consumer_group,
        )
        # Pydantic assigns private attributes on frozen models; pyright types every attribute as frozen.
        self._written = written  # pyright: ignore[reportAttributeAccessIssue]
        self.registry.append(self)

    def _written_option_names(self) -> Optional[FrozenOrderedSet[str]]:
        return self._written

    def config_to_json(self) -> Any:
        # Engines that predate `consumer_group` reject unknown option keys when they
        # rebuild the source, so the key is only emitted when it is set.
        if self.consumer_group is not None:
            return self.json()  # pyright: ignore[reportDeprecated]
        return self.json(exclude={"consumer_group"})  # pyright: ignore[reportDeprecated]

    @property
    def streaming_type(self) -> str:
        return "kafka"

    @property
    def dlq_name(self) -> Union[str, None]:
        return self.dead_letter_queue_topic

    @property
    def stream_or_topic_name(self):
        assert self.topic is not None
        return self.topic

    def supports_message_headers(self) -> bool:
        return True

    def _recreate_integration_variables(self) -> dict[str, str]:
        return {
            k: v
            for k, v in [
                create_integration_variable(
                    _KAFKA_BOOTSTRAP_SERVER_NAME, self.name, self.bootstrap_server, serializer=comma_join
                ),
                create_integration_variable(_KAFKA_TOPIC_NAME, self.name, self.topic),
                create_integration_variable(_KAFKA_SSL_KEYSTORE_LOCATION_NAME, self.name, self.ssl_keystore_location),
                create_integration_variable(_KAFKA_SSL_CA_FILE_NAME, self.name, self.ssl_ca_file),
                create_integration_variable(_KAFKA_CLIENT_ID_PREFIX_NAME, self.name, self.client_id_prefix),
                create_integration_variable(_KAFKA_GROUP_ID_PREFIX_NAME, self.name, self.group_id_prefix),
                create_integration_variable(_KAFKA_SECURITY_PROTOCOL_NAME, self.name, self.security_protocol),
                create_integration_variable(_KAFKA_SASL_MECHANISM_NAME, self.name, self.sasl_mechanism),
                create_integration_variable(_KAFKA_SASL_USERNAME_NAME, self.name, self.sasl_username),
                create_integration_variable(_KAFKA_SASL_PASSWORD_NAME, self.name, self.sasl_password),
                create_integration_variable(_KAFKA_ADDITIONAL_KAFKA_ARGS_NAME, self.name, self.additional_kafka_args),
                create_integration_variable(
                    _KAFKA_MSK_IAM_AUTH_NAME, self.name, str(self.msk_iam_auth).lower() if self.msk_iam_auth else None
                ),
                create_integration_variable(_KAFKA_AWS_REGION_NAME, self.name, self.aws_region),
                create_integration_variable(_KAFKA_AWS_ROLE_ARN_NAME, self.name, self.aws_role_arn),
            ]
            if v is not None
        }
