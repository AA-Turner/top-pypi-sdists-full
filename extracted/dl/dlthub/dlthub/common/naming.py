"""Names of tables and columns as a destination stores them. The destination casefolds a name
written unquoted, and it stores a quoted name as written where it holds case sensitive names."""

from typing import Optional, Sequence

from dlt.common.destination.capabilities import DestinationCapabilitiesContext

DIRECT_CI = "direct_ci"
DIRECT_CS = "direct_cs"


def make_storage_name(name: str, quoted: bool, caps: DestinationCapabilitiesContext) -> str:
    """`name` as the destination stores it when it is written quoted or not. `caps` are those of
    the destination with its default casefolding."""
    if quoted and caps.has_case_sensitive_identifiers:
        return name
    return caps.casefold_identifier(name)


def is_same_name(name: str, stored: str, caps: DestinationCapabilitiesContext) -> bool:
    """True when the destination resolves `name` to the `stored` one."""
    if caps.has_case_sensitive_identifiers:
        return name == stored
    return name.casefold() == stored.casefold()


def find_storage_name(
    name: str, storage_names: Sequence[str], caps: DestinationCapabilitiesContext
) -> Optional[str]:
    """The stored name that `name` refers to: the same name, or the name as the destination
    stores it unquoted."""
    if name in storage_names:
        return name
    unquoted = make_storage_name(name, False, caps)
    return next((stored for stored in storage_names if is_same_name(unquoted, stored, caps)), None)


def select_direct_naming(caps: DestinationCapabilitiesContext) -> str:
    """The naming convention that keeps the names the destination stores: `direct_cs` where it
    holds case sensitive names, else `direct_ci`."""
    return DIRECT_CS if caps.has_case_sensitive_identifiers else DIRECT_CI
