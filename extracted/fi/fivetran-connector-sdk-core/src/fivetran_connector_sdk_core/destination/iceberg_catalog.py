"""What DuckDB's iceberg extension cannot reach in an Iceberg REST catalog, read and written over the catalog's own API.

A table records its primary key in two places: the key columns are *required*, and their field ids are listed in the schema's
`identifier-field-ids`. The extension creates required columns when a `CREATE TABLE` says `NOT NULL`, but it never sets
identifier-field-ids, it drops them whenever it changes a table's schema, and it reports every column as nullable, so neither
half can be read or written through the connection the destination already has. A namespace's properties are out of its reach too.

Everything here goes straight to the catalog DuckDB is attached to, with the credentials the destination was given, and uses the
calls the Iceberg REST specification defines: load a table, commit an update to it, and read and update a namespace's properties.
"""
import json
import time
from typing import NamedTuple, Optional

import requests

from fivetran_connector_sdk_core.destination.destination_config import CatalogSettings
from fivetran_connector_sdk_core.errors import SdkException

TIMEOUT_SECONDS = 60
# A call that only reads is made again, with a longer wait each time, when the catalog cannot be reached or says it is busy.
ATTEMPTS = 3
BACKOFF_SECONDS = 1.0
RETRIED_STATUSES = (429, 502, 503, 504)


def damaged_table_message(table: str) -> str:
    """What a 503 for one table says: the catalog is up, since it answered for the table, but cannot read the file that describes it."""
    return (f"the Iceberg catalog could not load table '{table}' (HTTP 503). The table's metadata file in the storage may be damaged or "
            f"missing: restore it, or drop the table in the catalog and sync again. If the catalog itself is unavailable, try again later.")


class TableKeys(NamedTuple):
    """How a table records its primary key.

    `required` is the key itself: Iceberg cannot make an existing column required, so a required column is one that was a key when
    the table was created, and stays one. `identifiers` is the same set as identifier-field-ids, which DuckDB wipes on every schema
    change, so it only says whether they are due again.
    """
    required: list
    identifiers: list


class IcebergCatalog:
    def __init__(self, settings: CatalogSettings, session: Optional[requests.Session] = None):
        self._settings = settings
        self._session = session or requests.Session()
        self._token: Optional[str] = None
        self._prefix: Optional[str] = None

    def close(self) -> None:
        self._session.close()

    def table_keys(self, namespace: str, table: str) -> TableKeys:
        """Which columns the table holds as required, and which it names as identifier fields."""
        schema = self._current_schema(self._load_table(namespace, table))
        identifier_ids = schema.get("identifier-field-ids") or []
        return TableKeys(required=[field["name"] for field in schema["fields"] if field.get("required")],
                         identifiers=[field["name"] for field in schema["fields"] if field["id"] in identifier_ids])

    def set_identifier_fields(self, namespace: str, table: str, columns: list) -> None:
        """Names the columns as the table's identifier fields and leaves the rest of the schema as it is.

        The schema is added again with the ids filled in rather than edited in place, which is the only way the specification
        offers to change one. Both requirements make the commit fail instead of overwriting a schema someone else changed since it
        was read.
        """
        metadata = self._load_table(namespace, table)
        schema = self._current_schema(metadata)
        by_name = {field["name"]: field["id"] for field in schema["fields"]}
        missing = [name for name in columns if name not in by_name]
        if missing:
            raise SdkException(f"cannot mark {missing} as identifier fields of table '{table}': not in its schema")
        identifiers = [by_name[name] for name in columns]
        if set(identifiers) == set(schema.get("identifier-field-ids") or []):
            return  # nothing to change, and a catalog that sees a schema it already has adds nothing, so "the schema just added" fails
        updated = {**schema, "schema-id": metadata["current-schema-id"] + 1, "identifier-field-ids": identifiers}
        self._post(self._table_url(namespace, table), {
            "requirements": [
                {"type": "assert-table-uuid", "uuid": metadata["table-uuid"]},
                {"type": "assert-current-schema-id", "current-schema-id": metadata["current-schema-id"]},
            ],
            # -1 is how the specification says "the schema this update just added", whose id the catalog assigns.
            "updates": [{"action": "add-schema", "schema": updated}, {"action": "set-current-schema", "schema-id": -1}],
        }, f"update table '{table}'")

    def tables_at(self, namespace: str, location: str) -> list:
        """The tables of the namespace that are kept in this folder. It is asked only to explain a refusal, so a table that cannot be
        loaded is left out rather than failing the question."""
        found, token = [], None
        while True:
            params = {"pageToken": token} if token else None
            attempted = f"list the tables of namespace '{namespace}'"
            response = self._send(lambda headers, params=params: self._session.get(
                f"{self._namespace_url(namespace)}/tables", headers=headers, params=params, timeout=TIMEOUT_SECONDS), attempted)
            listed = self._json(response, attempted)
            for identifier in listed.get("identifiers") or []:
                try:
                    metadata = self._load_table(namespace, identifier["name"])
                except SdkException:
                    continue
                if (metadata.get("location") or "").rstrip("/") == location.rstrip("/"):
                    found.append(identifier["name"])
            token = listed.get("next-page-token")
            if not token:
                return found

    def namespace_exists(self, namespace: str) -> bool:
        response = self._send(lambda headers: self._session.get(self._namespace_url(namespace), headers=headers,
                                                                timeout=TIMEOUT_SECONDS), f"read namespace '{namespace}'")
        if response.status_code == 404:
            return False
        self._json(response, f"read namespace '{namespace}'")
        return True

    def namespace_property(self, namespace: str, key: str) -> Optional[str]:
        """The value of a property of the namespace, or None if it has none."""
        response = self._send(lambda headers: self._session.get(self._namespace_url(namespace), headers=headers,
                                                                timeout=TIMEOUT_SECONDS), f"read namespace '{namespace}'")
        properties = self._json(response, f"read namespace '{namespace}'").get("properties") or {}
        return properties.get(key)

    def set_namespace_property(self, namespace: str, key: str, value: Optional[str]) -> None:
        """Sets the property, or removes it if `value` is None."""
        self._post(self._namespace_url(namespace) + "/properties",
                   {"updates": {} if value is None else {key: value}, "removals": [key] if value is None else []},
                   f"update namespace '{namespace}'")

    def _load_table(self, namespace: str, table: str) -> dict:
        response = self._send(lambda headers: self._session.get(self._table_url(namespace, table), headers=headers,
                                                                timeout=TIMEOUT_SECONDS), f"load table '{table}'")
        if response.status_code == 503:
            raise SdkException(damaged_table_message(table))
        return self._json(response, f"load table '{table}'")["metadata"]

    def _post(self, url: str, body: dict, attempted: str) -> dict:
        payload = json.dumps(body)
        # Not repeated: a commit whose answer was lost may have been made, and making it again would conflict with itself.
        response = self._send(lambda headers: self._session.post(
            url, headers={**headers, "Content-Type": "application/json"}, data=payload, timeout=TIMEOUT_SECONDS), attempted, repeat=False)
        return self._json(response, attempted)

    def _send(self, call, attempted: str, repeat: bool = True):
        """Makes a call, granting a fresh token and trying once more if the catalog refuses the one it was given.

        A granted token does not last the sync (Polaris issues them by the hour), this catalog is held for the whole of it, and
        DuckDB's connection renews its own separately. Rather than track an expiry the catalog need not report, an expired token is
        recognised from being refused. A token given in the settings is not asked for again, because there is nowhere to ask.
        `repeat` says whether the call may be made again when the catalog cannot be reached (see `_attempt`).
        """
        response = self._attempt(lambda: call(self._headers()), attempted, repeat)
        if response.status_code == 401 and self._settings.token is None:
            self._token = None
            response = self._attempt(lambda: call(self._headers()), attempted, repeat)
        return response

    def _attempt(self, call, attempted: str, repeat: bool):
        """Makes the call. A catalog that cannot be reached is an `SdkException` that says what was attempted, not a `requests`
        error with a stack of its own. A call that only reads (`repeat`) is made again, up to ATTEMPTS times with a wait that
        doubles, when the catalog cannot be reached, times out, or answers that it is busy or unavailable."""
        for attempt in range(1, ATTEMPTS + 1):
            last = attempt == ATTEMPTS or not repeat
            try:
                response = call()
            except requests.RequestException as e:
                if last:
                    raise SdkException(f"the Iceberg catalog could not {attempted}: {self._redacted(str(e))}") from None  # the cause holds the unredacted text
            else:
                if response.status_code not in RETRIED_STATUSES or last:
                    return response
            time.sleep(BACKOFF_SECONDS * 2 ** (attempt - 1))

    def _namespace_url(self, namespace: str) -> str:
        prefix = self._catalog_prefix()
        return f"{self._settings.uri}/v1/{prefix + '/' if prefix else ''}namespaces/{requests.utils.quote(namespace, safe='')}"

    def _table_url(self, namespace: str, table: str) -> str:
        return f"{self._namespace_url(namespace)}/tables/{requests.utils.quote(table, safe='')}"

    @staticmethod
    def _current_schema(metadata: dict) -> dict:
        current = metadata["current-schema-id"]
        for schema in metadata["schemas"]:
            if schema["schema-id"] == current:
                return schema
        raise SdkException(f"the Iceberg catalog returned no schema with id {current}")

    def _catalog_prefix(self) -> str:
        """The path segment the catalog wants its warehouse addressed by, or "" if it wants none.

        A catalog is free to route a warehouse under another name, and Polaris does, so it is asked rather than assumed. What the
        catalog overrides wins over what it defaults to, and a catalog that names no prefix, or an empty one, is addressed without
        one (`/v1/namespaces/...`), as the Iceberg REST specification has it.
        """
        if self._prefix is None:
            response = self._send(lambda headers: self._session.get(
                f"{self._settings.uri}/v1/config", params={"warehouse": self._settings.warehouse}, headers=headers,
                timeout=TIMEOUT_SECONDS), "read the catalog's configuration")
            config = self._json(response, "read the catalog's configuration")
            overrides, defaults = config.get("overrides") or {}, config.get("defaults") or {}
            self._prefix = (overrides["prefix"] if "prefix" in overrides else defaults.get("prefix")) or ""
        return self._prefix

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._access_token()}"}

    def _access_token(self) -> str:
        """The token from the settings, or one granted for the same client credentials DuckDB's connection signs in with."""
        if self._settings.token is not None:
            return self._settings.token
        if self._token is None:
            form = {"grant_type": "client_credentials", "client_id": self._settings.client_id,
                    "client_secret": self._settings.client_secret}
            if self._settings.scope is not None:
                form["scope"] = self._settings.scope
            response = self._attempt(lambda: self._session.post(self._settings.token_url, data=form, timeout=TIMEOUT_SECONDS),
                                     "get an access token", repeat=True)
            self._token = self._json(response, "get an access token")["access_token"]
        return self._token

    def _json(self, response: requests.Response, attempted: str) -> dict:
        """The body of the response, or an error that says what the catalog was asked to do and what it said.

        The body is included because a catalog's own message ('namespace does not exist', an expired credential) says far more
        than the status code does, and cut short because some send a stack trace. A credential of ours in it is replaced, in the whole
        text before it is cut, so that no piece of one is left at the cut.
        """
        if response.status_code >= 300:
            raise SdkException(f"the Iceberg catalog could not {attempted}: HTTP {response.status_code} {self._redacted(response.text)[:500]}")
        try:
            return response.json()
        except ValueError:
            raise SdkException(f"the Iceberg catalog could not {attempted}: its answer was not JSON ({self._redacted(response.text)[:200]})")

    def _redacted(self, text: str) -> str:
        for secret in (self._settings.token, self._settings.client_secret, self._token):
            if secret:
                text = text.replace(secret, "***")
        return text
