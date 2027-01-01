"""AMS response models sourced from the public OpenAPI contract."""

# The currently documented keys are ``public`` and ``orchestrator``; AMS may
# add new groups because its OpenAPI response is a string-to-string-list map.
type AmsApplicationAgentsResponse = dict[str, list[str]]
