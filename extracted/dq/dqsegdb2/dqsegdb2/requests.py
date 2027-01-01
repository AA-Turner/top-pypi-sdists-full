# DQSEGDB2
# Copyright 2022-2026 Cardiff University
# SPDX-License-Identifier: GPL-3.0-or-later

"""Request interface for dqsegdb2."""

from __future__ import annotations

from typing import TYPE_CHECKING

from igwn_auth_utils.requests import (
    Session as _Session,
)

if TYPE_CHECKING:
    import requests

DEFAULT_TOKEN_SCOPE = "dqsegdb.read"  # noqa: S105


class Session(_Session):
    """`requests.Session` with a default token scope for DQSEGDB2."""

    def __init__(self, **kwargs) -> None:
        """Initialize a session with a default token scope."""
        kwargs.setdefault(
            "token_scope",
            DEFAULT_TOKEN_SCOPE,
        )
        super().__init__(**kwargs)


def get_json(
    *args,
    session: requests.Session | None = None,
    **kwargs,
) -> dict:
    """Perform a GET request and return JSON.

    Parameters
    ----------
    args
        All positional arguments are passed directly to
        `igwn_auth_utils.requests.get`.

    session : `requests.Session`
        If provided, this session is used to perform the request.
        Otherwise, a new session is created and closed for the request.

    kwargs
        All keyword arguments are passed directly to
        `igwn_auth_utils.requests.get`.

    Returns
    -------
    data : `object`
        The URL reponse parsed with :func:`json.loads`.

    See Also
    --------
    igwn_auth_utils.requests.get
        For information on how the request is performed.
    """
    if session:
        response = session.get(*args, **kwargs)
    else:
        with Session() as sess:
            response = sess.get(*args, **kwargs)
    response.raise_for_status()
    return response.json()
