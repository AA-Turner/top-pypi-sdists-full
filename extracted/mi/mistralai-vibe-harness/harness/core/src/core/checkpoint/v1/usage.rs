//! The Session's and the Turn's token totals, as a checkpoint writes them.

use serde::{Deserialize, Serialize};

use crate::core::features::usage::CommittedTokenUsage;
use crate::core::wire::message::UnknownFields;

/// A token total with the fields a newer build wrote on its object. The total
/// itself stays a plain value in the runtime state; its fields sit beside it.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub(super) struct CheckpointTokenUsage {
    input_tokens: u64,
    output_tokens: u64,
    cached_input_tokens: u64,
    #[serde(flatten)]
    unknown: UnknownFields,
}

impl CheckpointTokenUsage {
    pub(super) fn capture(usage: CommittedTokenUsage, unknown: &UnknownFields) -> Self {
        Self {
            input_tokens: usage.input_tokens,
            output_tokens: usage.output_tokens,
            cached_input_tokens: usage.cached_input_tokens,
            unknown: unknown.clone(),
        }
    }

    pub(super) fn restore(self) -> (CommittedTokenUsage, UnknownFields) {
        (
            CommittedTokenUsage {
                input_tokens: self.input_tokens,
                output_tokens: self.output_tokens,
                cached_input_tokens: self.cached_input_tokens,
            },
            self.unknown,
        )
    }
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    #[test]
    fn token_total_keeps_unknown_fields_and_writes_them_back() {
        let saved = json!({
            "input_tokens": 120,
            "output_tokens": 30,
            "cached_input_tokens": 80,
            "reasoning_tokens": 7
        });
        let usage: CheckpointTokenUsage = serde_json::from_value(saved.clone()).unwrap();

        let (total, unknown) = usage.restore();

        assert_eq!(
            total,
            CommittedTokenUsage {
                input_tokens: 120,
                output_tokens: 30,
                cached_input_tokens: 80,
            }
        );
        assert_eq!(
            serde_json::to_value(CheckpointTokenUsage::capture(total, &unknown)).unwrap(),
            saved
        );
    }
}
