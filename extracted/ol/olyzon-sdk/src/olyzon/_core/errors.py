"""The errors the SDK raises, besides httpx2's own (network failures, timeouts)."""

from __future__ import annotations


class ConfigurationError(Exception):
    """A configuration the SDK refuses: the message says what to change."""


class StsError(Exception):
    """The STS refused to issue a session: RFC 6749's `error` (`invalid_grant`,
    `invalid_target`, `invalid_dpop_proof`, …) and its description. `status` is
    the STS's answer's; a refusal made here, before any call, has none. With
    `invalid_target`, `region` is the AWS region whose STS serves the org
    (`eu-west-3`), when the STS names one: the org lives in another region."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int | None = None,
        *,
        region: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.region = region


class StreamCutShortError(Exception):
    """A stream of events stopped before the event that ends it: its answer ended,
    or its connection was lost (`__cause__`). Whether what it asked for was done is
    unknown. The SDK never sends such a request again, unless its operation has a
    way to follow its work: this is then raised once following it failed too many
    times in a row, the work itself perhaps going on."""

    def __init__(self, service: str, started: object = None) -> None:
        super().__init__(
            f"{service}: the stream was cut short, before the event that ends it"
            + ("" if started is None else f" (started: {started})")
        )
        #: The service that was answering: `sandbox`, …
        self.service = service
        #: The data of the stream's `started` event, if one came: it names the work.
        self.started = started


class ServiceError(Exception):
    """An error answered by an Olyzon service: its `{ error, error_description }`
    and the HTTP status."""

    def __init__(
        self,
        *,
        service: str,
        status: int,
        code: str,
        message: str,
        body: object = None,
        challenge: str | None = None,
    ) -> None:
        super().__init__(message)
        #: The service that answered: `sts`, …
        self.service = service
        self.status = status
        #: The body's `error`: `invalid_request`, `forbidden`, `not_found`, …
        self.code = code
        self.message = message
        #: The answer's body, parsed when it is JSON.
        self.body = body
        #: `WWW-Authenticate` of a 401: the DPoP challenge.
        self.challenge = challenge
