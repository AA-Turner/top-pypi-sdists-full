from typing import List, Optional

from anyscale._private.sdk import sdk_command
from anyscale.warm_pool._private.warm_pool_sdk import PrivateWarmPoolSDK
from anyscale.warm_pool.models import WarmPool, WarmPoolConfig, WarmPoolHost


_WARM_POOL_SDK_SINGLETON_KEY = "warm_pool_sdk"

_APPLY_EXAMPLE = """
import anyscale
from anyscale.warm_pool.models import WarmPoolConfig

anyscale.warm_pool.apply(
    WarmPoolConfig(name="gpu-pool", cloud="my-cloud", instance_type="g5.xlarge"),
)
"""

_APPLY_DOCSTRINGS = {"config": "The settings of the warm pool to create or update."}

_GET_EXAMPLE = """
import anyscale

warm_pool = anyscale.warm_pool.get(name="gpu-pool", cloud="my-cloud")
"""

_GET_DOCSTRINGS = {
    "name": "Name of the warm pool.",
    "cloud": "Name of the pool's cloud. Defaults to the workspace's cloud inside a workspace, "
    "else your default cloud.",
}

_LIST_EXAMPLE = """
import anyscale

warm_pools = anyscale.warm_pool.list(cloud="my-cloud")
"""

_LIST_DOCSTRINGS = {
    "cloud": "Name of the cloud. Defaults to the workspace's cloud inside a workspace, else your "
    "default cloud."
}

_HOSTS_EXAMPLE = """
import anyscale

hosts = anyscale.warm_pool.hosts(name="gpu-pool", cloud="my-cloud")
"""

_HOSTS_DOCSTRINGS = _GET_DOCSTRINGS

_DELETE_EXAMPLE = """
import anyscale

anyscale.warm_pool.delete(name="gpu-pool", cloud="my-cloud")
"""

_DELETE_DOCSTRINGS = _GET_DOCSTRINGS


@sdk_command(
    _WARM_POOL_SDK_SINGLETON_KEY,
    PrivateWarmPoolSDK,
    doc_py_example=_APPLY_EXAMPLE,
    arg_docstrings=_APPLY_DOCSTRINGS,
)
def apply(
    config: WarmPoolConfig, *, _private_sdk: Optional[PrivateWarmPoolSDK] = None
) -> WarmPool:
    """Create a warm pool, or change the idle timeout and max host age of the one that exists.

    Its other settings can't change: delete the pool and apply it again to change them.
    """
    return _private_sdk.apply(config)  # type: ignore


@sdk_command(
    _WARM_POOL_SDK_SINGLETON_KEY,
    PrivateWarmPoolSDK,
    doc_py_example=_GET_EXAMPLE,
    arg_docstrings=_GET_DOCSTRINGS,
)
def get(
    name: str, cloud: Optional[str] = None, *, _private_sdk: Optional[PrivateWarmPoolSDK] = None
) -> WarmPool:
    """Get a warm pool by name."""
    return _private_sdk.get(name, cloud)  # type: ignore


@sdk_command(
    _WARM_POOL_SDK_SINGLETON_KEY,
    PrivateWarmPoolSDK,
    doc_py_example=_LIST_EXAMPLE,
    arg_docstrings=_LIST_DOCSTRINGS,
)
def list(  # noqa: A001
    cloud: Optional[str] = None, *, _private_sdk: Optional[PrivateWarmPoolSDK] = None
) -> List[WarmPool]:
    """List a cloud's warm pools, newest first."""
    return _private_sdk.list(cloud)  # type: ignore


@sdk_command(
    _WARM_POOL_SDK_SINGLETON_KEY,
    PrivateWarmPoolSDK,
    doc_py_example=_HOSTS_EXAMPLE,
    arg_docstrings=_HOSTS_DOCSTRINGS,
)
def hosts(
    name: str, cloud: Optional[str] = None, *, _private_sdk: Optional[PrivateWarmPoolSDK] = None
) -> List[WarmPoolHost]:
    """List a warm pool's host VMs, oldest first.

    Raises an error when the cloud's instance manager can't be asked, for example while the cloud
    is hibernated.
    """
    return _private_sdk.hosts(name, cloud)  # type: ignore


@sdk_command(
    _WARM_POOL_SDK_SINGLETON_KEY,
    PrivateWarmPoolSDK,
    doc_py_example=_DELETE_EXAMPLE,
    arg_docstrings=_DELETE_DOCSTRINGS,
)
def delete(
    name: str, cloud: Optional[str] = None, *, _private_sdk: Optional[PrivateWarmPoolSDK] = None
) -> None:
    """Delete a warm pool. Its idle hosts are terminated, and busy ones once their node ends."""
    return _private_sdk.delete(name, cloud)  # type: ignore
