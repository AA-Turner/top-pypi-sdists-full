from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_exclude_types_override_item import (
    EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemExcludeTypesOverrideItem,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_auto_pull import (
        EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull,
    )
    from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_credential import (
        EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential,
    )
    from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_settings import (
        EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings,
    )


T = TypeVar("T", bound="EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItem")


@_attrs_define
class EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItem:
    """
    Attributes:
        git_repo_resource_path (str):
        script_path (Union[Unset, str]):
        use_individual_branch (Union[Unset, bool]):
        group_by_folder (Union[Unset, bool]):
        collapsed (Union[Unset, bool]):
        settings (Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings]):
        exclude_types_override (Union[Unset,
            List[EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemExcludeTypesOverrideItem]]):
        auto_pull (Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull]):
        promotion_open_prs (Union[Unset, bool]):
        fork_open_prs (Union[Unset, bool]):
        ai_review_prs (Union[Unset, bool]): review every pull request against the tracked branch with the workspace's AI
        fail_ci_tests_check_without_workspace (Union[Unset, bool]): fail the "Windmill CI tests" check, instead of
            skipping it, on pull requests whose branch has no live fork or dev workspace (GitHub App repositories only)
        open_pr_error (Union[Unset, str]): server-owned, last failure opening a PR for a deploy branch of this repo
        credential (Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential]): server-
            owned, what the repo's own credential reports about itself
    """

    git_repo_resource_path: str
    script_path: Union[Unset, str] = UNSET
    use_individual_branch: Union[Unset, bool] = UNSET
    group_by_folder: Union[Unset, bool] = UNSET
    collapsed: Union[Unset, bool] = UNSET
    settings: Union[Unset, "EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings"] = UNSET
    exclude_types_override: Union[
        Unset, List[EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemExcludeTypesOverrideItem]
    ] = UNSET
    auto_pull: Union[Unset, "EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull"] = UNSET
    promotion_open_prs: Union[Unset, bool] = UNSET
    fork_open_prs: Union[Unset, bool] = UNSET
    ai_review_prs: Union[Unset, bool] = UNSET
    fail_ci_tests_check_without_workspace: Union[Unset, bool] = UNSET
    open_pr_error: Union[Unset, str] = UNSET
    credential: Union[Unset, "EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        git_repo_resource_path = self.git_repo_resource_path
        script_path = self.script_path
        use_individual_branch = self.use_individual_branch
        group_by_folder = self.group_by_folder
        collapsed = self.collapsed
        settings: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.settings, Unset):
            settings = self.settings.to_dict()

        exclude_types_override: Union[Unset, List[str]] = UNSET
        if not isinstance(self.exclude_types_override, Unset):
            exclude_types_override = []
            for exclude_types_override_item_data in self.exclude_types_override:
                exclude_types_override_item = exclude_types_override_item_data.value

                exclude_types_override.append(exclude_types_override_item)

        auto_pull: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.auto_pull, Unset):
            auto_pull = self.auto_pull.to_dict()

        promotion_open_prs = self.promotion_open_prs
        fork_open_prs = self.fork_open_prs
        ai_review_prs = self.ai_review_prs
        fail_ci_tests_check_without_workspace = self.fail_ci_tests_check_without_workspace
        open_pr_error = self.open_pr_error
        credential: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.credential, Unset):
            credential = self.credential.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "git_repo_resource_path": git_repo_resource_path,
            }
        )
        if script_path is not UNSET:
            field_dict["script_path"] = script_path
        if use_individual_branch is not UNSET:
            field_dict["use_individual_branch"] = use_individual_branch
        if group_by_folder is not UNSET:
            field_dict["group_by_folder"] = group_by_folder
        if collapsed is not UNSET:
            field_dict["collapsed"] = collapsed
        if settings is not UNSET:
            field_dict["settings"] = settings
        if exclude_types_override is not UNSET:
            field_dict["exclude_types_override"] = exclude_types_override
        if auto_pull is not UNSET:
            field_dict["auto_pull"] = auto_pull
        if promotion_open_prs is not UNSET:
            field_dict["promotion_open_prs"] = promotion_open_prs
        if fork_open_prs is not UNSET:
            field_dict["fork_open_prs"] = fork_open_prs
        if ai_review_prs is not UNSET:
            field_dict["ai_review_prs"] = ai_review_prs
        if fail_ci_tests_check_without_workspace is not UNSET:
            field_dict["fail_ci_tests_check_without_workspace"] = fail_ci_tests_check_without_workspace
        if open_pr_error is not UNSET:
            field_dict["open_pr_error"] = open_pr_error
        if credential is not UNSET:
            field_dict["credential"] = credential

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_auto_pull import (
            EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull,
        )
        from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_credential import (
            EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential,
        )
        from ..models.edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item_settings import (
            EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings,
        )

        d = src_dict.copy()
        git_repo_resource_path = d.pop("git_repo_resource_path")

        script_path = d.pop("script_path", UNSET)

        use_individual_branch = d.pop("use_individual_branch", UNSET)

        group_by_folder = d.pop("group_by_folder", UNSET)

        collapsed = d.pop("collapsed", UNSET)

        _settings = d.pop("settings", UNSET)
        settings: Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings]
        if isinstance(_settings, Unset):
            settings = UNSET
        else:
            settings = EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemSettings.from_dict(_settings)

        exclude_types_override = []
        _exclude_types_override = d.pop("exclude_types_override", UNSET)
        for exclude_types_override_item_data in _exclude_types_override or []:
            exclude_types_override_item = (
                EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemExcludeTypesOverrideItem(
                    exclude_types_override_item_data
                )
            )

            exclude_types_override.append(exclude_types_override_item)

        _auto_pull = d.pop("auto_pull", UNSET)
        auto_pull: Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull]
        if isinstance(_auto_pull, Unset):
            auto_pull = UNSET
        else:
            auto_pull = EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemAutoPull.from_dict(_auto_pull)

        promotion_open_prs = d.pop("promotion_open_prs", UNSET)

        fork_open_prs = d.pop("fork_open_prs", UNSET)

        ai_review_prs = d.pop("ai_review_prs", UNSET)

        fail_ci_tests_check_without_workspace = d.pop("fail_ci_tests_check_without_workspace", UNSET)

        open_pr_error = d.pop("open_pr_error", UNSET)

        _credential = d.pop("credential", UNSET)
        credential: Union[Unset, EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential]
        if isinstance(_credential, Unset):
            credential = UNSET
        else:
            credential = EditWorkspaceGitSyncConfigJsonBodyGitSyncSettingsRepositoriesItemCredential.from_dict(
                _credential
            )

        edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item = cls(
            git_repo_resource_path=git_repo_resource_path,
            script_path=script_path,
            use_individual_branch=use_individual_branch,
            group_by_folder=group_by_folder,
            collapsed=collapsed,
            settings=settings,
            exclude_types_override=exclude_types_override,
            auto_pull=auto_pull,
            promotion_open_prs=promotion_open_prs,
            fork_open_prs=fork_open_prs,
            ai_review_prs=ai_review_prs,
            fail_ci_tests_check_without_workspace=fail_ci_tests_check_without_workspace,
            open_pr_error=open_pr_error,
            credential=credential,
        )

        edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item.additional_properties = d
        return edit_workspace_git_sync_config_json_body_git_sync_settings_repositories_item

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
