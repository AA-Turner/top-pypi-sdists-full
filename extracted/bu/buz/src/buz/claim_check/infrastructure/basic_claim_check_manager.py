import dataclasses
import logging

from pympler.asizeof import asizeof

from buz.claim_check.domain.claim_check_manager import ClaimCheckManager
from buz.event.event import Event

from buz.metadata import Metadata
from buz.serializer.compact_json import to_compact_json_bytes

logger = logging.getLogger(__name__)


class BasicClaimCheckManager(ClaimCheckManager):
    CLAIM_CHECK_REF_KEY = "event_payload_source"

    def __init__(
        self,
        event_size_threshold_in_bytes: int,
        allowed_fqn_for_claim_check: list[str] | None = None,
        excluded_fqn_for_claim_check: list[str] | None = None,
    ) -> None:
        self.__event_size_threshold_in_bytes = event_size_threshold_in_bytes
        self.__allowed_fqn_for_claim_check = allowed_fqn_for_claim_check
        self.__excluded_fqn_for_claim_check = excluded_fqn_for_claim_check
        self.__warn_on_allow_exclude_overlap()

    def should_store_event_externally(self, event: Event) -> bool:
        return self.__is_big_event(event) and self.__is_allowed_event(event) and not self.__is_excluded_event(event)

    def __is_allowed_event(self, event: Event) -> bool:
        if self.__allowed_fqn_for_claim_check is None:
            return True
        return event.fqn() in self.__allowed_fqn_for_claim_check

    def __is_excluded_event(self, event: Event) -> bool:
        if self.__excluded_fqn_for_claim_check is None:
            return False
        return event.fqn() in self.__excluded_fqn_for_claim_check

    def __is_big_event(self, event: Event) -> bool:
        payload_size = self.__extract_event_event_size(event)
        return payload_size >= self.__event_size_threshold_in_bytes

    def __warn_on_allow_exclude_overlap(self) -> None:
        if self.__allowed_fqn_for_claim_check is None or self.__excluded_fqn_for_claim_check is None:
            return
        overlap = sorted(set(self.__allowed_fqn_for_claim_check) & set(self.__excluded_fqn_for_claim_check))
        if len(overlap) == 0:
            return
        logger.warning(
            "Claim check misconfiguration: %d FQN(s) appear in both the allow-list and the exclude-list "
            "and will NOT be claim-checked because the exclude-list takes precedence. Offending FQNs: %s",
            len(overlap),
            ", ".join(overlap),
        )

    def is_event_stored_externally(self, metadata: Metadata) -> bool:
        external_storage_metadata = metadata.get(self.CLAIM_CHECK_REF_KEY)
        return isinstance(external_storage_metadata, dict)

    # TODO: for the moment is the best way that we have to calculate the size of the event, it is only an estimation.
    def __extract_event_event_size(self, event: Event) -> int:
        payload = dataclasses.asdict(event)
        return asizeof(to_compact_json_bytes(payload))
