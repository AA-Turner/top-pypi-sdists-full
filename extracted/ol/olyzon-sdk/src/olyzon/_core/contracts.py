"""What the SDK and the STS agree on (shady-packages' `@olyzon-tv/contracts` and
`@olyzon-tv/dpop`): RFC 8693's names, the headers of forwarded credentials and
the one saying whether a proof covers the body."""

from __future__ import annotations

#: RFC 8693's grant type: the only one the STS supports.
TOKEN_EXCHANGE_GRANT = "urn:ietf:params:oauth:grant-type:token-exchange"
#: Every Clerk credential is exchanged with this subject token type.
CLERK_TOKEN_TYPE = "urn:olyzon:token-type:clerk"
#: A grant's ID, exchanged by its actor (spec §6.3).
GRANT_TOKEN_TYPE = "urn:olyzon:token-type:grant"
#: The only token the STS issues: a DPoP-bound access token, the session.
ACCESS_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:access_token"

#: The forwarded caller's session (spec §6.1).
FORWARDED_SESSION_HEADER = "X-Olyzon-User-Session"
#: The proof the forwarded caller sent with it.
FORWARDED_PROOF_HEADER = "X-Olyzon-User-Proof"

#: Whether the request's proof covers its body: `signed` (the default, when it
#: is absent) or `unsigned`.
BODY_HEADER = "X-Olyzon-Body"
