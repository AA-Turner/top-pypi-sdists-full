from enum import StrEnum


class SetLicenceSeatPoolProduct(StrEnum):
    CLOUDLINUX = "cloudlinux"
    IMUNIFY = "imunify"
    KERNELCARE = "kernelcare"
    LITESPEED = "litespeed"

    def __str__(self) -> str:
        return str(self.value)
