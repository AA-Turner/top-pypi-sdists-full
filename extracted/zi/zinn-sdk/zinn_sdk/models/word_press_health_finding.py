from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.word_press_health_finding_severity import WordPressHealthFindingSeverity

if TYPE_CHECKING:
    from ..models.word_press_health_finding_params import WordPressHealthFindingParams


T = TypeVar("T", bound="WordPressHealthFinding")


@_attrs_define
class WordPressHealthFinding:
    """One thing the health assessment found. ⛔ A `code` and its parameters, never a sentence: this is rendered on customer
    screens in 58 languages, and a sentence composed in the engine is English in all of them for ever (§2.19).

        Attributes:
            code (str): `unreachable` · `server_error` · `client_error` · `tls_invalid` · `wordpress_not_installed` ·
                `core_update_pending` · `component_updates_pending` · `vulnerable_components` · `database_unreachable` ·
                `core_files_modified` · `php_unsupported` · `platform_plugin_missing` · `platform_plugin_outdated` ·
                `disk_near_limit` · `collection_failed` · `partial_assessment` · `maintenance_on` (a warning: the 503 is the
                customer's own maintenance page).
            severity (WordPressHealthFindingSeverity): ⛔ Only `critical` findings make a site `unhealthy`. The severity is
                looked up from one table in the engine and is never chosen at the call site, so a new finding cannot ship at the
                wrong severity through a typo.
            params (WordPressHealthFindingParams): Interpolation values for the client's catalogue entry — e.g. `{"count":
                "3"}`. ⛔ Strings, because a value that round-trips as `int` in Python and `number` in TypeScript is one more
                thing for the generated client to disagree about.
    """

    code: str
    severity: WordPressHealthFindingSeverity
    params: WordPressHealthFindingParams

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_health_finding_params import WordPressHealthFindingParams  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        severity = WordPressHealthFindingSeverity(d.pop("severity"))

        params = WordPressHealthFindingParams.from_dict(d.pop("params"))

        word_press_health_finding = cls(
            code=code,
            severity=severity,
            params=params,
        )

        return word_press_health_finding
