from enum import StrEnum


class SiteDomainPointingNextAction(StrEnum):
    ADD_RECORD_AT_YOUR_DNS_PROVIDER = "add_record_at_your_dns_provider"
    RECREATE_DNS_ZONE = "recreate_dns_zone"
    REGISTER_DOMAIN = "register_domain"
    SET_NAMESERVERS_AT_REGISTRAR = "set_nameservers_at_registrar"
    VALUE_4 = ""

    def __str__(self) -> str:
        return str(self.value)
