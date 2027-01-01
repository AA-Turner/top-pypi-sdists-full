"""
Knowledge Bases module for managing knowledge repositories in the xpander.ai platform.

Deprecated: knowledge bases are replaced by the Company Brain. Use
`xpander_sdk.Brain` (collections, documents, brains and `ask`) for new work;
see `modules/brain/README.md` for the call-by-call migration table.

This module keeps working: it calls the knowledge base routes, which the
platform now serves from the brain for knowledge bases that moved into one.
"""

import warnings
from typing import List, Optional

from httpx import HTTPStatusError

from xpander_sdk.consts.api_routes import APIRoute
from xpander_sdk.core.module_base import ModuleBase
from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.exceptions.module_exception import ModuleException
from xpander_sdk.models.configuration import Configuration
from xpander_sdk.modules.knowledge_bases.sub_modules.knowledge_base import KnowledgeBase
from xpander_sdk.utils.cache import backend_config_cache, scope_token
from xpander_sdk.utils.event_loop import run_sync

KNOWLEDGE_BASES_DEPRECATION = (
    "xpander_sdk.KnowledgeBases is deprecated: knowledge bases are replaced by the "
    "Company Brain. Use xpander_sdk.Brain (collections, documents, ask); the "
    "migration table is in the SDK's docs/KNOWLEDGE.md."
)

_deprecation_warned = False


def warn_knowledge_bases_deprecated(stacklevel: int = 3) -> None:
    """Emit the knowledge bases DeprecationWarning, once per process."""
    global _deprecation_warned
    if _deprecation_warned:
        return
    _deprecation_warned = True
    warnings.warn(
        KNOWLEDGE_BASES_DEPRECATION, DeprecationWarning, stacklevel=stacklevel
    )


class KnowledgeBases(ModuleBase):
    """
    Main module for managing knowledge bases in xpander.ai.

    .. deprecated::
        Knowledge bases are replaced by the Company Brain. Use
        :class:`xpander_sdk.Brain` instead: `create_collection` for `create`,
        `list_collections` / `get_collection` for `list` / `get`,
        `upload_document` for `add_documents` and `ask` for `search`.
        Constructing this class emits a DeprecationWarning once per process.
        Existing code keeps working.

    This class provides methods for listing, creating, and retrieving knowledge
    bases associated with AI agents in the xpander.ai platform. Both asynchronous
    and synchronous versions are offered to accommodate different integration needs.

    The module follows the singleton pattern inherited from ModuleBase, ensuring
    consistent configuration across all operations.

    Example:
        >>> knowledge_bases = KnowledgeBases()
        >>> kb_list = knowledge_bases.list()
        >>> specific_kb = knowledge_bases.get(knowledge_base_id="kb123")
    """

    def __new__(
        cls, configuration: Optional[Configuration] = None, *, _warn: bool = True
    ):
        return super().__new__(cls, configuration)

    def __init__(
        self, configuration: Optional[Configuration] = None, *, _warn: bool = True
    ):
        """
        Initialize the KnowledgeBases module.

        Args:
            configuration (Optional[Configuration]): SDK configuration. If None,
                will use default configuration from environment variables.
            _warn (bool): Internal. False skips the deprecation warning, for the
                SDK's own agent runtime, which still reads an agent's knowledge
                bases.
        """
        if _warn:
            warn_knowledge_bases_deprecated()
        super().__init__(configuration)

    async def alist(self) -> List[KnowledgeBase]:
        """
        Asynchronously list all available knowledge bases.

        Retrieves a list of all knowledge bases accessible to the current
        user/organization, providing essential information for exploration and management.

        Returns:
            List[KnowledgeBase]: List of knowledge base summary objects.

        Raises:
            ModuleException: If the API request fails or returns an error.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> kb_list = await knowledge_bases.alist()
            >>> for kb in kb_list:
            ...     print(f"Knowledge Base: {kb.name} (ID: {kb.id})")
        """
        try:
            client = APIClient(configuration=self.configuration)
            kbs = await client.make_request(path=APIRoute.ListKnowledgeBases)
            return [KnowledgeBase(**kb, configuration=self.configuration) for kb in kbs]
        except Exception as e:
            if isinstance(e, HTTPStatusError):
                raise ModuleException(e.response.status_code, e.response.text)
            raise ModuleException(500, f"Failed to list knowledge bases - {str(e)}")

    def list(self) -> List[KnowledgeBase]:
        """
        Synchronously list all available knowledge bases.

        This is the synchronous version of alist(). It internally calls the
        asynchronous method and waits for completion.

        Returns:
            List[KnowledgeBase]: List of knowledge base summary objects.

        Raises:
            ModuleException: If the API request fails or returns an error.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> kb_list = knowledge_bases.list()
            >>> print(f"Found {len(kb_list)} knowledge bases")
        """
        return run_sync(self.alist())

    async def aget(self, knowledge_base_id: str) -> KnowledgeBase:
        """
        Asynchronously retrieve a specific knowledge base by ID.

        Loads and returns a full KnowledgeBase object with detailed configuration
        and capabilities using the provided knowledge base ID.

        Args:
            knowledge_base_id (str): Unique identifier of the knowledge base to retrieve.

        Returns:
            KnowledgeBase: Complete knowledge base object.

        Raises:
            ModuleException: If the knowledge base is not found or access is denied.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> kb = await knowledge_bases.aget(knowledge_base_id="kb123")
            >>> print(f"Loaded knowledge base: {kb.name}")
        """
        try:
            client = APIClient(configuration=self.configuration)
            # Cached: KB metadata is read-mostly, keyed by tenant scope + kb id.
            kb = await backend_config_cache.get_or_fetch(
                f"kb_details:{scope_token(self.configuration)}:{knowledge_base_id}",
                lambda: client.make_request(
                    path=APIRoute.GetKnowledgeBaseDetails.format(
                        knowledge_base_id=knowledge_base_id
                    )
                ),
            )
            return KnowledgeBase(**kb, configuration=self.configuration)
        except Exception as e:
            if isinstance(e, HTTPStatusError):
                raise ModuleException(e.response.status_code, e.response.text)
            raise ModuleException(500, f"Failed to get knowledge base - {str(e)}")

    def get(self, knowledge_base_id: str) -> KnowledgeBase:
        """
        Synchronously retrieve a specific knowledge base by ID.

        This is the synchronous version of aget(). It internally calls the
        asynchronous method and waits for completion.

        Args:
            knowledge_base_id (str): Unique identifier of the knowledge base to retrieve.

        Returns:
            KnowledgeBase: Complete knowledge base object.

        Raises:
            ModuleException: If the knowledge base is not found or access is denied.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> kb = knowledge_bases.get(knowledge_base_id="kb123")
            >>> details = kb.details()
        """
        return run_sync(self.aget(knowledge_base_id))

    async def acreate(
        self, name: str, description: Optional[str] = ""
    ) -> KnowledgeBase:
        """
        Asynchronously create a new knowledge base.

        Creates a new knowledge base in the xpander.ai platform with the specified
        name and description.

        Args:
            name (str): The name of the new knowledge base.
            description (Optional[str]): A brief description of the knowledge base.

        Returns:
            KnowledgeBase: Newly created knowledge base object.

        Raises:
            ModuleException: If knowledge base creation fails due to API problems or configuration errors.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> new_kb = await knowledge_bases.acreate(
            ...     name="New Knowledge Base",
            ...     description="A demo knowledge base for testing"
            ... )
            >>> print(f"Created knowledge base: {new_kb.id}")
        """
        try:
            client = APIClient(configuration=self.configuration)
            created_kb = await client.make_request(
                path=APIRoute.CreateKnowledgeBase,
                method="POST",
                payload={
                    "name": name,
                    "description": description,
                },
            )
            return KnowledgeBase(**created_kb, configuration=self.configuration)
        except Exception as e:
            if isinstance(e, HTTPStatusError):
                raise ModuleException(e.response.status_code, e.response.text)
            raise ModuleException(500, f"Failed to create knowledge base - {str(e)}")

    def create(self, name: str, description: Optional[str] = "") -> KnowledgeBase:
        """
        Synchronously create a new knowledge base.

        This is the synchronous version of acreate(). It internally calls the
        asynchronous method and waits for completion.

        Args:
            name (str): The name of the new knowledge base.
            description (Optional[str]): A brief description of the knowledge base.

        Returns:
            KnowledgeBase: Newly created knowledge base object.

        Raises:
            ModuleException: If knowledge base creation fails due to API problems or configuration errors.

        Example:
            >>> knowledge_bases = KnowledgeBases()
            >>> new_kb = knowledge_bases.create(
            ...     name="New Knowledge Base",
            ...     description="A demo knowledge base for testing"
            ... )
            >>> print(f"Created knowledge base: {new_kb.id}")
        """
        return run_sync(self.acreate(name=name, description=description))
