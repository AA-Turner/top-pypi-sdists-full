from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_word_press_staging_publish_modes_item import SiteWordPressStagingPublishModesItem

if TYPE_CHECKING:
    from ..models.site_word_press_staging_clone import SiteWordPressStagingClone
    from ..models.site_word_press_staging_operation import SiteWordPressStagingOperation


T = TypeVar("T", bound="SiteWordPressStaging")


@_attrs_define
class SiteWordPressStaging:
    """A site's staging copies, and whether staging may be used at all.

    `permitted` travels beside `data` because they are different sentences to a customer: *"your plan does not include
    staging"* and *"you have not made a staging copy yet"* need different copy and different buttons, and collapsing
    them into an empty list produces wording that is wrong for one of the two cases in 58 languages.

        Attributes:
            permitted (bool): Whether this site may use WordPress staging at all — on the resold range the package type's
                own flag, and on our own fleet the plan's `staging` entitlement.
            publish_modes (list[SiteWordPressStagingPublishModesItem]): Which publish scopes this site's **platform** can
                actually perform, for `publishSiteWordPressStaging`. A client offers exactly these and no more.

                ⛔⛔ **This is not a permission and it is not a spelling of `publishable`.** It is a fact about the machine the
                site runs on: the Zinn® autoscaling platform holds the clone and the live site as two accounts on a box we own,
                so the file copy and the database copy are independent steps — `["files", "db", "both"]`. Managed shared hosting
                publishes a clone whole, because its staging operation takes a source and no scope, and that platform exposes no
                SSH and no database import to compose one from — `["both"]`.

                ⛔ So a client must not derive it from the plan. A larger package changes what a customer is allowed to do and
                changes nothing about what that platform can do, and a database-only button rendered on that line would be
                refused `422` by the engine. Where only `both` is offered, say so rather than showing a disabled choice: the
                customer cannot buy their way out of it. Example: ['files', 'db', 'both'].
            publishable (bool): Whether the plan also carries **publish to live**, which is a separate permission from
                creating a staging copy.

                ⛔ Not folded into `permitted`, because the catalogue sells the two apart: the entry fleet rung grants a staging
                copy and deliberately withholds publishing it, as one of the named reasons to move up. A client must render a
                working staging card with the publish control withheld — hiding the whole card would take away something the
                customer bought, and offering the button would 422.
            reinstallable (bool): Whether the plan carries **reinstalling** the platform software over the staging copy. A
                fifth question for the same reason as `publishable`: the catalogue sells it separately, so a client that guessed
                it from `permitted` would offer a destructive button the engine then refuses.
            idle_removal_days (int | None): After how many days with no change a staging copy is removed automatically, or
                `null` when nothing ever removes it.

                ⛔⛔ **The platform deletes idle staging copies, and a copy can hold unpublished work that no backup covers**, so
                a client should say this before a customer puts work into one. It is read from the sweep that does the deleting,
                never typed, so the sentence and the deletion cannot disagree.

                `null` on a platform that cannot report when a clone last changed: nothing is removed there, and promising a
                removal would be a false sentence. Example: 30.
            idle_notice_days (int | None): How many days' warning the customer is emailed before that removal, or `null`
                when `idle_removal_days` is `null`. Example: 9.
            operations (list[SiteWordPressStagingOperation]): The site's recent staging operations, newest first — the
                client's window onto work that runs **after** the request returns.

                ⛔⛔ **Creating, publishing, deleting and reinstalling a staging copy are all asynchronous, and this array is how
                a client knows what happened.** Measured on the Zinn® fleet: a create takes ~30 s and a delete ~20 s, against a
                30 s server worker timeout and a typical browser abort well below it — so this work cannot run inside the
                request and the `202` means *accepted*, never *finished*.

                ⭐ Poll `getSiteWordPressStaging` while any entry is `queued` or `running`, and stop when none is. Without this
                array *"no staging copy yet"* and *"the staging copy failed to build"* are the same picture, which is the one
                thing a customer staring at an empty card most needs told apart.

                ⚠️ Refusals are **not** here — a plan that does not include staging, a scope the platform cannot honour, or a
                publish with no copy to publish are all still immediate `422`s from the request itself.
            data (list[SiteWordPressStagingClone]): The staging copies that exist.
    """

    permitted: bool
    publish_modes: list[SiteWordPressStagingPublishModesItem]
    publishable: bool
    reinstallable: bool
    idle_removal_days: int | None
    idle_notice_days: int | None
    operations: list[SiteWordPressStagingOperation]
    data: list[SiteWordPressStagingClone]

    def to_dict(self) -> dict[str, Any]:
        permitted = self.permitted

        publish_modes = []
        for publish_modes_item_data in self.publish_modes:
            publish_modes_item = publish_modes_item_data.value
            publish_modes.append(publish_modes_item)

        publishable = self.publishable

        reinstallable = self.reinstallable

        idle_removal_days: int | None
        idle_removal_days = self.idle_removal_days

        idle_notice_days: int | None
        idle_notice_days = self.idle_notice_days

        operations = []
        for operations_item_data in self.operations:
            operations_item = operations_item_data.to_dict()
            operations.append(operations_item)

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "permitted": permitted,
                "publish_modes": publish_modes,
                "publishable": publishable,
                "reinstallable": reinstallable,
                "idle_removal_days": idle_removal_days,
                "idle_notice_days": idle_notice_days,
                "operations": operations,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_staging_clone import SiteWordPressStagingClone  # noqa: PLC0415
        from ..models.site_word_press_staging_operation import SiteWordPressStagingOperation  # noqa: PLC0415

        d = dict(src_dict)
        permitted = d.pop("permitted")

        publish_modes = []
        _publish_modes = d.pop("publish_modes")
        for publish_modes_item_data in _publish_modes:
            publish_modes_item = SiteWordPressStagingPublishModesItem(publish_modes_item_data)

            publish_modes.append(publish_modes_item)

        publishable = d.pop("publishable")

        reinstallable = d.pop("reinstallable")

        def _parse_idle_removal_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        idle_removal_days = _parse_idle_removal_days(d.pop("idle_removal_days"))

        def _parse_idle_notice_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        idle_notice_days = _parse_idle_notice_days(d.pop("idle_notice_days"))

        operations = []
        _operations = d.pop("operations")
        for operations_item_data in _operations:
            operations_item = SiteWordPressStagingOperation.from_dict(operations_item_data)

            operations.append(operations_item)

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressStagingClone.from_dict(data_item_data)

            data.append(data_item)

        site_word_press_staging = cls(
            permitted=permitted,
            publish_modes=publish_modes,
            publishable=publishable,
            reinstallable=reinstallable,
            idle_removal_days=idle_removal_days,
            idle_notice_days=idle_notice_days,
            operations=operations,
            data=data,
        )

        return site_word_press_staging
