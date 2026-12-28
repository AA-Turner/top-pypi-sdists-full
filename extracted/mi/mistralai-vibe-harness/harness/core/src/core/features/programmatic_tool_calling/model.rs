use serde::Deserialize;
use serde::Serialize;
use serde_json::Value;

use crate::core::wire::content::ContentBlock;
use crate::core::wire::message::UnknownFields;

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum ToolKind {
    External,
    Internal,
}

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub(crate) struct ToolFunction {
    pub name: String,
    pub arguments: Value,
}

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum ToolState {
    #[serde(rename = "pending_tool")]
    Pending {
        kind: ToolKind,
        id: String,
        function: ToolFunction,
    },
    #[serde(rename = "resolved_tool")]
    Resolved {
        kind: ToolKind,
        id: String,
        function: ToolFunction,
        result: Value,
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        content: Vec<ContentBlock>,
    },
    #[serde(rename = "rejected_tool")]
    Rejected {
        kind: ToolKind,
        id: String,
        function: ToolFunction,
        error: Value,
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        content: Vec<ContentBlock>,
    },
}

impl ToolState {
    pub(crate) fn id(&self) -> &str {
        match self {
            Self::Pending { id, .. } | Self::Resolved { id, .. } | Self::Rejected { id, .. } => id,
        }
    }
}

/// One program operation's state, with the fields a newer build wrote on its
/// checkpoint object. The fields sit beside the state, not inside it. The
/// JavaScript runtime sends and receives only the state, so the serialized
/// form is the state alone.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(transparent)]
pub(crate) struct ToolStateItem {
    pub(crate) state: ToolState,
    #[serde(skip)]
    pub(crate) unknown: OperationUnknown,
}

impl From<ToolState> for ToolStateItem {
    fn from(state: ToolState) -> Self {
        Self {
            state,
            unknown: OperationUnknown::default(),
        }
    }
}

/// Fields a newer build wrote on the checkpoint objects of one program
/// operation. Each nested object has its own named slot, so the compiler
/// checks every one: the operation object, the function object, the outcome
/// object, the external execution object, the external call, the programmatic
/// name and the tool result (with its protocol error).
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct OperationUnknown {
    pub(crate) operation: UnknownFields,
    pub(crate) function: UnknownFields,
    pub(crate) outcome: UnknownFields,
    pub(crate) execution: UnknownFields,
    pub(crate) call: UnknownFields,
    pub(crate) programmatic_name: UnknownFields,
    pub(crate) result: crate::core::wire::tool::ToolResultUnknown,
}

impl OperationUnknown {
    /// The operation moved to its next stage in place, or settled: the stage's object and its
    /// programmatic name are new and start with no kept fields (ADR 0044 rule 7), while the
    /// operation, its function and its call, the same objects, keep theirs.
    pub(crate) fn forget_stage(&mut self) {
        self.execution = UnknownFields::new();
        self.programmatic_name = UnknownFields::new();
    }
}

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub(crate) struct PartialEvaluation {
    pub code: String,
    #[serde(default)]
    pub input: Value,
    #[serde(default)]
    pub tool_state: Vec<ToolStateItem>,
}
