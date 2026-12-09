"""Methods a workflow base class can define for the SDK to call, e.g. the triggers plugin's Subscriber."""

# () -> None, once the entrypoint returns (not when it raises or continues as new).
ENTRYPOINT_RETURNED_HOOK = "_wf_on_entrypoint_returned"
# () -> dict, put in the next run's input on every continue-as-new, by the worker's context interceptor.
CARRIED_STATE_HOOK = "_wf_carried_state"
# (dict) -> None, given what the previous run carried ({} if nothing) before the entrypoint runs.
RESTORE_CARRIED_STATE_HOOK = "_wf_restore_carried_state"
