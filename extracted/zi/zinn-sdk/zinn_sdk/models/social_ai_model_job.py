from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_ai_model_job_job import SocialAiModelJobJob

if TYPE_CHECKING:
    from ..models.social_ai_model_offer import SocialAiModelOffer


T = TypeVar("T", bound="SocialAiModelJob")


@_attrs_define
class SocialAiModelJob:
    """
    Attributes:
        job (SocialAiModelJobJob):
        choice (str): `auto` or `provider:model`.
        use_credits_when_key_fails (bool):
        selected (None | SocialAiModelOffer):
        options (list[SocialAiModelOffer]):
        google_review_model (None | str): The model that writes reply suggestions for Google reviews when credits pay,
            if it
            is not the selected one: on credits a review only goes to an AI provider with a
            confirmed no-training setting. `null` when the selected model answers them itself;
            an empty string when our default model does. Always `null` for `hashtags` and `image`.
    """

    job: SocialAiModelJobJob
    choice: str
    use_credits_when_key_fails: bool
    selected: None | SocialAiModelOffer
    options: list[SocialAiModelOffer]
    google_review_model: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.social_ai_model_offer import SocialAiModelOffer  # noqa: PLC0415

        job = self.job.value

        choice = self.choice

        use_credits_when_key_fails = self.use_credits_when_key_fails

        selected: dict[str, Any] | None
        if isinstance(self.selected, SocialAiModelOffer):
            selected = self.selected.to_dict()
        else:
            selected = self.selected

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        google_review_model: None | str
        google_review_model = self.google_review_model

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job": job,
                "choice": choice,
                "use_credits_when_key_fails": use_credits_when_key_fails,
                "selected": selected,
                "options": options,
                "google_review_model": google_review_model,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_ai_model_offer import SocialAiModelOffer  # noqa: PLC0415

        d = dict(src_dict)
        job = SocialAiModelJobJob(d.pop("job"))

        choice = d.pop("choice")

        use_credits_when_key_fails = d.pop("use_credits_when_key_fails")

        def _parse_selected(data: object) -> None | SocialAiModelOffer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                selected_type_1 = SocialAiModelOffer.from_dict(data)

                return selected_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SocialAiModelOffer, data)

        selected = _parse_selected(d.pop("selected"))

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = SocialAiModelOffer.from_dict(options_item_data)

            options.append(options_item)

        def _parse_google_review_model(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        google_review_model = _parse_google_review_model(d.pop("google_review_model"))

        social_ai_model_job = cls(
            job=job,
            choice=choice,
            use_credits_when_key_fails=use_credits_when_key_fails,
            selected=selected,
            options=options,
            google_review_model=google_review_model,
        )

        social_ai_model_job.additional_properties = d
        return social_ai_model_job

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
