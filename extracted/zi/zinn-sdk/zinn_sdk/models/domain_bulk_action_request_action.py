from enum import StrEnum


class DomainBulkActionRequestAction(StrEnum):
    AUTO_RENEW_OFF = "auto_renew_off"
    AUTO_RENEW_ON = "auto_renew_on"
    CONTACT = "contact"
    DNS_RECORD_ADD = "dns_record_add"
    DNS_RECORD_DELETE = "dns_record_delete"
    LOCK_OFF = "lock_off"
    LOCK_ON = "lock_on"
    MAIL_FORWARDER_ADD = "mail_forwarder_add"
    MAIL_MAILBOX_ADD = "mail_mailbox_add"
    MAIL_RECORDS = "mail_records"
    NAMESERVERS = "nameservers"
    PRIVACY_OFF = "privacy_off"
    PRIVACY_ON = "privacy_on"

    def __str__(self) -> str:
        return str(self.value)
