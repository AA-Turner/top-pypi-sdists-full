from logging import getLogger
from typing import Optional, Iterable

from buz.event.infrastructure.models.process_context import ProcessContext

from buz.event import Event, EventBus, Subscriber
from buz.event.infrastructure.models.execution_context import ExecutionContext
from buz.event.middleware import (
    PublishMiddleware,
    ConsumeMiddleware,
    PublishMiddlewareChainResolver,
    ConsumeMiddlewareChainResolver,
)
from buz.event.sync.models.sync_delivery_context import SyncDeliveryContext
from buz.locator import Locator


class SyncEventBus(EventBus):
    def __init__(
        self,
        locator: Locator[Event, Subscriber],
        publish_middlewares: Optional[list[PublishMiddleware]] = None,
        consume_middlewares: Optional[list[ConsumeMiddleware]] = None,
    ):
        self.__locator = locator
        self.__logger = getLogger(__name__)
        self.__event_fqns_without_subscribers_logged: set[str] = set()
        self.__publish_middleware_chain_resolver = PublishMiddlewareChainResolver(publish_middlewares or [])
        self.__consume_middleware_chain_resolver = ConsumeMiddlewareChainResolver(consume_middlewares or [])

    def publish(self, event: Event) -> None:
        self.__publish_middleware_chain_resolver.resolve(event, self.__perform_publish)

    def __perform_publish(self, event: Event) -> None:
        subscribers = self.__locator.get(event)
        if len(subscribers) == 0:
            self.__log_event_without_subscribers(event)
        execution_context = ExecutionContext(
            delivery_context=SyncDeliveryContext(),
            process_context=ProcessContext(),
            subscriber_configuration=None,
        )
        for subscriber in subscribers:
            self.__consume_middleware_chain_resolver.resolve(
                event=event,
                subscriber=subscriber,
                execution_context=execution_context,
                consume=self.__perform_consume,
            )

    def __log_event_without_subscribers(self, event: Event) -> None:
        event_fqn = event.fqn()
        if event_fqn in self.__event_fqns_without_subscribers_logged:
            return
        self.__event_fqns_without_subscribers_logged.add(event_fqn)
        bus_name = type(self).__name__
        self.__logger.warning(
            f"No subscriber registered for event {event_fqn} on {bus_name}: the event was published and nothing "
            "consumed it. This warning is logged once per event fqn for this bus",
            extra={"buz_event_bus_event": "no_subscriber", "event_fqn": event_fqn, "event_bus": bus_name},
        )

    def __perform_consume(self, event: Event, subscriber: Subscriber, execution_context: ExecutionContext) -> None:
        subscriber.consume(event)

    def bulk_publish(self, events: Iterable[Event]) -> None:
        for event in events:
            self.publish(event)
