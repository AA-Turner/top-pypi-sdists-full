"""The writes behind ``cmpnd.Client``'s provider methods.

Each function takes the Client's transport and calls the route `cmpnd providers` calls,
under the same rule: an org owner, or a key with the ``credentials:write`` permission.
The platform refuses anyone else with a 403, and the refusal reaches the caller as
``cmpnd`` raised it.

A key is a Python argument here, where the CLI reads it from the terminal. The CLI
keeps a key out of argv because argv lands in shell history, ``ps`` output and CI
logs. A Python argument reaches none of those, as ``cmpnd.Client(api_key=)`` already
shows. No function here puts the key in a return value, an error or a log.
"""

from __future__ import annotations

import difflib
import typing
import urllib.parse

from . import _http, _provider_types, credentials

_ROUTE = "/api/v1/org/credentials"


def _key(api_key: object, where: str) -> str:
    # The refusal names the type and never the value: the value may be a real key.
    if not isinstance(api_key, str) or not api_key.strip():
        shown = "an empty string" if isinstance(api_key, str) else f"a {type(api_key).__name__}"
        raise TypeError(f"{where} takes api_key=, the provider's key, as a non-empty string (got {shown}).")
    return api_key.strip()


def _name(provider: object, where: str) -> str:
    if isinstance(provider, credentials.Provider):
        return provider.name
    if isinstance(provider, str) and provider.strip():
        return provider.strip()
    raise TypeError(f"{where} takes a provider's name, such as 'openai', or a cmpnd.Provider (got {provider!r})")


def add(
    transport: typing.Any,
    name: object,
    *,
    type_name: str | None,
    api_key: object,
    base_url: str | None,
    region: str | None,
    model_list_protocol: str | None = None,
    force: object = False,
) -> credentials.Provider:
    where = "cmpnd.Client.add_provider"
    if not isinstance(name, str):
        raise TypeError(f"{where} takes the provider's name as a string, such as 'openai' (got {name!r})")
    try:
        body = _provider_types.seal_body(
            name,
            type_name=type_name,
            base_url=base_url,
            region=region,
            model_list_protocol=model_list_protocol,
            spelling=_provider_types.CLIENT_SPELLING,
        )
    except _provider_types.ProviderTypeError as err:
        raise ValueError(f"{where}: {err}") from None
    implied = not model_list_protocol and "model_list_protocol" in body
    body["api_key"] = _key(api_key, where)
    if force is not True and force is not False:
        raise TypeError(f"{where} takes force=True or force=False")
    if not force and any(provider.name == body["name"] for provider in credentials._list(transport)):
        raise ValueError(
            f"provider {body['name']!r} already exists. Pass force=True to replace it, "
            "or use client.rotate_provider_key() to change only its key."
        )
    if not force:
        body["create_only"] = True
    post_seal(transport, body, implied=implied)
    return credentials._get(body["name"], lambda: transport, where)


def post_seal(transport: typing.Any, body: dict[str, typing.Any], *, implied: bool) -> typing.Any:
    """Post a seal body and answer serve's answer.

    A server that predates model list protocols refuses the field by name. When the SDK
    implied the field rather than the caller stating it, the seal goes again without it,
    so adding an OpenAI-compatible provider still works against that server.
    """
    try:
        return transport.post(_ROUTE, json=body)
    except _http.ApiError as err:
        if not (implied and err.status_code == 400 and 'unknown field "model_list_protocol"' in str(err)):
            raise
    return transport.post(_ROUTE, json={k: v for k, v in body.items() if k != "model_list_protocol"})


def set_model_list_protocol(transport: typing.Any, provider: object, protocol: object) -> dict[str, typing.Any]:
    where = "cmpnd.Client.set_provider_model_list_protocol"
    name = _name(provider, where)
    if protocol not in _provider_types.MODEL_LIST_PROTOCOLS:
        raise ValueError(
            f"{where}: {protocol!r} is not a model list protocol; the model list protocols are "
            f"{', '.join(_provider_types.MODEL_LIST_PROTOCOLS)}."
        )
    answer = transport.put(
        f"{_ROUTE}/{urllib.parse.quote(name, safe='')}/model-list-protocol", json={"model_list_protocol": protocol}
    )
    return answer if isinstance(answer, dict) else {"name": name, "model_list_protocol": protocol}


def rotate_key(transport: typing.Any, provider: object, *, api_key: object) -> credentials.Provider:
    where = "cmpnd.Client.rotate_provider_key"
    name = _name(provider, where)
    key = _key(api_key, where)
    _listed(transport, name)
    body = _provider_types.rotation_body(name)
    body["api_key"] = key
    transport.post(_ROUTE, json=body)
    return credentials._get(name, lambda: transport, where)


def set_default(transport: typing.Any, provider: object) -> None:
    name = _name(provider, "cmpnd.Client.set_default_provider")
    _listed(transport, name)
    transport.put(f"{_ROUTE}/default", json={"name": name})


def clear_default(transport: typing.Any) -> None:
    transport.delete(f"{_ROUTE}/default")


def remove(transport: typing.Any, provider: object) -> None:
    name = _name(provider, "cmpnd.Client.remove_provider")
    # `target` too, so a server that predates names removes the same provider.
    transport.delete(_ROUTE, json={"kind": "lm", "name": name, "target": name})


def _listed(transport: typing.Any, name: str) -> dict[str, typing.Any]:
    """The provider's whole record from the listing, or :class:`cmpnd.ProviderNotFound`."""
    answer = transport.get(_ROUTE) or {}
    items = answer.get("credentials") if isinstance(answer, dict) else None
    held = [i for i in items or [] if isinstance(i, dict) and i.get("kind", "lm") == "lm"]
    for item in held:
        if (item.get("name") or item.get("target")) == name:
            return item
    names = sorted(str(i.get("name") or i.get("target")) for i in held)
    close = difflib.get_close_matches(name, names, n=1, cutoff=0.5)
    raise credentials.ProviderNotFound(name, names, close[0] if close else None)
