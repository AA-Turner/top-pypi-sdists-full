from enum import StrEnum


class ContainerCheckFindingEcosystem(StrEnum):
    NPM = "npm"
    PACKAGIST = "Packagist"
    PYPI = "PyPI"

    def __str__(self) -> str:
        return str(self.value)
