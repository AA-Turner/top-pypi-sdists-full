import platform
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _get_version

from pydantic.types import JsonValue

from mistralai.evaluations import _internal_metadata as keys
from mistralai.evaluations._code_context import CodeContext
from mistralai.evaluations._version import __version__
from mistralai.evaluations.redaction import Redaction


def _get_base_sdk_version() -> str:
    try:
        return _get_version("mistralai")
    except PackageNotFoundError:
        return "unknown"


def build_run_info(
    *,
    sdk_entrypoint: str,
    upload_batch_size: int | None = None,
    max_concurrency: int | None = None,
    optimization: dict[str, JsonValue] | None = None,
    workflow: dict[str, JsonValue] | None = None,
    code_context: CodeContext | None = None,
    redaction: Redaction | None = None,
) -> dict[str, JsonValue]:
    """Build the studio-owned ``run_info`` payload, grouped by category.

    ``optimization`` and ``workflow`` are optional categories injected by the
    optimizer runtime and the workflow plugin respectively; ``code_context`` adds
    the ``git`` and ``host_info`` categories when they were captured, and ``redaction`` the
    names of the fields the run kept local. All are
    kept out of the user-facing ``metadata`` dict.
    """
    sdk: dict[str, JsonValue] = {
        keys.SDK_NAME: "mistralai-evaluations",
        keys.SDK_VERSION: __version__,
        keys.SDK_BASE_VERSION: _get_base_sdk_version(),
        keys.SDK_ENTRYPOINT: sdk_entrypoint,
        keys.SDK_RUNTIME_VERSION: f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        keys.SDK_OS: platform.platform(),
    }
    if upload_batch_size is not None:
        sdk[keys.SDK_UPLOAD_BATCH_SIZE] = upload_batch_size
    if max_concurrency is not None:
        sdk[keys.SDK_MAX_CONCURRENCY] = max_concurrency

    run_info: dict[str, JsonValue] = {keys.SDK: sdk}
    if optimization:
        run_info[keys.OPTIMIZATION] = optimization
    if workflow:
        run_info[keys.WORKFLOW] = workflow
    if code_context is not None and code_context.git is not None:
        run_info[keys.GIT] = code_context.git
    if code_context is not None and code_context.host_info is not None:
        run_info[keys.HOST_INFO] = code_context.host_info
    if redaction is not None:
        run_info[keys.REDACTION] = redaction.run_info()
    return run_info
