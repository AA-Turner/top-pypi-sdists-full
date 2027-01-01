"""Optional token statistics shared by cross-protocol codecs."""


def counts(value, *names: str) -> dict:
    """Missing/null/empty counts stay unknown; reject other invalid statistics."""
    if value is None or value == "":
        value = {}
    if not isinstance(value, dict):
        raise ValueError("Invalid upstream usage.")
    result = {}
    for name in names:
        count = value.get(name)
        if count == "":
            count = None
        if count is not None and (type(count) is not int or count < 0):
            raise ValueError("Invalid upstream token count.")
        result[name] = count
    return result


def total(*values: int | None) -> int | None:
    return sum(value for value in values if value is not None) if all(value is not None for value in values) else None


def merge(previous: dict | None, observed: dict | None) -> dict | None:
    """A later empty statistic must not erase a count already delivered by the model."""
    if observed is None:
        return previous
    return {key: value if value is not None else (previous or {}).get(key)
            for key, value in {**(previous or {}), **observed}.items()}
