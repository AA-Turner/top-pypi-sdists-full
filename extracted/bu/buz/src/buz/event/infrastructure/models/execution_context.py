from dataclasses import dataclass
from typing import Optional

from buz.event.infrastructure.models.delivery_context import DeliveryContext
from buz.event.infrastructure.models.process_context import ProcessContext
from buz.event.subscriber_configuration import SubscriberConfiguration


@dataclass(frozen=True)
class ExecutionContext:
    delivery_context: DeliveryContext
    process_context: ProcessContext
    subscriber_configuration: Optional[SubscriberConfiguration]
