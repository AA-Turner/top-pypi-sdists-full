from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Union

from buz.event.dead_letter_queue.dlq_record import DlqRecordId


@dataclass(frozen=True)
class DlqCriteria:
    UNSET_VALUE: ClassVar[object] = object()

    dlq_record_id: Union[DlqRecordId, None, object] = UNSET_VALUE
    subscriber_fqn: Union[str, None, object] = UNSET_VALUE
    exception_type: Union[str, None, object] = UNSET_VALUE
    should_keep: Union[bool, None, object] = UNSET_VALUE
    last_failed_at_from: Union[datetime, None, object] = UNSET_VALUE
    last_failed_at_to: Union[datetime, None, object] = UNSET_VALUE
    limit: Union[int, None, object] = UNSET_VALUE
    offset: Union[int, None, object] = UNSET_VALUE
