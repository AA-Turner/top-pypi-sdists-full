# guardianhub_sdk/agents/hydrate_specialist_container.py

from fastapi import Request, Header, HTTPException
from guardianhub.services import TenantContainerRegistry, ServiceFlavor, ServiceContainer
from guardianhub import get_logger
from guardianhub.agents.auth import authorize_request

logger = get_logger(__name__)


class SpecialistContainerHydrator:
    @staticmethod
    async def load_tenant_container(
            request: Request,
            # 🎯 Force dependency injection to grab the header directly
            x_tenant_id: str = Header(..., alias="X-Tenant-ID")
    ) -> ServiceContainer:

        if not x_tenant_id:
            raise HTTPException(status_code=400, detail="X-Tenant-ID header is required.")

        # 🛡️ Caller must be a valid user/agent of this tenant, and the tenant must be subscribed
        # to this agent (AGENT_AUTH_MODE: off | warn | enforce — see guardianhub/agents/auth.py)
        await authorize_request(request, x_tenant_id)

        # Hydrate & Store
        try:
            container = await TenantContainerRegistry.get_container(
                tenant_id=x_tenant_id,
                flavors=[ServiceFlavor.CORE, ServiceFlavor.KNOWLEDGE, ServiceFlavor.WORKFLOW]
            )

            # Populate state so endpoints have access
            request.state.tenant_id = x_tenant_id
            request.state.container = container
            return container

        except Exception as e:
            logger.error(f"❌ Failed to hydrate container for {x_tenant_id}: {str(e)}")
            raise HTTPException(status_code=500, detail="Container hydration failed")