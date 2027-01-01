# Security limits for backup archive extraction
MAX_BACKUP_SIZE = 100 * 1024 * 1024  # 100MB
MAX_ARCHIVE_FILE_SIZE = 100 * 1024 * 1024  # 100MB
MAX_ARCHIVE_TOTAL_SIZE = 500 * 1024 * 1024  # 500MB
MAX_ARCHIVE_FILES = 10000

BUILDER_SERVICE_TOKEN_AUDIENCE = "urn:rasa:builder-service"
BUILDER_AUTH_POLICY_SLOT = "builder_auth_policy"

HEADER_USER_ID = "X-User-Id"
# Studio's proxy names the signed-in user: base64 of JSON with id, name, email.
# Commits made for the request are written as that user.
HEADER_USER_IDENTITY = "X-User-Identity"
HEADER_AGENT_ID = "X-Agent-Id"
# The id Studio links an agent's events to its project by, URL-encoded because
# header values are ASCII. A new agent gets it as its `agent.id`.
HEADER_ASSISTANT_ID = "X-Assistant-Id"
# Names the branch of the agent a request acts on; `main` when absent.
HEADER_BRANCH = "X-Branch"
# Studio's relay token for the model service. Studio sends it so the Copilot
# can evaluate, train and deploy the agent; it is forwarded only to the model
# service and never stored or logged.
HEADER_MODEL_SERVICE_AUTHORIZATION = "X-Model-Service-Authorization"
# Studio's proxy answer to which Git repository the agent goes to and as whom:
# base64 of JSON, or `unavailable`. Carries a credential; never stored or logged.
HEADER_GIT_ACCESS = "X-Git-Access"
# The model-service deployment Studio's Agent Preview is showing for the agent.
HEADER_DEPLOYMENT_ID = "X-Deployment-Id"
