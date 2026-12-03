import base64
import re
import typing as t
import uuid

from pydantic import BaseModel

from taktile_auth.constants import NULL_RESOURCE_ARG
from taktile_auth.parser import ROLES

_UNENCODED_IDS = ("*", NULL_RESOURCE_ARG)
_HEX_UUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
# The last character holds the final two bits of the UUID, so only these four are canonical.
_BASE64URL_UUID = re.compile(r"[A-Za-z0-9_-]{21}[AQgw]")


class LocalRoles(BaseModel):
    o: t.List[str] = []
    w: t.List[str] = []
    r: t.Dict[str, t.List[str]] = {}

    class Config:
        extra = "forbid"


def _level(role_name: str) -> t.Optional[str]:
    args = ROLES[role_name].args
    if args[:2] == ["org_id", "ws_id"]:
        return {2: "w", 3: "r"}.get(len(args))
    return "o" if args == ["org_id"] else None


def _known(names: t.Iterable[str], level: str) -> t.Iterator[str]:
    for name in names:
        if name not in ROLES:
            continue
        if _level(name) != level:
            raise ValueError(f"role {name} does not belong in local_roles.{level}")
        yield name


def _decode_resource_id(value: str) -> str:
    if value in _UNENCODED_IDS:
        return value
    if _HEX_UUID.fullmatch(value):
        return value.lower()
    if _BASE64URL_UUID.fullmatch(value):
        return str(uuid.UUID(bytes=base64.urlsafe_b64decode(value + "==")))
    raise ValueError(f"invalid resource id {value!r}")


def _encode_resource_id(value: str) -> str:
    if value in _UNENCODED_IDS:
        return value
    return base64.urlsafe_b64encode(uuid.UUID(value).bytes).rstrip(b"=").decode()


def expand_local_roles(local_roles: t.Any, *, org_id: str, ws_id: str) -> t.List[str]:
    """The full role strings of a `local_roles` claim.

    Drops a role name that this version does not know. Raises ValueError for a known
    role in the wrong level, so a role that changes level needs readers on the new
    version before a token carries it."""
    for scope_id in (org_id, ws_id):
        if not _HEX_UUID.fullmatch(str(scope_id)):
            raise ValueError(f"invalid scope id {scope_id!r}")
    if not isinstance(local_roles, dict):
        raise ValueError("local_roles must be an object")
    tree = LocalRoles(**local_roles)
    roles = [f"{name}/{org_id}" for name in _known(tree.o, "o")]
    roles += [f"{name}/{org_id},{ws_id}" for name in _known(tree.w, "w")]
    roles += [
        f"{name}/{org_id},{ws_id},{_decode_resource_id(resource_id)}"
        for name in _known(tree.r, "r")
        for resource_id in tree.r[name]
    ]
    return roles


def compact_roles(roles: t.List[str], *, org_id: str, ws_id: str, base64url_ids: bool = False) -> t.Dict[str, t.Any]:
    """The `local_roles` claim for full role strings. Inverse of `expand_local_roles`.

    Raises ValueError for a role that the claim cannot hold: an unknown role, a role
    without an org, or a role of another org or workspace."""
    o: t.List[str] = []
    w: t.List[str] = []
    r: t.Dict[str, t.List[str]] = {}
    for role in dict.fromkeys(roles):
        name, _, args_str = role.partition("/")
        args = args_str.split(",")
        level = _level(name) if name in ROLES else None
        scope = [org_id] if level == "o" else [org_id, ws_id]
        in_scope = level is not None and len(args) == len(ROLES[name].args) and args[: len(scope)] == scope
        if not in_scope:
            raise ValueError(f"cannot write {role} as a local role of {org_id},{ws_id}")
        if level == "o":
            o.append(name)
        elif level == "w":
            w.append(name)
        else:
            resource_id = _decode_resource_id(args[2])
            r.setdefault(name, []).append(_encode_resource_id(resource_id) if base64url_ids else resource_id)
    return {level: names for level, names in (("o", o), ("w", w), ("r", r)) if names}
