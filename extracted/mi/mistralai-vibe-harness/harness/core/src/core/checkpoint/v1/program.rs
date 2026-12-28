use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::core::action_id;
use crate::core::features::permissions::GrantKey;
use crate::core::features::programmatic_tool_calling::RUN_TYPESCRIPT_NAME;
use crate::core::features::programmatic_tool_calling::{
    OperationUnknown, PendingProgramOperation, ProgramCapture, ProgramClock, ProgramExecution,
    ProgramFunctionRecord, ProgramOperation, ProgramOperationRecord,
};
use crate::core::hooks::HookPoint;
use crate::core::hooks::hook_action_id;
use crate::core::tools::execution::external_call::{
    ApprovalName, ExternalCallStage, PendingExternalCall,
};
use crate::core::tools::external::{ExternalToolCall, ToolOrigin};
use crate::core::wire::message::UnknownFields;
use crate::core::wire::tool::ToolCall;

use super::schema::{
    CheckpointContent, CheckpointExternalTool, CheckpointProgramFunction,
    CheckpointProgrammaticName, CheckpointToolResult,
};
use super::tool::{
    restore_external_tool_call, validate_external_tool_call, validate_external_tool_identity,
    validate_tool_hook_action_id,
};

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub(super) struct CheckpointProgramExecution {
    operations: Vec<CheckpointProgramOperation>,
    round: u32,
    // Earlier V1 checkpoints start the time budget on the next program round.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    started_at_unix_ms: Option<u64>,
    /// Time-budget pauses that finished: approval and hook waits.
    #[serde(default, skip_serializing_if = "is_zero")]
    paused_ms: u64,
    /// Start of the current pause while an operation waits for an approval or a hook.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    paused_since_unix_ms: Option<u64>,
    #[serde(flatten)]
    unknown: UnknownFields,
}

fn is_zero(value: &u64) -> bool {
    *value == 0
}

impl CheckpointProgramExecution {
    pub(super) fn capture(
        execution: &ProgramExecution,
        parent_call: &ToolCall,
    ) -> Result<Self, String> {
        let capture = execution.capture()?;
        validate_parent_call(&capture, parent_call)?;
        let operations = capture
            .operations()
            .iter()
            .map(CheckpointProgramOperation::capture)
            .collect::<Result<_, _>>()?;
        Ok(Self {
            operations,
            round: capture.round(),
            started_at_unix_ms: capture.clock().started_at_unix_ms,
            paused_ms: capture.clock().paused_ms,
            paused_since_unix_ms: capture.clock().paused_since_unix_ms,
            unknown: execution.unknown.clone(),
        })
    }

    pub(super) fn restore(self, parent_call: &ToolCall) -> Result<ProgramExecution, String> {
        let source = parent_program_code(parent_call)?.to_string();
        let operations = self
            .operations
            .into_iter()
            .map(CheckpointProgramOperation::restore)
            .collect::<Result<Vec<_>, _>>()?;
        let execution = ProgramExecution::restore(
            source,
            operations,
            self.round,
            ProgramClock {
                started_at_unix_ms: self.started_at_unix_ms,
                paused_ms: self.paused_ms,
                paused_since_unix_ms: self.paused_since_unix_ms,
            },
        )?;
        Ok(execution.with_unknown(self.unknown))
    }
}

fn validate_parent_call(capture: &ProgramCapture, parent_call: &ToolCall) -> Result<(), String> {
    let code = parent_program_code(parent_call)?;
    if capture.source() != code {
        return Err(
            "program checkpoint source does not match its run_typescript model call".to_string(),
        );
    }
    Ok(())
}

fn parent_program_code(parent_call: &ToolCall) -> Result<&str, String> {
    if parent_call.name != RUN_TYPESCRIPT_NAME {
        return Err(format!(
            "program checkpoint model call must be named {RUN_TYPESCRIPT_NAME:?}"
        ));
    }
    parent_call
        .arguments
        .get("code")
        .and_then(Value::as_str)
        .ok_or_else(|| "program checkpoint model call must contain string code".to_string())
}

fn validate_program_function_target(
    function: &ProgramFunctionRecord,
    call: &ExternalToolCall,
) -> Result<(), String> {
    validate_external_tool_identity(&call.call)?;
    let Some(programmatic_name) = call.call.programmatic_runtime_name() else {
        return Err(format!(
            "program operation {:?} targets a direct-only built-in",
            call.call_id
        ));
    };
    if function.name != programmatic_name {
        return Err(format!(
            "program operation {:?} targets {:?}, but its pending external call targets {programmatic_name:?}",
            call.call_id, function.name
        ));
    }
    Ok(())
}

// Each JSON object in an operation has its own per-variant `unknown` holder.
// The fields of the operation object sit in `OperationUnknown::operation`; the
// outcome, function and execution objects keep theirs in the matching slot.
#[allow(clippy::large_enum_variant)]
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(tag = "type", rename_all = "snake_case")]
enum CheckpointProgramOperation {
    Internal {
        id: String,
        outcome: CheckpointProgramOutcome,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    External {
        id: String,
        function: CheckpointProgramFunction,
        execution: CheckpointProgramExternalExecution,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
}

impl CheckpointProgramOperation {
    fn capture(operation: &ProgramOperation) -> Result<Self, String> {
        let kept = &operation.unknown;
        Ok(match &operation.record {
            ProgramOperationRecord::InternalResolved { id, value } => Self::Internal {
                id: id.clone(),
                outcome: CheckpointProgramOutcome::Resolved {
                    value: value.clone(),
                    unknown: kept.outcome.clone(),
                },
                unknown: kept.operation.clone(),
            },
            ProgramOperationRecord::InternalRejected { id, error } => Self::Internal {
                id: id.clone(),
                outcome: CheckpointProgramOutcome::Rejected {
                    error: error.clone(),
                    unknown: kept.outcome.clone(),
                },
                unknown: kept.operation.clone(),
            },
            ProgramOperationRecord::ExternalPending {
                id,
                function,
                pending,
            } => Self::External {
                id: id.clone(),
                function: CheckpointProgramFunction::capture(function, &kept.function),
                execution: CheckpointProgramExternalExecution::capture(
                    pending, id, function, kept,
                )?,
                unknown: kept.operation.clone(),
            },
            ProgramOperationRecord::ExternalResolved {
                id,
                function,
                value,
                content,
            } => Self::External {
                id: id.clone(),
                function: CheckpointProgramFunction::capture(function, &kept.function),
                execution: CheckpointProgramExternalExecution::Resolved {
                    value: value.clone(),
                    content: CheckpointContent::capture(content),
                    unknown: kept.execution.clone(),
                },
                unknown: kept.operation.clone(),
            },
            ProgramOperationRecord::ExternalRejected {
                id,
                function,
                error,
                content,
            } => Self::External {
                id: id.clone(),
                function: CheckpointProgramFunction::capture(function, &kept.function),
                execution: CheckpointProgramExternalExecution::Rejected {
                    error: error.clone(),
                    content: CheckpointContent::capture(content),
                    unknown: kept.execution.clone(),
                },
                unknown: kept.operation.clone(),
            },
        })
    }

    fn restore(self) -> Result<ProgramOperation, String> {
        Ok(match self {
            Self::Internal {
                id,
                outcome,
                unknown,
            } => {
                let (record, outcome_unknown) = outcome.restore(id);
                ProgramOperation {
                    record,
                    unknown: OperationUnknown {
                        operation: unknown,
                        outcome: outcome_unknown,
                        ..Default::default()
                    },
                }
            }
            Self::External {
                id,
                function,
                execution,
                unknown,
            } => {
                let (function, function_unknown) = function.restore();
                let (record, mut slots) = execution.restore(id, function)?;
                slots.operation = unknown;
                slots.function = function_unknown;
                ProgramOperation {
                    record,
                    unknown: slots,
                }
            }
        })
    }
}

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(tag = "type", rename_all = "snake_case")]
enum CheckpointProgramOutcome {
    Resolved {
        value: Value,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    Rejected {
        error: Value,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
}

impl CheckpointProgramOutcome {
    fn restore(self, id: String) -> (ProgramOperationRecord, UnknownFields) {
        match self {
            Self::Resolved { value, unknown } => (
                ProgramOperationRecord::InternalResolved { id, value },
                unknown,
            ),
            Self::Rejected { error, unknown } => (
                ProgramOperationRecord::InternalRejected { id, error },
                unknown,
            ),
        }
    }
}

#[allow(clippy::large_enum_variant)]
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(tag = "type", rename_all = "snake_case")]
enum CheckpointProgramExternalExecution {
    AwaitingPreHook {
        hook_binding_ids: Vec<String>,
        call: CheckpointExternalTool,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    AwaitingApproval {
        grant_key: String,
        programmatic_name: CheckpointProgrammaticName,
        call: CheckpointExternalTool,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    Pending {
        call: CheckpointExternalTool,
        /// For a sleep: its length after pre-tool hooks, before Core fit it to
        /// the time budget. Earlier V1 checkpoints do not record it.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        requested_sleep_seconds: Option<f64>,
        /// Earlier V1 checkpoints do not record it.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        dispatched_at_unix_ms: Option<u64>,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    AwaitingPostHook {
        hook_binding_ids: Vec<String>,
        call: CheckpointExternalTool,
        result: CheckpointToolResult,
        /// Earlier V1 checkpoints do not record it, nor one that was 0.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        duration_ms: Option<u64>,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    Resolved {
        value: Value,
        content: CheckpointContent,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
    Rejected {
        error: Value,
        content: CheckpointContent,
        #[serde(flatten)]
        unknown: UnknownFields,
    },
}

impl CheckpointProgramExternalExecution {
    fn capture(
        pending: &PendingProgramOperation,
        operation_id: &str,
        function: &ProgramFunctionRecord,
        kept: &OperationUnknown,
    ) -> Result<Self, String> {
        Self::validate(pending, operation_id, function)?;
        let call = CheckpointExternalTool::capture(&pending.external.call.call, &kept.call);
        let unknown = kept.execution.clone();
        Ok(match &pending.external.stage {
            ExternalCallStage::AwaitingPreHook {
                hook_binding_ids, ..
            } => Self::AwaitingPreHook {
                hook_binding_ids: hook_binding_ids.clone(),
                call,
                unknown,
            },
            ExternalCallStage::AwaitingApproval {
                grant_key, name, ..
            } => {
                let ApprovalName::Programmatic(programmatic_name) = name else {
                    return Err("program approval must use a programmatic name".to_string());
                };
                Self::AwaitingApproval {
                    grant_key: grant_key.as_str().to_owned(),
                    programmatic_name: CheckpointProgrammaticName::capture(
                        programmatic_name,
                        &kept.programmatic_name,
                    ),
                    call,
                    unknown,
                }
            }
            ExternalCallStage::Pending {
                dispatched_at_unix_ms,
            } => Self::Pending {
                call,
                requested_sleep_seconds: pending.requested_sleep_seconds,
                dispatched_at_unix_ms: *dispatched_at_unix_ms,
                unknown,
            },
            ExternalCallStage::AwaitingPostHook {
                hook_binding_ids,
                result,
                duration_ms,
                ..
            } => Self::AwaitingPostHook {
                hook_binding_ids: hook_binding_ids.clone(),
                call,
                result: CheckpointToolResult::capture(result, &kept.result),
                duration_ms: *duration_ms,
                unknown,
            },
        })
    }

    fn validate(
        pending: &PendingProgramOperation,
        operation_id: &str,
        function: &ProgramFunctionRecord,
    ) -> Result<(), String> {
        let call = &pending.external.call;
        validate_program_function_target(function, call)?;
        validate_external_tool_call(call, operation_id, ToolOrigin::Programmatic)?;
        match &pending.external.stage {
            ExternalCallStage::AwaitingPreHook { hook_action_id, .. } => {
                validate_tool_hook_action_id(
                    hook_action_id,
                    operation_id,
                    ToolOrigin::Programmatic,
                    HookPoint::PreToolCall,
                )
            }
            ExternalCallStage::AwaitingApproval {
                approval_action_id, ..
            } => {
                let expected_action_id = action_id::approval(&call.action_id);
                if approval_action_id != &expected_action_id {
                    return Err(format!(
                        "checkpoint approval action ID {approval_action_id:?} does not match derived action ID {expected_action_id:?}"
                    ));
                }
                Ok(())
            }
            ExternalCallStage::Pending { .. } => Ok(()),
            ExternalCallStage::AwaitingPostHook { hook_action_id, .. } => {
                validate_tool_hook_action_id(
                    hook_action_id,
                    operation_id,
                    ToolOrigin::Programmatic,
                    HookPoint::PostToolCall,
                )
            }
        }
    }

    /// Returns the record and the slots its objects carried: the execution object,
    /// the external call, the programmatic name and the tool result.
    fn restore(
        self,
        id: String,
        function: ProgramFunctionRecord,
    ) -> Result<(ProgramOperationRecord, OperationUnknown), String> {
        let restore_call = |call: CheckpointExternalTool| {
            restore_external_tool_call(call, &id, ToolOrigin::Programmatic, function.name.clone())
        };
        let mut slots = OperationUnknown::default();
        let (external, requested_sleep_seconds) = match self {
            Self::AwaitingPreHook {
                hook_binding_ids,
                call,
                unknown,
            } => {
                let (call, call_unknown) = restore_call(call);
                slots.call = call_unknown;
                slots.execution = unknown;
                (
                    PendingExternalCall::awaiting_pre_hook(call, hook_binding_ids),
                    None,
                )
            }
            Self::AwaitingApproval {
                grant_key,
                programmatic_name,
                call,
                unknown,
            } => {
                let (call, call_unknown) = restore_call(call);
                let (programmatic_name, name_unknown) = programmatic_name.restore();
                slots.call = call_unknown;
                slots.programmatic_name = name_unknown;
                slots.execution = unknown;
                (
                    PendingExternalCall::awaiting_approval(
                        call,
                        GrantKey::try_from(grant_key)?,
                        ApprovalName::Programmatic(programmatic_name),
                    ),
                    None,
                )
            }
            Self::Pending {
                call,
                requested_sleep_seconds,
                dispatched_at_unix_ms,
                unknown,
            } => {
                let (call, call_unknown) = restore_call(call);
                slots.call = call_unknown;
                slots.execution = unknown;
                (
                    PendingExternalCall::pending(call, dispatched_at_unix_ms),
                    requested_sleep_seconds,
                )
            }
            Self::AwaitingPostHook {
                hook_binding_ids,
                call,
                result,
                duration_ms,
                unknown,
            } => {
                let (call, call_unknown) = restore_call(call);
                let (result, result_unknown) =
                    result.restore("program post-tool hook result content")?;
                slots.call = call_unknown;
                slots.result = result_unknown;
                slots.execution = unknown;
                let stage = ExternalCallStage::AwaitingPostHook {
                    hook_action_id: hook_action_id(&call.action_id, HookPoint::PostToolCall),
                    hook_binding_ids,
                    result,
                    duration_ms,
                };
                (PendingExternalCall { call, stage }, None)
            }
            Self::Resolved {
                value,
                content,
                unknown,
            } => {
                slots.execution = unknown;
                return Ok((
                    ProgramOperationRecord::ExternalResolved {
                        id,
                        function,
                        value,
                        content: content.restore("resolved program call content")?,
                    },
                    slots,
                ));
            }
            Self::Rejected {
                error,
                content,
                unknown,
            } => {
                slots.execution = unknown;
                return Ok((
                    ProgramOperationRecord::ExternalRejected {
                        id,
                        function,
                        error,
                        content: content.restore("rejected program call content")?,
                    },
                    slots,
                ));
            }
        };
        let pending = PendingProgramOperation {
            external,
            requested_sleep_seconds,
        };
        Self::validate(&pending, &id, &function)?;
        Ok((
            ProgramOperationRecord::ExternalPending {
                id,
                function,
                pending: Box::new(pending),
            },
            slots,
        ))
    }
}
