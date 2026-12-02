from enum import StrEnum


class DisasterRecoveryCheckDetailCodeType2Type1(StrEnum):
    BOX_NO_SIZE = "box_no_size"
    BOX_UNREACHABLE = "box_unreachable"
    BOX_USED = "box_used"
    BUCKETS_MISMATCH = "buckets_mismatch"
    BUCKETS_VERIFIED = "buckets_verified"
    NEVER_RUN = "never_run"
    NONE_ON_BOX = "none_on_box"
    NO_BASE_ANCHOR = "no_base_anchor"
    NO_BASE_BACKUP = "no_base_backup"
    NO_BOX_CREDENTIAL = "no_box_credential"
    NO_END_WAL = "no_end_wal"
    NO_ETCD_SNAPSHOT = "no_etcd_snapshot"
    NO_EXPORT = "no_export"
    NO_SNAPSHOT = "no_snapshot"
    NO_WAL_AFTER_BASE = "no_wal_after_base"
    SITES_BACKED_UP = "sites_backed_up"
    TOO_MANY_TIMELINES = "too_many_timelines"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
