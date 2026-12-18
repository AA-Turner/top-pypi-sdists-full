from enum import StrEnum


class RegistrarGuideSlug(StrEnum):
    CLOUDFLARE = "cloudflare"
    DYNADOT = "dynadot"
    GANDI = "gandi"
    GENERIC = "generic"
    GODADDY = "godaddy"
    HOSTINGER = "hostinger"
    IONOS = "ionos"
    NAMECHEAP = "namecheap"
    NAMECOM = "namecom"
    NAMESILO = "namesilo"
    OURS = "ours"
    OVH = "ovh"
    PORKBUN = "porkbun"
    SPACESHIP = "spaceship"
    SQUARESPACE = "squarespace"
    UNREGISTERED = "unregistered"

    def __str__(self) -> str:
        return str(self.value)
