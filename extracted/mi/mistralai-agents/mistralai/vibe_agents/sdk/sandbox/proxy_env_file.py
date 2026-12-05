"""The files a Sandbox Proxy integration leaves its environment in, for later sandbox commands to source."""

import shlex
from collections.abc import Iterable

# The folder where Sandbox Proxy leaves its CA bundle and the environment files that hold its tokens.
PROXY_RUNTIME_DIR = "/tmp/sandbox-proxy"  # noqa: S108
# The producer contract defined by sandbox_proxy_protocol.bootstrap.secret_injection.SECRET_INJECTION_ENV_FILE.
WORKSPACE_PROXY_ENV_FILE = f"{PROXY_RUNTIME_DIR}/secret-injection.env"
# The producer contract defined by sandbox_proxy_protocol.bootstrap.mistral_api.MISTRAL_API_ENV_FILE.
MISTRAL_API_PROXY_ENV_FILE = f"{PROXY_RUNTIME_DIR}/mistral-api.env"


def write_env_file_command(path: str, names: Iterable[str]) -> str:
    """A shell command that writes the named variables of its own environment to ``path``.

    The values reach the sandbox only through the environment of the command, never through its
    text, and the file is replaced in one step so that a concurrent command never reads half of it.
    """

    return f"""set -eu
_proxy_env_file={shlex.quote(path)}
_proxy_env_tmp="$_proxy_env_file.$$"
mkdir -p "$(dirname "$_proxy_env_file")"
SANDBOX_PROXY_ENV_FILE="$_proxy_env_tmp" python3 - <<'__SANDBOX_PROXY_ENV__'
import os
import pathlib
import shlex

path = pathlib.Path(os.environ["SANDBOX_PROXY_ENV_FILE"])
names = {tuple(names)!r}
os.umask(0o077)
path.write_text("".join(f"export {{name}}={{shlex.quote(os.environ[name])}}\\n" for name in names), encoding="utf-8")
path.chmod(0o600)
__SANDBOX_PROXY_ENV__
mv -f "$_proxy_env_tmp" "$_proxy_env_file"
"""


__all__ = ["MISTRAL_API_PROXY_ENV_FILE", "WORKSPACE_PROXY_ENV_FILE", "write_env_file_command"]
