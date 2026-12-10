from typing import TYPE_CHECKING, Any, Mapping, Optional, Union

from chalk.integrations.named import create_integration_variable, load_integration_variable
from chalk.streams.base import StreamSource, WrittenOptionsEquality, written_options
from chalk.utils.collections import FrozenOrderedSet
from chalk.utils.duration import Duration

if TYPE_CHECKING:
    from pydantic import BaseModel, Field, PrivateAttr
else:
    from chalk.utils.pydanticutil.sdk import BaseModel, Field, PrivateAttr

_PUBSUB_PROJECT_ID_NAME = "PUBSUB_PROJECT_ID"
_PUBSUB_SUBSCRIPTION_ID_NAME = "PUBSUB_SUBSCRIPTION_ID"
_PUBSUB_LATE_ARRIVAL_DEADLINE_NAME = "PUBSUB_LATE_ARRIVAL_DEADLINE"
_PUBSUB_DEAD_LETTER_QUEUE_TOPIC_ID_NAME = "PUBSUB_DEAD_LETTER_QUEUE_TOPIC_ID"
_PUBSUB_SERVICE_ACCOUNT_CREDENTIALS_B64_NAME = "PUBSUB_SERVICE_ACCOUNT_CREDENTIALS_B64"


class PubSubSource(StreamSource, WrittenOptionsEquality, BaseModel, frozen=True):
    project_id: Optional[str] = None
    """The project id of your PubSub source"""

    subscription_id: Optional[str] = None
    """
    The subscription id of your PubSub topic from which you want to consume messages.
    To enable permission for consuming this screen, ensure that the service account has
    the permissions 'pubsub.subscriptions.consume' and 'pubsub.subscriptions.get'.
    """

    name: Optional[str] = None
    """
    The name of the integration, as configured in your Chalk Dashboard.
    """

    late_arrival_deadline: Duration = "infinity"
    """
    Messages older than this deadline will not be processed.
    """

    dead_letter_queue_topic_id: Optional[str] = None
    """
    PubSub topic id to send messages when message processing fails. Add the permission
    'pubsub.topics.publish' if this is set.
    """

    service_account_credentials_base64: Optional[str] = Field(default=None, repr=False)
    """
    Base64-encoded GCP service account credentials JSON for authenticating with PubSub.
    When set, these credentials are used instead of the default application credentials.
    """

    _written: Optional[FrozenOrderedSet[str]] = PrivateAttr(default=None)

    def __init__(
        self,
        *,
        project_id: Optional[str] = None,
        subscription_id: Optional[str] = None,
        name: Optional[str] = None,
        late_arrival_deadline: Duration = "infinity",
        dead_letter_queue_topic_id: Optional[str] = None,
        service_account_credentials_base64: Optional[str] = None,
        integration_variable_override: Optional[Mapping[str, str]] = None,
    ):
        written = written_options(
            project_id=project_id,
            subscription_id=subscription_id,
            dead_letter_queue_topic_id=dead_letter_queue_topic_id,
            service_account_credentials_base64=service_account_credentials_base64,
            # A falsy deadline is filled from the integration, and "infinity" is the signature default.
            late_arrival_deadline=bool(late_arrival_deadline) and late_arrival_deadline != "infinity",
        )
        super(PubSubSource, self).__init__(
            name=name,
            project_id=project_id
            or load_integration_variable(
                name=_PUBSUB_PROJECT_ID_NAME, integration_name=name, override=integration_variable_override
            )
            or PubSubSource.__fields__["project_id"].default,
            subscription_id=subscription_id
            or load_integration_variable(
                name=_PUBSUB_SUBSCRIPTION_ID_NAME, integration_name=name, override=integration_variable_override
            )
            or PubSubSource.__fields__["subscription_id"].default,
            late_arrival_deadline=late_arrival_deadline
            or load_integration_variable(
                name=_PUBSUB_LATE_ARRIVAL_DEADLINE_NAME, integration_name=name, override=integration_variable_override
            )
            or PubSubSource.__fields__["late_arrival_deadline"].default,
            dead_letter_queue_topic_id=dead_letter_queue_topic_id
            or load_integration_variable(
                name=_PUBSUB_DEAD_LETTER_QUEUE_TOPIC_ID_NAME,
                integration_name=name,
                override=integration_variable_override,
            )
            or PubSubSource.__fields__["dead_letter_queue_topic_id"].default,
            service_account_credentials_base64=service_account_credentials_base64
            or load_integration_variable(
                name=_PUBSUB_SERVICE_ACCOUNT_CREDENTIALS_B64_NAME,
                integration_name=name,
                override=integration_variable_override,
            )
            or PubSubSource.__fields__["service_account_credentials_base64"].default,
        )
        # Pydantic assigns private attributes on frozen models; pyright types every attribute as frozen.
        self._written = written  # pyright: ignore[reportAttributeAccessIssue]
        self.registry.append(self)

    def _written_option_names(self) -> Optional[FrozenOrderedSet[str]]:
        return self._written

    def config_to_json(self) -> Any:
        return self.json()

    @property
    def streaming_type(self) -> str:
        return "pubsub"

    @property
    def dlq_name(self) -> Union[str, None]:
        return self.dead_letter_queue_topic_id

    @property
    def stream_or_topic_name(self) -> str:
        assert self.subscription_id is not None
        return self.subscription_id

    def supports_message_headers(self) -> bool:
        return True

    def _recreate_integration_variables(self) -> dict[str, str]:
        return {
            k: v
            for k, v in [
                create_integration_variable(_PUBSUB_PROJECT_ID_NAME, self.name, self.project_id),
                create_integration_variable(_PUBSUB_SUBSCRIPTION_ID_NAME, self.name, self.subscription_id),
                create_integration_variable(_PUBSUB_LATE_ARRIVAL_DEADLINE_NAME, self.name, self.late_arrival_deadline),
                create_integration_variable(
                    _PUBSUB_DEAD_LETTER_QUEUE_TOPIC_ID_NAME, self.name, self.dead_letter_queue_topic_id
                ),
                create_integration_variable(
                    _PUBSUB_SERVICE_ACCOUNT_CREDENTIALS_B64_NAME,
                    self.name,
                    self.service_account_credentials_base64,
                ),
            ]
            if v is not None
        }
