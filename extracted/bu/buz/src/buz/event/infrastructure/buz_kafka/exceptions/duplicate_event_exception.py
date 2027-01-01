class DuplicateEventException(Exception):
    def __init__(
        self,
        *,
        event_id: str,
        subscriber_fqn: str,
    ) -> None:
        super().__init__(f"Event {event_id} is a duplicate for subscriber {subscriber_fqn}")
