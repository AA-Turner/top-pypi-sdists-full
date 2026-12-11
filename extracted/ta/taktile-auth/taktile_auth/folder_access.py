import re
import typing as t
import uuid

from taktile_auth._logging import get_logger
from taktile_auth.constants import NULL_RESOURCE_ARG, normalize_resource_arg
from taktile_auth.enums import Action
from taktile_auth.exceptions import InsufficientRightsException
from taktile_auth.parser import RESOURCES

if t.TYPE_CHECKING:  # pragma: no cover
    from taktile_auth.schemas.token import TaktileIdToken

logger = get_logger()

FOLDER_ARG = "flow_folder_id"


def _grant_matches(granted: str, queried: str) -> bool:
    """The containment rule of `Resource.__contains__`, for one arg."""
    return bool(re.fullmatch(granted.replace("*", ".*"), queried))


def _is_uuid4(value: str) -> bool:
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return False
    return parsed.version == 4 and str(parsed) == value.lower()


class FolderAccess:
    """The folders a token holds an action on, for a resource with a `flow_folder_id` arg.

    An `assert_access` query names one folder, and a `*` query only matches a `*` grant, so it
    cannot answer "on which folders?" or "on any folder?". This reads the token's grants instead:
    `*` means every folder (and `null`), `null` the items in no folder, and a UUID4 one folder.
    Any other value is logged and ignored, as services do, so it never widens access.
    """

    def __init__(self, granted_folders: t.Iterable[str]) -> None:
        self._includes_all_folders = False
        self._includes_null_folder = False
        explicit_folder_ids: t.Set[uuid.UUID] = set()
        for folder in granted_folders:
            if folder == "*":
                self._includes_all_folders = True
                self._includes_null_folder = True
            elif folder == NULL_RESOURCE_ARG:
                self._includes_null_folder = True
            elif _is_uuid4(folder):
                explicit_folder_ids.add(uuid.UUID(folder))
            else:
                logger.error(f"Ignoring unrecognized {FOLDER_ARG} grant value: {folder!r}")
        self._explicit_folder_ids = explicit_folder_ids

    @classmethod
    def from_token(
        cls,
        token: "TaktileIdToken",
        *,
        resource_name: str,
        action: t.Union[Action, str],
        org_id: t.Any,
        ws_id: t.Any,
        fallback_permissions: t.Optional[t.List[str]] = None,
        **resource_args: t.Any,
    ) -> "FolderAccess":
        """Folders on which `token` holds `action` on `resource_name` in the workspace.

        `resource_args` must give every arg of the resource other than `org_id`, `ws_id` and
        `flow_folder_id`, e.g. `env="*"` for View or `env="sandbox"` for Use on `folder_connection`.
        A missing arg raises ValueError: queried as `*`, it would match only `*` grants and silently
        miss the per-env ones. A token that holds any of `fallback_permissions` counts as holding
        every folder: pass the old workspace-wide permission here while services still accept it
        next to the folder check.
        """
        resource = RESOURCES.get(resource_name)
        if resource is None or FOLDER_ARG not in resource.args:
            raise ValueError(f"{resource_name!r} is not a resource with a {FOLDER_ARG} arg")
        query = {"org_id": org_id, "ws_id": ws_id, **resource_args}
        unknown = set(query) - set(resource.args)
        if unknown or FOLDER_ARG in query:
            raise ValueError(f"invalid args for {resource_name!r}: {sorted(unknown | (set(query) & {FOLDER_ARG}))}")
        missing = set(resource.args) - set(query) - {FOLDER_ARG}
        if missing:
            raise ValueError(f"missing args for {resource_name!r}: {sorted(missing)}")
        queried = {key: normalize_resource_arg(str(value)) for key, value in query.items()}
        action = Action(action)
        folders: t.Set[str] = set()
        for role in token.auth_roles:
            for permission in role.get_all_permissions():
                if permission.resource_name != resource_name or action not in permission.actions:
                    continue
                grant = permission.resource.dict()
                if all(_grant_matches(grant[key], queried[key]) for key in grant if key != FOLDER_ARG):
                    folders.add(grant[FOLDER_ARG])
        if fallback_permissions and "*" not in folders:
            # one metered decision for all fallbacks, like any other access check
            try:
                token.assert_any_access(fallback_permissions)
            except InsufficientRightsException:
                pass
            else:
                folders.add("*")
        return cls(folders)

    def includes_any_folder(self) -> bool:
        """Whether the action is held on at least one folder (or on `null`)."""
        return self._includes_all_folders or self._includes_null_folder or bool(self._explicit_folder_ids)

    def includes_all_folders(self) -> bool:
        return self._includes_all_folders

    def includes_null_folder(self) -> bool:
        return self._includes_null_folder

    def get_explicit_folder_ids(self) -> t.Optional[t.Set[uuid.UUID]]:
        """The folders granted one by one, or None when every folder is granted."""
        return None if self._includes_all_folders else set(self._explicit_folder_ids)

    def includes_folder(self, folder_id: t.Optional[t.Union[uuid.UUID, str]]) -> bool:
        """Whether the action is held on `folder_id`; None (or `null`) is the no-folder case."""
        if folder_id is None or normalize_resource_arg(str(folder_id)) == NULL_RESOURCE_ARG:
            return self._includes_null_folder
        if self._includes_all_folders:
            return True
        folder = str(folder_id)
        return _is_uuid4(folder) and uuid.UUID(folder) in self._explicit_folder_ids
