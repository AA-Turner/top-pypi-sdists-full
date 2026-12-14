from typing import List, Optional

from anyscale._private.anyscale_client import AnyscaleClientInterface
from anyscale._private.sdk import sdk_docs
from anyscale._private.sdk.base_sdk import Timer
from anyscale.cli_logger import BlockLogger
from anyscale.warm_pool._private.warm_pool_sdk import PrivateWarmPoolSDK
from anyscale.warm_pool.commands import (
    _APPLY_DOCSTRINGS,
    _APPLY_EXAMPLE,
    _DELETE_DOCSTRINGS,
    _DELETE_EXAMPLE,
    _GET_DOCSTRINGS,
    _GET_EXAMPLE,
    _HOSTS_DOCSTRINGS,
    _HOSTS_EXAMPLE,
    _LIST_DOCSTRINGS,
    _LIST_EXAMPLE,
    apply as apply,
    delete as delete,
    get as get,
    hosts as hosts,
    list as list,  # noqa: A004
)
from anyscale.warm_pool.models import WarmPool, WarmPoolConfig, WarmPoolHost


class WarmPoolSDK:
    def __init__(
        self,
        *,
        client: Optional[AnyscaleClientInterface] = None,
        logger: Optional[BlockLogger] = None,
        timer: Optional[Timer] = None,
    ):
        self._private_sdk = PrivateWarmPoolSDK(client=client, logger=logger, timer=timer)

    @sdk_docs(doc_py_example=_APPLY_EXAMPLE, arg_docstrings=_APPLY_DOCSTRINGS)
    def apply(self, config: WarmPoolConfig) -> WarmPool:  # noqa: F811
        """Create a warm pool, or change the idle timeout and max host age of the one that exists."""
        return self._private_sdk.apply(config)

    @sdk_docs(doc_py_example=_GET_EXAMPLE, arg_docstrings=_GET_DOCSTRINGS)
    def get(self, name: str, cloud: Optional[str] = None) -> WarmPool:  # noqa: F811
        """Get a warm pool by name."""
        return self._private_sdk.get(name, cloud)

    @sdk_docs(doc_py_example=_LIST_EXAMPLE, arg_docstrings=_LIST_DOCSTRINGS)
    def list(self, cloud: Optional[str] = None) -> List[WarmPool]:  # noqa: F811
        """List a cloud's warm pools, newest first."""
        return self._private_sdk.list(cloud)

    @sdk_docs(doc_py_example=_HOSTS_EXAMPLE, arg_docstrings=_HOSTS_DOCSTRINGS)
    def hosts(self, name: str, cloud: Optional[str] = None) -> List[WarmPoolHost]:  # noqa: F811
        """List a warm pool's host VMs, oldest first."""
        return self._private_sdk.hosts(name, cloud)

    @sdk_docs(doc_py_example=_DELETE_EXAMPLE, arg_docstrings=_DELETE_DOCSTRINGS)
    def delete(self, name: str, cloud: Optional[str] = None) -> None:  # noqa: F811
        """Delete a warm pool. Its idle hosts are terminated, and busy ones once their node ends."""
        return self._private_sdk.delete(name, cloud)
