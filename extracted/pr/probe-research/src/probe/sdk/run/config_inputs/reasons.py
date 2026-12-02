"""Why a config input did not link: the `reason` of a `launch.inputs_unresolved` entry (T1/T4 wire contract)."""

from __future__ import annotations

from probe.foundation.compat.compat import StrEnum


class UnresolvedReason(StrEnum):
    """One closed list, read back by `probe run check` and the reproduce read."""

    #: The path named nothing in the run's config.
    NO_MATCH = "no_match"
    #: Not a ref or uri the catalog takes (`gpt2`, an empty string).
    BAD_VALUE = "bad_value"
    #: The value carries a credential (a signed url, a token before `@`): never sent.
    CREDENTIAL = "credential"
    #: The run's project is restricted and the value would have created a new team-visible source.
    RESTRICTED_PROJECT = "restricted_project"
    #: Past the run's limit of entries or values.
    OVER_LIMIT = "over_limit"
    #: The server refused it, or it could not be sent before the run closed.
    REFUSED = "refused"
    #: A moving ref (no version) Probe could not take now; never queued, as a replay could pin a newer one.
    OFFLINE_MOVING = "offline_moving"
