from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.edit_copilot_config_json_body_code_completion_model import (
        EditCopilotConfigJsonBodyCodeCompletionModel,
    )
    from ..models.edit_copilot_config_json_body_context_window_per_model import (
        EditCopilotConfigJsonBodyContextWindowPerModel,
    )
    from ..models.edit_copilot_config_json_body_custom_ai_reasoning_levels import (
        EditCopilotConfigJsonBodyCustomAiReasoningLevels,
    )
    from ..models.edit_copilot_config_json_body_custom_prompts import EditCopilotConfigJsonBodyCustomPrompts
    from ..models.edit_copilot_config_json_body_default_model import EditCopilotConfigJsonBodyDefaultModel
    from ..models.edit_copilot_config_json_body_free_tier import EditCopilotConfigJsonBodyFreeTier
    from ..models.edit_copilot_config_json_body_max_tokens_per_model import EditCopilotConfigJsonBodyMaxTokensPerModel
    from ..models.edit_copilot_config_json_body_metadata_model import EditCopilotConfigJsonBodyMetadataModel
    from ..models.edit_copilot_config_json_body_model_pricing import EditCopilotConfigJsonBodyModelPricing
    from ..models.edit_copilot_config_json_body_providers import EditCopilotConfigJsonBodyProviders
    from ..models.edit_copilot_config_json_body_web_search import EditCopilotConfigJsonBodyWebSearch


T = TypeVar("T", bound="EditCopilotConfigJsonBody")


@_attrs_define
class EditCopilotConfigJsonBody:
    """
    Attributes:
        providers (Union[Unset, EditCopilotConfigJsonBodyProviders]):
        default_model (Union[Unset, EditCopilotConfigJsonBodyDefaultModel]):
        metadata_model (Union[Unset, EditCopilotConfigJsonBodyMetadataModel]):
        code_completion_model (Union[Unset, EditCopilotConfigJsonBodyCodeCompletionModel]):
        custom_prompts (Union[Unset, EditCopilotConfigJsonBodyCustomPrompts]):
        max_tokens_per_model (Union[Unset, EditCopilotConfigJsonBodyMaxTokensPerModel]):
        free_tier (Union[Unset, EditCopilotConfigJsonBodyFreeTier]): Read-only. Present when the workspace has no AI
            provider of its own and is running on Windmill's free tier. Ignored on write.
        custom_ai_reasoning_levels (Union[Unset, EditCopilotConfigJsonBodyCustomAiReasoningLevels]): Response-only. The
            reasoning effort levels the Custom AI resource's request_overrides translates, keyed by model id or `*`; null
            for an entry that translates none.
        model_pricing (Union[Unset, EditCopilotConfigJsonBodyModelPricing]):
        context_window_per_model (Union[Unset, EditCopilotConfigJsonBodyContextWindowPerModel]): Context window in
            tokens per `provider:model`, overriding the built-in table the AI chat uses to decide when to compact its
            history.
        copilot_disabled (Union[Unset, bool]): Hides the Windmill AI assistant (chat, sessions, code generation,
            completion, fixes) from the workspace UI. Read from the workspace's own settings even when the providers served
            fall back to the instance config. AI agent steps and the AI sandbox in flows are unaffected.
        sessions_storage_disabled (Union[Unset, bool]): Stops browsers from backing their AI sessions up to the
            workspace's object storage. Read from the workspace's own settings like `copilot_disabled`.
        sessions_retention_days (Union[Unset, int]): The server deletes the backup of a session no push has reached for
            this many days. Unset keeps backups until the user deletes the session. Read from the workspace's own settings
            like `copilot_disabled`.
        web_search (Union[Unset, EditCopilotConfigJsonBodyWebSearch]): The search API the AI chat searches the web and
            reads pages through when the model's provider has no built-in web search. Read from the workspace's own settings
            like `copilot_disabled`.
        workspace_models_in_flows_disabled (Union[Unset, bool]): Refuses the calls of AI agent and AI decision steps on
            `$ai_settings` (saved agents and eval judges included); other callers of the AI proxy are not restricted. Set on
            the instance, it applies to the workspaces running on the instance's providers.
    """

    providers: Union[Unset, "EditCopilotConfigJsonBodyProviders"] = UNSET
    default_model: Union[Unset, "EditCopilotConfigJsonBodyDefaultModel"] = UNSET
    metadata_model: Union[Unset, "EditCopilotConfigJsonBodyMetadataModel"] = UNSET
    code_completion_model: Union[Unset, "EditCopilotConfigJsonBodyCodeCompletionModel"] = UNSET
    custom_prompts: Union[Unset, "EditCopilotConfigJsonBodyCustomPrompts"] = UNSET
    max_tokens_per_model: Union[Unset, "EditCopilotConfigJsonBodyMaxTokensPerModel"] = UNSET
    free_tier: Union[Unset, "EditCopilotConfigJsonBodyFreeTier"] = UNSET
    custom_ai_reasoning_levels: Union[Unset, "EditCopilotConfigJsonBodyCustomAiReasoningLevels"] = UNSET
    model_pricing: Union[Unset, "EditCopilotConfigJsonBodyModelPricing"] = UNSET
    context_window_per_model: Union[Unset, "EditCopilotConfigJsonBodyContextWindowPerModel"] = UNSET
    copilot_disabled: Union[Unset, bool] = UNSET
    sessions_storage_disabled: Union[Unset, bool] = UNSET
    sessions_retention_days: Union[Unset, int] = UNSET
    web_search: Union[Unset, "EditCopilotConfigJsonBodyWebSearch"] = UNSET
    workspace_models_in_flows_disabled: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        providers: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.providers, Unset):
            providers = self.providers.to_dict()

        default_model: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.default_model, Unset):
            default_model = self.default_model.to_dict()

        metadata_model: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.metadata_model, Unset):
            metadata_model = self.metadata_model.to_dict()

        code_completion_model: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.code_completion_model, Unset):
            code_completion_model = self.code_completion_model.to_dict()

        custom_prompts: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.custom_prompts, Unset):
            custom_prompts = self.custom_prompts.to_dict()

        max_tokens_per_model: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.max_tokens_per_model, Unset):
            max_tokens_per_model = self.max_tokens_per_model.to_dict()

        free_tier: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.free_tier, Unset):
            free_tier = self.free_tier.to_dict()

        custom_ai_reasoning_levels: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.custom_ai_reasoning_levels, Unset):
            custom_ai_reasoning_levels = self.custom_ai_reasoning_levels.to_dict()

        model_pricing: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.model_pricing, Unset):
            model_pricing = self.model_pricing.to_dict()

        context_window_per_model: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.context_window_per_model, Unset):
            context_window_per_model = self.context_window_per_model.to_dict()

        copilot_disabled = self.copilot_disabled
        sessions_storage_disabled = self.sessions_storage_disabled
        sessions_retention_days = self.sessions_retention_days
        web_search: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.web_search, Unset):
            web_search = self.web_search.to_dict()

        workspace_models_in_flows_disabled = self.workspace_models_in_flows_disabled

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if providers is not UNSET:
            field_dict["providers"] = providers
        if default_model is not UNSET:
            field_dict["default_model"] = default_model
        if metadata_model is not UNSET:
            field_dict["metadata_model"] = metadata_model
        if code_completion_model is not UNSET:
            field_dict["code_completion_model"] = code_completion_model
        if custom_prompts is not UNSET:
            field_dict["custom_prompts"] = custom_prompts
        if max_tokens_per_model is not UNSET:
            field_dict["max_tokens_per_model"] = max_tokens_per_model
        if free_tier is not UNSET:
            field_dict["free_tier"] = free_tier
        if custom_ai_reasoning_levels is not UNSET:
            field_dict["custom_ai_reasoning_levels"] = custom_ai_reasoning_levels
        if model_pricing is not UNSET:
            field_dict["model_pricing"] = model_pricing
        if context_window_per_model is not UNSET:
            field_dict["context_window_per_model"] = context_window_per_model
        if copilot_disabled is not UNSET:
            field_dict["copilot_disabled"] = copilot_disabled
        if sessions_storage_disabled is not UNSET:
            field_dict["sessions_storage_disabled"] = sessions_storage_disabled
        if sessions_retention_days is not UNSET:
            field_dict["sessions_retention_days"] = sessions_retention_days
        if web_search is not UNSET:
            field_dict["web_search"] = web_search
        if workspace_models_in_flows_disabled is not UNSET:
            field_dict["workspace_models_in_flows_disabled"] = workspace_models_in_flows_disabled

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.edit_copilot_config_json_body_code_completion_model import (
            EditCopilotConfigJsonBodyCodeCompletionModel,
        )
        from ..models.edit_copilot_config_json_body_context_window_per_model import (
            EditCopilotConfigJsonBodyContextWindowPerModel,
        )
        from ..models.edit_copilot_config_json_body_custom_ai_reasoning_levels import (
            EditCopilotConfigJsonBodyCustomAiReasoningLevels,
        )
        from ..models.edit_copilot_config_json_body_custom_prompts import EditCopilotConfigJsonBodyCustomPrompts
        from ..models.edit_copilot_config_json_body_default_model import EditCopilotConfigJsonBodyDefaultModel
        from ..models.edit_copilot_config_json_body_free_tier import EditCopilotConfigJsonBodyFreeTier
        from ..models.edit_copilot_config_json_body_max_tokens_per_model import (
            EditCopilotConfigJsonBodyMaxTokensPerModel,
        )
        from ..models.edit_copilot_config_json_body_metadata_model import EditCopilotConfigJsonBodyMetadataModel
        from ..models.edit_copilot_config_json_body_model_pricing import EditCopilotConfigJsonBodyModelPricing
        from ..models.edit_copilot_config_json_body_providers import EditCopilotConfigJsonBodyProviders
        from ..models.edit_copilot_config_json_body_web_search import EditCopilotConfigJsonBodyWebSearch

        d = src_dict.copy()
        _providers = d.pop("providers", UNSET)
        providers: Union[Unset, EditCopilotConfigJsonBodyProviders]
        if isinstance(_providers, Unset):
            providers = UNSET
        else:
            providers = EditCopilotConfigJsonBodyProviders.from_dict(_providers)

        _default_model = d.pop("default_model", UNSET)
        default_model: Union[Unset, EditCopilotConfigJsonBodyDefaultModel]
        if isinstance(_default_model, Unset):
            default_model = UNSET
        else:
            default_model = EditCopilotConfigJsonBodyDefaultModel.from_dict(_default_model)

        _metadata_model = d.pop("metadata_model", UNSET)
        metadata_model: Union[Unset, EditCopilotConfigJsonBodyMetadataModel]
        if isinstance(_metadata_model, Unset):
            metadata_model = UNSET
        else:
            metadata_model = EditCopilotConfigJsonBodyMetadataModel.from_dict(_metadata_model)

        _code_completion_model = d.pop("code_completion_model", UNSET)
        code_completion_model: Union[Unset, EditCopilotConfigJsonBodyCodeCompletionModel]
        if isinstance(_code_completion_model, Unset):
            code_completion_model = UNSET
        else:
            code_completion_model = EditCopilotConfigJsonBodyCodeCompletionModel.from_dict(_code_completion_model)

        _custom_prompts = d.pop("custom_prompts", UNSET)
        custom_prompts: Union[Unset, EditCopilotConfigJsonBodyCustomPrompts]
        if isinstance(_custom_prompts, Unset):
            custom_prompts = UNSET
        else:
            custom_prompts = EditCopilotConfigJsonBodyCustomPrompts.from_dict(_custom_prompts)

        _max_tokens_per_model = d.pop("max_tokens_per_model", UNSET)
        max_tokens_per_model: Union[Unset, EditCopilotConfigJsonBodyMaxTokensPerModel]
        if isinstance(_max_tokens_per_model, Unset):
            max_tokens_per_model = UNSET
        else:
            max_tokens_per_model = EditCopilotConfigJsonBodyMaxTokensPerModel.from_dict(_max_tokens_per_model)

        _free_tier = d.pop("free_tier", UNSET)
        free_tier: Union[Unset, EditCopilotConfigJsonBodyFreeTier]
        if isinstance(_free_tier, Unset):
            free_tier = UNSET
        else:
            free_tier = EditCopilotConfigJsonBodyFreeTier.from_dict(_free_tier)

        _custom_ai_reasoning_levels = d.pop("custom_ai_reasoning_levels", UNSET)
        custom_ai_reasoning_levels: Union[Unset, EditCopilotConfigJsonBodyCustomAiReasoningLevels]
        if isinstance(_custom_ai_reasoning_levels, Unset):
            custom_ai_reasoning_levels = UNSET
        else:
            custom_ai_reasoning_levels = EditCopilotConfigJsonBodyCustomAiReasoningLevels.from_dict(
                _custom_ai_reasoning_levels
            )

        _model_pricing = d.pop("model_pricing", UNSET)
        model_pricing: Union[Unset, EditCopilotConfigJsonBodyModelPricing]
        if isinstance(_model_pricing, Unset):
            model_pricing = UNSET
        else:
            model_pricing = EditCopilotConfigJsonBodyModelPricing.from_dict(_model_pricing)

        _context_window_per_model = d.pop("context_window_per_model", UNSET)
        context_window_per_model: Union[Unset, EditCopilotConfigJsonBodyContextWindowPerModel]
        if isinstance(_context_window_per_model, Unset):
            context_window_per_model = UNSET
        else:
            context_window_per_model = EditCopilotConfigJsonBodyContextWindowPerModel.from_dict(
                _context_window_per_model
            )

        copilot_disabled = d.pop("copilot_disabled", UNSET)

        sessions_storage_disabled = d.pop("sessions_storage_disabled", UNSET)

        sessions_retention_days = d.pop("sessions_retention_days", UNSET)

        _web_search = d.pop("web_search", UNSET)
        web_search: Union[Unset, EditCopilotConfigJsonBodyWebSearch]
        if isinstance(_web_search, Unset):
            web_search = UNSET
        else:
            web_search = EditCopilotConfigJsonBodyWebSearch.from_dict(_web_search)

        workspace_models_in_flows_disabled = d.pop("workspace_models_in_flows_disabled", UNSET)

        edit_copilot_config_json_body = cls(
            providers=providers,
            default_model=default_model,
            metadata_model=metadata_model,
            code_completion_model=code_completion_model,
            custom_prompts=custom_prompts,
            max_tokens_per_model=max_tokens_per_model,
            free_tier=free_tier,
            custom_ai_reasoning_levels=custom_ai_reasoning_levels,
            model_pricing=model_pricing,
            context_window_per_model=context_window_per_model,
            copilot_disabled=copilot_disabled,
            sessions_storage_disabled=sessions_storage_disabled,
            sessions_retention_days=sessions_retention_days,
            web_search=web_search,
            workspace_models_in_flows_disabled=workspace_models_in_flows_disabled,
        )

        edit_copilot_config_json_body.additional_properties = d
        return edit_copilot_config_json_body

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
