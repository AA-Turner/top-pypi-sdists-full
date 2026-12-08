import asyncio

from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.server import IntegrationServer
from uncountable.integration.webhook_bootstrap import start_webhook_entity_bootstrap


async def _run() -> None:
    profiles = load_profiles()
    async with IntegrationServer(create_db_engine(IntegrationDBService.CRON)) as server:
        start_webhook_entity_bootstrap(profiles)
        server.register_jobs(profiles)
        await server.serve_forever()


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
