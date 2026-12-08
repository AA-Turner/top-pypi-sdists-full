from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_app_embed_token_by_custom_path_response_200_icon_kind import (
    GetAppEmbedTokenByCustomPathResponse200IconKind,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetAppEmbedTokenByCustomPathResponse200Icon")


@_attrs_define
class GetAppEmbedTokenByCustomPathResponse200Icon:
    """The icon an app's author picks: a Lucide icon on a color, or an uploaded image.
    An image carries `src` where the image itself is sent or read whole (create, update,
    the full get) and `hash` where it is not (the app list, the lite get): the image is
    then at `/apps/icon/{path}?v={hash}`. An update may name an image by `hash` alone to
    set the image the app stores under it: setting a Lucide icon keeps the stored image,
    and removing the icon (`null`) deletes it.

        Attributes:
            kind (GetAppEmbedTokenByCustomPathResponse200IconKind):
            name (Union[Unset, str]): Lucide icon name, kebab-case.
            color (Union[Unset, str]): Background color, `#rrggbb`.
            src (Union[Unset, str]): Base64 PNG, JPEG or WebP data URL, up to 64 KB.
            hash_ (Union[Unset, str]):
    """

    kind: GetAppEmbedTokenByCustomPathResponse200IconKind
    name: Union[Unset, str] = UNSET
    color: Union[Unset, str] = UNSET
    src: Union[Unset, str] = UNSET
    hash_: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        kind = self.kind.value

        name = self.name
        color = self.color
        src = self.src
        hash_ = self.hash_

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if color is not UNSET:
            field_dict["color"] = color
        if src is not UNSET:
            field_dict["src"] = src
        if hash_ is not UNSET:
            field_dict["hash"] = hash_

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        kind = GetAppEmbedTokenByCustomPathResponse200IconKind(d.pop("kind"))

        name = d.pop("name", UNSET)

        color = d.pop("color", UNSET)

        src = d.pop("src", UNSET)

        hash_ = d.pop("hash", UNSET)

        get_app_embed_token_by_custom_path_response_200_icon = cls(
            kind=kind,
            name=name,
            color=color,
            src=src,
            hash_=hash_,
        )

        get_app_embed_token_by_custom_path_response_200_icon.additional_properties = d
        return get_app_embed_token_by_custom_path_response_200_icon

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
