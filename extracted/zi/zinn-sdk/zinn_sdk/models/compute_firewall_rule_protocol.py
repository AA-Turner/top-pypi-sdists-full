from enum import StrEnum


class ComputeFirewallRuleProtocol(StrEnum):
    ESP = "esp"
    GRE = "gre"
    ICMP = "icmp"
    TCP = "tcp"
    UDP = "udp"

    def __str__(self) -> str:
        return str(self.value)
