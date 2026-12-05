"""The sandbox starts that fail for good, and the reason each gives.

A backend raises a refused create as a non-retryable `ApplicationError` of one of these types,
whose message says what to fix. A Session on either host ends with that message, rather than with
Temporal's "Activity task failed" or a raw `ApplicationError`. A setup script that fails on every
fresh sandbox ends a served Session the same way.
"""

from collections.abc import Iterator

from temporalio.exceptions import ApplicationError

from mistralai.vibe.harness.runtime.sandbox import SandboxSetupScriptFailedError

MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE = "MistralSandboxAccessDeniedError"
MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE = "MistralSandboxQuotaExceededError"
KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE = "KoyebSandboxDeploymentFailedError"
# A provider-neutral refusal: the backend refused the request, and the message says why.
SANDBOX_CREATE_REFUSED_ERROR_TYPE = "SandboxCreateRefusedError"

_SETUP_SCRIPT_FAILED_TYPES = frozenset({SandboxSetupScriptFailedError.__name__})
SANDBOX_CREATE_REFUSAL_TYPES = frozenset(
    {
        MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE,
        MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE,
        KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE,
        SANDBOX_CREATE_REFUSED_ERROR_TYPE,
    }
)


def cause_chain(error: BaseException) -> Iterator[BaseException]:
    """`error` and its causes, outermost first."""

    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        current = current.__cause__


def _application_error_of_type(error: BaseException, types: frozenset[str]) -> ApplicationError | None:
    """The first `ApplicationError` of one of `types` in `error`'s cause chain.

    In-process it is `error` itself or its cause. In a Workflow it is the cause of an
    `ActivityError`, possibly under more wrappers.
    """

    for cause in cause_chain(error):
        if isinstance(cause, ApplicationError) and cause.type in types:
            return cause
    return None


def sandbox_create_refusal_error(error: BaseException) -> ApplicationError | None:
    """The refusal behind a failed sandbox create, if `error` comes from one."""

    return _application_error_of_type(error, SANDBOX_CREATE_REFUSAL_TYPES)


def sandbox_create_refusal(error: BaseException) -> str | None:
    """The reason a sandbox create failed for good, if `error` comes from one."""

    refused = sandbox_create_refusal_error(error)
    return (refused.message or None) if refused is not None else None


def sandbox_setup_failure(error: BaseException) -> str | None:
    """The reason a sandbox's setup script failed, if `error` comes from one.

    In a Workflow, Temporal names the activity's `SandboxSetupScriptFailedError` by its class in the
    `ApplicationError` under the `ActivityError`, whichever driver raised it. It is not a create
    refusal: a setup script can pass on a retry, so it reaches the Session only once every attempt
    failed.
    """

    failed = _application_error_of_type(error, _SETUP_SCRIPT_FAILED_TYPES)
    return (failed.message or None) if failed is not None else None
