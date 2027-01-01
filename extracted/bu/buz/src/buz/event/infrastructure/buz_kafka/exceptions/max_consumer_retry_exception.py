class MaxConsumerRetryException(Exception):
    def __init__(
        self,
        *,
        event_id: str,
        subscriber_fqn: str,
    ) -> None:
        super().__init__(f"Max retries reached, discarding event {event_id} for subscriber {subscriber_fqn}")

    def with_cause(self, cause: Exception | None) -> "MaxConsumerRetryException":
        if cause is not None:
            self.__cause__ = cause
        return self
