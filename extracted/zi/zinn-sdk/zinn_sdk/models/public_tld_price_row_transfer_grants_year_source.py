from enum import StrEnum


class PublicTldPriceRowTransferGrantsYearSource(StrEnum):
    ICANN_GTLD_POLICY = "icann_gtld_policy"
    REGISTRAR_DOCS = "registrar_docs"
    REGISTRAR_FEED = "registrar_feed"
    REGISTRY_POLICY_UNKNOWN = "registry_policy_unknown"

    def __str__(self) -> str:
        return str(self.value)
