import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_app_embed_token_by_custom_path_response_200_icon import (
        GetAppEmbedTokenByCustomPathResponse200Icon,
    )
    from ..models.get_app_embed_token_by_custom_path_response_200_run_approval import (
        GetAppEmbedTokenByCustomPathResponse200RunApproval,
    )
    from ..models.get_app_embed_token_by_custom_path_response_200_trust_prompt import (
        GetAppEmbedTokenByCustomPathResponse200TrustPrompt,
    )


T = TypeVar("T", bound="GetAppEmbedTokenByCustomPathResponse200")


@_attrs_define
class GetAppEmbedTokenByCustomPathResponse200:
    """
    Attributes:
        raw_app (bool): Raw apps render single-iframe and skip the opaque-viewer indirection and the embed token
            entirely. A sandboxed one may still carry a token here: the viewer-scoped frontend SDK token, which is a
            different credential from the low-code embed token.
        sandbox (bool): Whether the viewer must render the app isolated, because the publisher opted in or because the
            viewer is not a member of the app's workspace. When false the viewer runs the app same-origin with its full
            session.
        token (Union[Unset, None, str]): Scoped token for the app. For sandboxed low-code apps this is the embed token
            handed to the opaque iframe. For a raw app it is the viewer-scoped frontend SDK token, returned only when the
            app is sandboxed, its policy declares frontend_sdk_scopes, and the request carries sdk_consent=true. Absent for
            anonymous viewers and whenever no token is needed.
        expiration (Union[Unset, None, datetime.datetime]): Expiration of the embed token.
        app_path (Union[Unset, None, str]): The resolved app path; the embedder uses it to scope the app's backing
            localStorage per app.
        workspace_id (Union[Unset, None, str]): The resolved workspace; pairs with app_path so apps at the same path in
            different workspaces don't share a localStorage store.
        sdk_scopes (Union[Unset, None, List[str]]): Sandboxed raw apps: scopes the app policy declares for the frontend
            SDK token. Null when the app is unsandboxed, however the policy reads. The viewer renders these in the
            permission prompt; token stays absent until the endpoint is re-called with sdk_consent=true.
        viewer_email (Union[Unset, None, str]): The caller's own email, returned alongside sdk_scopes and trust_prompt
            so the viewer can key its stored answer per person.
        trust_prompt (Union[Unset, None, GetAppEmbedTokenByCustomPathResponse200TrustPrompt]): Set when the app runs
            with this viewer's session and the viewer did not deploy its live version (on the cloud, also when they did):
            the viewer is asked before its code runs, or to open it isolated.
        trust_version (Union[Unset, None, int]): The app version trust_prompt (or its absence) was decided on, when the
            app renders with the viewer's session. The viewer renders that version only, and asks again for any other.
        icon (Union[Unset, GetAppEmbedTokenByCustomPathResponse200Icon]): The icon an app's author picks: a Lucide icon
            on a color, or an uploaded image.
            An image carries `src` where the image itself is sent or read whole (create, update,
            the full get) and `hash` where it is not (the app list, the lite get): the image is
            then at `/apps/icon/{path}?v={hash}`. An update may name an image by `hash` alone to
            set the image the app stores under it: setting a Lucide icon keeps the stored image,
            and removing the icon (`null`) deletes it.
        moved_to (Union[Unset, None, str]): On Windmill Cloud, asked for an anonymous app off the public app domain: the
            domain the app is served from, and nothing else is set.
        run_approval (Union[Unset, None, GetAppEmbedTokenByCustomPathResponse200RunApproval]): Set when the app's
            runnables run as this viewer (Viewer mode, or a raw app's frontend SDK token) and the viewer has yet to approve
            its live version. Read the details and approve through `apps/run_approval`; runs are refused until then.
    """

    raw_app: bool
    sandbox: bool
    token: Union[Unset, None, str] = UNSET
    expiration: Union[Unset, None, datetime.datetime] = UNSET
    app_path: Union[Unset, None, str] = UNSET
    workspace_id: Union[Unset, None, str] = UNSET
    sdk_scopes: Union[Unset, None, List[str]] = UNSET
    viewer_email: Union[Unset, None, str] = UNSET
    trust_prompt: Union[Unset, None, "GetAppEmbedTokenByCustomPathResponse200TrustPrompt"] = UNSET
    trust_version: Union[Unset, None, int] = UNSET
    icon: Union[Unset, "GetAppEmbedTokenByCustomPathResponse200Icon"] = UNSET
    moved_to: Union[Unset, None, str] = UNSET
    run_approval: Union[Unset, None, "GetAppEmbedTokenByCustomPathResponse200RunApproval"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        raw_app = self.raw_app
        sandbox = self.sandbox
        token = self.token
        expiration: Union[Unset, None, str] = UNSET
        if not isinstance(self.expiration, Unset):
            expiration = self.expiration.isoformat() if self.expiration else None

        app_path = self.app_path
        workspace_id = self.workspace_id
        sdk_scopes: Union[Unset, None, List[str]] = UNSET
        if not isinstance(self.sdk_scopes, Unset):
            if self.sdk_scopes is None:
                sdk_scopes = None
            else:
                sdk_scopes = self.sdk_scopes

        viewer_email = self.viewer_email
        trust_prompt: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.trust_prompt, Unset):
            trust_prompt = self.trust_prompt.to_dict() if self.trust_prompt else None

        trust_version = self.trust_version
        icon: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.icon, Unset):
            icon = self.icon.to_dict()

        moved_to = self.moved_to
        run_approval: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.run_approval, Unset):
            run_approval = self.run_approval.to_dict() if self.run_approval else None

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "raw_app": raw_app,
                "sandbox": sandbox,
            }
        )
        if token is not UNSET:
            field_dict["token"] = token
        if expiration is not UNSET:
            field_dict["expiration"] = expiration
        if app_path is not UNSET:
            field_dict["app_path"] = app_path
        if workspace_id is not UNSET:
            field_dict["workspace_id"] = workspace_id
        if sdk_scopes is not UNSET:
            field_dict["sdk_scopes"] = sdk_scopes
        if viewer_email is not UNSET:
            field_dict["viewer_email"] = viewer_email
        if trust_prompt is not UNSET:
            field_dict["trust_prompt"] = trust_prompt
        if trust_version is not UNSET:
            field_dict["trust_version"] = trust_version
        if icon is not UNSET:
            field_dict["icon"] = icon
        if moved_to is not UNSET:
            field_dict["moved_to"] = moved_to
        if run_approval is not UNSET:
            field_dict["run_approval"] = run_approval

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_app_embed_token_by_custom_path_response_200_icon import (
            GetAppEmbedTokenByCustomPathResponse200Icon,
        )
        from ..models.get_app_embed_token_by_custom_path_response_200_run_approval import (
            GetAppEmbedTokenByCustomPathResponse200RunApproval,
        )
        from ..models.get_app_embed_token_by_custom_path_response_200_trust_prompt import (
            GetAppEmbedTokenByCustomPathResponse200TrustPrompt,
        )

        d = src_dict.copy()
        raw_app = d.pop("raw_app")

        sandbox = d.pop("sandbox")

        token = d.pop("token", UNSET)

        _expiration = d.pop("expiration", UNSET)
        expiration: Union[Unset, None, datetime.datetime]
        if _expiration is None:
            expiration = None
        elif isinstance(_expiration, Unset):
            expiration = UNSET
        else:
            expiration = isoparse(_expiration)

        app_path = d.pop("app_path", UNSET)

        workspace_id = d.pop("workspace_id", UNSET)

        sdk_scopes = cast(List[str], d.pop("sdk_scopes", UNSET))

        viewer_email = d.pop("viewer_email", UNSET)

        _trust_prompt = d.pop("trust_prompt", UNSET)
        trust_prompt: Union[Unset, None, GetAppEmbedTokenByCustomPathResponse200TrustPrompt]
        if _trust_prompt is None:
            trust_prompt = None
        elif isinstance(_trust_prompt, Unset):
            trust_prompt = UNSET
        else:
            trust_prompt = GetAppEmbedTokenByCustomPathResponse200TrustPrompt.from_dict(_trust_prompt)

        trust_version = d.pop("trust_version", UNSET)

        _icon = d.pop("icon", UNSET)
        icon: Union[Unset, GetAppEmbedTokenByCustomPathResponse200Icon]
        if isinstance(_icon, Unset):
            icon = UNSET
        else:
            icon = GetAppEmbedTokenByCustomPathResponse200Icon.from_dict(_icon)

        moved_to = d.pop("moved_to", UNSET)

        _run_approval = d.pop("run_approval", UNSET)
        run_approval: Union[Unset, None, GetAppEmbedTokenByCustomPathResponse200RunApproval]
        if _run_approval is None:
            run_approval = None
        elif isinstance(_run_approval, Unset):
            run_approval = UNSET
        else:
            run_approval = GetAppEmbedTokenByCustomPathResponse200RunApproval.from_dict(_run_approval)

        get_app_embed_token_by_custom_path_response_200 = cls(
            raw_app=raw_app,
            sandbox=sandbox,
            token=token,
            expiration=expiration,
            app_path=app_path,
            workspace_id=workspace_id,
            sdk_scopes=sdk_scopes,
            viewer_email=viewer_email,
            trust_prompt=trust_prompt,
            trust_version=trust_version,
            icon=icon,
            moved_to=moved_to,
            run_approval=run_approval,
        )

        get_app_embed_token_by_custom_path_response_200.additional_properties = d
        return get_app_embed_token_by_custom_path_response_200

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
