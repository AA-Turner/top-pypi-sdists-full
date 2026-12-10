"""Merge-patch diff helpers for OpenAPI models."""

NO_CHANGE = object()


def diff_model(before, after):
    """The smallest merge-patch document that turns ``before`` into ``after``.

    Nested objects merge, so only changed members are emitted; a removed
    member becomes an explicit null. Lists and scalars are replaced whole.
    """
    if isinstance(before, dict) and isinstance(after, dict):
        patch = {}
        for key, value in after.items():
            if key not in before:
                patch[key] = value
                continue
            change = diff_model(before[key], value)
            if change is not NO_CHANGE:
                patch[key] = change
        for key in before:
            if key not in after:
                patch[key] = None
        return patch if patch else NO_CHANGE
    if before != after:
        return after
    return NO_CHANGE
