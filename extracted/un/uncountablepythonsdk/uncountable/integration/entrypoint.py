from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.server import IntegrationServer
from uncountable.integration.webhook_bootstrap import start_webhook_entity_bootstrap


def main() -> None:
    profiles = load_profiles()
    with IntegrationServer(create_db_engine(IntegrationDBService.CRON)) as server:
        start_webhook_entity_bootstrap(profiles)
        server.register_jobs(profiles)
        server.serve_forever()


if __name__ == "__main__":
    main()
