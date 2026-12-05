"""Authored remote MCP sources and the check of their credential variables.

A `RemoteMCP` declaring `auth_header_env_vars` carries the NAMES of the variables holding its
header values; the Runtime's HTTP Host reads them at call time, so no credential enters
`AgentConfig` or Workflow history and a resumed Session re-reads the environment it resumes in.

The Runtime resolves those names where the request is made. A source it cannot authenticate is
dropped with a notice naming the variable, and the Session runs on without it (with
`AGENTS_SDK_STRICT_SOURCES` on, the client raises on that notice). `credential_problems` checks the
same declarations up front, by the Host's own rule (`read_header_credential`), for the worker
preflight, which refuses to start instead.
"""

from collections.abc import Mapping

from mistralai.vibe.harness.app_server.session import (
    McpHttpSourceConfiguration,
    McpSourceConfiguration,
)
from mistralai.vibe.harness.app_server.session.models.configuration import is_environment_variable_name
from mistralai.vibe.harness.runtime.capabilities.mcp_credentials import HeaderCredentialProblem, read_header_credential


def credential_problems(
    mcps: Mapping[str, McpSourceConfiguration],
) -> dict[str, dict[HeaderCredentialProblem, list[str]]]:
    """Map each source to the credential variables that cannot be sent from here, by problem.

    Each variable is read by the Host's own rule, `read_header_credential`.
    """

    problems: dict[str, dict[HeaderCredentialProblem, list[str]]] = {}
    for name, source in mcps.items():
        if not isinstance(source, McpHttpSourceConfiguration):
            continue
        found: dict[HeaderCredentialProblem, set[str]] = {}
        for header, variable in source.auth_header_env_vars.items():
            result = read_header_credential(variable)
            if isinstance(result, HeaderCredentialProblem):
                found.setdefault(result, set()).add(_printable(header, variable))
        if found:
            problems[name] = {problem: sorted(variables) for problem, variables in found.items()}
    return problems


def declared_credential_variables(mcps: Mapping[str, McpSourceConfiguration]) -> dict[str, list[str]]:
    """Map each source that declares credential variables to their names."""

    return {
        name: sorted({_printable(header, variable) for header, variable in source.auth_header_env_vars.items()})
        for name, source in mcps.items()
        if isinstance(source, McpHttpSourceConfiguration) and source.auth_header_env_vars
    }


def _printable(header: str, variable: str) -> str:
    # `RemoteMCP` rejects a value that is not a variable name, but a source built without
    # validation can still carry one, and it may be a credential pasted in place of its name.
    if is_environment_variable_name(variable):
        return variable
    return f"<invalid variable name for header {header!r}>"


__all__ = [
    "credential_problems",
    "declared_credential_variables",
]
