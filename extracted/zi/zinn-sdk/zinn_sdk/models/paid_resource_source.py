from enum import StrEnum


class PaidResourceSource(StrEnum):
    CLOUDFLARE_R2 = "cloudflare_r2"
    DIGITALOCEAN = "digitalocean"
    HETZNER_CLOUD = "hetzner_cloud"
    HETZNER_ROBOT = "hetzner_robot"

    def __str__(self) -> str:
        return str(self.value)
