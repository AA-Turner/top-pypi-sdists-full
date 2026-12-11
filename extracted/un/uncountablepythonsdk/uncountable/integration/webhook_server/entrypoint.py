from uncountable.core.environment import get_http_server_port, get_server_env
from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.job_queue import JobQueue
from uncountable.integration.queue_runner.datastore import create_datastore
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.webhook_server.app_factory import create_webhook_app

app = create_webhook_app(
    profiles=load_profiles(),
    job_queue=JobQueue(create_datastore(create_db_engine(IntegrationDBService.RUNNER))),
)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=get_http_server_port(),
        debug=get_server_env() == "playground",
        exclude_patterns=[],
    )
