"""Map response format descriptors using the flat Responses wire shape."""


def _object(value, allowed: set[str]) -> dict:
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("Unsupported structured output format field.")
    return value


def _flat(value) -> dict:
    value = _object(value, {"type", "name", "description", "schema", "strict"})
    kind = value.get("type")
    if kind in ("text", "json_object") and set(value) == {"type"}:
        return dict(value)
    if kind != "json_schema" or not isinstance(value.get("schema"), dict) or not value.get("name"):
        raise ValueError("Structured output requires a schema object and a name.")
    if (not isinstance(value["name"], str)
            or (value.get("description") is not None and not isinstance(value["description"], str))
            or (value.get("strict") is not None and type(value["strict"]) is not bool)):
        raise ValueError("Invalid structured output format metadata.")
    return dict(value)


def from_chat(value) -> dict | None:
    if value is None:
        return None
    value = _object(value, {"type", "json_schema"})
    if value.get("type") == "json_schema":
        schema = _object(value.get("json_schema"), {"name", "description", "schema", "strict"})
        return _flat({"type": "json_schema", **schema})
    return _flat(value)


def from_responses(text) -> dict | None:
    if text is None:
        return None
    value = _object(text, {"format"}).get("format")
    return _flat(value) if value is not None else None


def from_messages(value) -> dict | None:
    if value is None:
        return None
    value = _object(value, {"type", "schema"})
    if value.get("type") != "json_schema" or not isinstance(value.get("schema"), dict):
        raise ValueError("Messages structured output requires a JSON Schema object.")
    return {"type": "json_schema", "name": "response", "schema": value["schema"], "strict": True}


def to_chat(value: dict) -> dict:
    if value["type"] == "json_schema":
        return {"type": "json_schema", "json_schema": {k: v for k, v in value.items() if k != "type"}}
    return value


def to_messages(value: dict | None) -> dict:
    if value is None or value["type"] == "text":
        return {}
    if value["type"] != "json_schema" or value.get("strict") is not True:
        raise ValueError("Messages structured output requires strict JSON Schema.")
    if value.get("description"):
        raise ValueError("Messages cannot preserve a response format description.")
    return {"output_config": {"format": {"type": "json_schema", "schema": value["schema"]}}}
