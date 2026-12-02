from enum import StrEnum


class AdminHostileSignalKind(StrEnum):
    ADMIN_PROBE = "admin_probe"
    API_404_BURST = "api_404_burst"
    API_PROBE_WRITE = "api_probe_write"
    API_TRAVERSAL = "api_traversal"
    API_WRITE_ERROR_BURST = "api_write_error_burst"
    BANNED_FINGERPRINT = "banned_fingerprint"
    BANNED_IP = "banned_ip"
    CRON_RECON = "cron_recon"
    INTERNAL_PROBE = "internal_probe"
    IPBLOCK_DISPOSABLE = "ipblock_disposable"
    PROVIDER_ABUSE = "provider_abuse"
    RESERVED_DOMAIN = "reserved_domain"
    SIGNUP_REVIEW = "signup_review"
    TRAFFIC_MINING = "traffic_mining"
    TRAFFIC_SCAN = "traffic_scan"
    TRAFFIC_SHAPE = "traffic_shape"
    TRAFFIC_SMTP = "traffic_smtp"

    def __str__(self) -> str:
        return str(self.value)
