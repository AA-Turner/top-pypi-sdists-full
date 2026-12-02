"""TLS verify-first fallback policy for outbound scrape/download clients (§9.20).

The scrape stack historically ran ``httpx.Client(verify=False)`` wholesale so
the broken-cert long tail of the web stayed scrapable — which meant a MITM
could inject content into EVERY fetch, and injected page content flows
straight into the LLM/KB (§9.1). The policy is now: **verify certificates
first, always**; only a *certificate-verification* failure earns one
unverified retry, and callers log that retry as a warning because the content
then has no integrity guarantee.

This module holds the one shared predicate that decides whether a failure is
that class. Kept deliberately narrow: protocol errors, timeouts, and DNS
failures retried without verification would just fail again, so they must
never trigger the fallback.
"""

from __future__ import annotations

import ssl


def is_tls_cert_error(exc: BaseException) -> bool:
    """True when the exception chain contains ``ssl.SSLCertVerificationError``.

    Walks ``__cause__``/``__context__`` (httpx wraps the ssl error in
    ``httpx.ConnectError``), cycle-safe.
    """
    seen: set[int] = set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, ssl.SSLCertVerificationError):
            return True
        cur = cur.__cause__ or cur.__context__
    return False
