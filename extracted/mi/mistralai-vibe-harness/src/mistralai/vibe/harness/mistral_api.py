"""Which Mistral API install a client talks to, named once for the Runtime and its clients.

This module imports nothing, so a client's settings can read it without loading the Runtime.
"""

MISTRAL_API_URL_ENV_VARS = ("MISTRAL_API_URL", "MISTRAL_SERVER_URL", "SERVER_URL")
"""The variables that point a client at a Mistral API install, such as a self-hosted one.

The first one set wins. `MISTRAL_API_URL` is canonical; the other two are deprecated aliases.
"""

__all__ = ["MISTRAL_API_URL_ENV_VARS"]
