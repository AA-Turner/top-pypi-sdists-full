class TraceOutputError(ValueError):
    """Input that would break the Agent Trace Output Rules.

    Messages name fields and ids only, never source content, so they are safe to log.
    """
