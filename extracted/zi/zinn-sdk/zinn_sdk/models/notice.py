from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notice_tone import NoticeTone

if TYPE_CHECKING:
    from ..models.notice_body_params import NoticeBodyParams


T = TypeVar("T", bound="Notice")


@_attrs_define
class Notice:
    """One notice as the customer's dashboard receives it.

    Attributes:
        id (UUID):
        key (str): The stable idempotency key. Useful for client-side deduplication.
        tone (NoticeTone): What kind of thing a notice is. ⛔ A tone, never a colour: the operator says what this **is**
            and the design system decides how it looks in light and in dark, which is the only way the contrast can be
            guaranteed in both. An operator-chosen colour would be picked against whichever theme they were using and be
            unreadable in the other, with no gate able to tell.
        title (str): Optional heading, already localized. Plain text, never markup.
        body_html (str): The operator's body, **already sanitised** to a formatting allow-list (`a`, `b`, `br`, `code`,
            `em`, `i`, `li`, `ol`, `p`, `small`, `span`, `strong`, `u`, `ul`; `href`/`title` only, `https`/`mailto` only)
            and already localized into the reader's language. Safe to render as HTML. Empty when `body_i18n_key` is set.
        body_i18n_key (str): A message key for a system-raised notice — the SPA renders `notice.body.<key>` from its own
            catalogue with `body_params`. The engine refuses a key it has not registered, so this is never an unknown
            string. Empty when `body_html` is set.
        body_params (NoticeBodyParams): Interpolation values for `body_i18n_key`.
        dismissible (bool): Whether the customer may close it.
    """

    id: UUID
    key: str
    tone: NoticeTone
    title: str
    body_html: str
    body_i18n_key: str
    body_params: NoticeBodyParams
    dismissible: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        tone = self.tone.value

        title = self.title

        body_html = self.body_html

        body_i18n_key = self.body_i18n_key

        body_params = self.body_params.to_dict()

        dismissible = self.dismissible

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "tone": tone,
                "title": title,
                "body_html": body_html,
                "body_i18n_key": body_i18n_key,
                "body_params": body_params,
                "dismissible": dismissible,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notice_body_params import NoticeBodyParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        tone = NoticeTone(d.pop("tone"))

        title = d.pop("title")

        body_html = d.pop("body_html")

        body_i18n_key = d.pop("body_i18n_key")

        body_params = NoticeBodyParams.from_dict(d.pop("body_params"))

        dismissible = d.pop("dismissible")

        notice = cls(
            id=id,
            key=key,
            tone=tone,
            title=title,
            body_html=body_html,
            body_i18n_key=body_i18n_key,
            body_params=body_params,
            dismissible=dismissible,
        )

        notice.additional_properties = d
        return notice

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
