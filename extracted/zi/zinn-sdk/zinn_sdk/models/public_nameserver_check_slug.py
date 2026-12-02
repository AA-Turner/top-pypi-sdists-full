from enum import StrEnum


class PublicNameserverCheckSlug(StrEnum):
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
    OVH = "ovh"
    PORKBUN = "porkbun"
    SPACESHIP = "spaceship"
    SQUARESPACE = "squarespace"

    def __str__(self) -> str:
        return str(self.value)
