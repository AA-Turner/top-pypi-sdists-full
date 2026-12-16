use crate::SpecsSource;
use crate::evaluation::evaluator_result::EvaluatorResult;
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone, PartialEq, Debug)]
pub struct EvaluationDetails {
    pub reason: String,
    pub lcut: Option<u64>,
    pub received_at: Option<u64>,
    pub version: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub served_version: Option<u32>,
}

impl EvaluationDetails {
    pub(crate) const ID_LIST_UNAVAILABLE: &'static str = "IdListUnavailable";
    pub(crate) const ID_LIST_LOAD_TIMEOUT: &'static str = "IdListLoadTimeout";
    pub(crate) const ID_LIST_LOAD_FAILURE: &'static str = "IdListLoadFailure";

    pub(crate) fn is_parser_not_loaded(reason: &str) -> bool {
        matches!(
            reason,
            super::country_lookup::UNINITIALIZED_REASON
                | super::user_agent_parsing::ua_parser::UNINITIALIZED_REASON
        )
    }

    pub fn is_blob_unavailable(&self) -> bool {
        self.reason.ends_with(":Unavailable")
    }

    pub fn unrecognized(source: &SpecsSource, lcut: u64, received_at: Option<u64>) -> Self {
        Self::create_from_data(
            source,
            lcut,
            received_at,
            "Unrecognized",
            &EvaluatorResult::default(),
        )
    }

    pub(crate) fn unavailable(source: &SpecsSource, lcut: u64, received_at: Option<u64>) -> Self {
        Self::create_from_data(
            source,
            lcut,
            received_at,
            "Unavailable",
            &EvaluatorResult::default(),
        )
    }

    pub fn recognized_without_eval_result(
        source: &SpecsSource,
        lcut: u64,
        received_at: Option<u64>,
    ) -> Self {
        Self::create_from_data(
            source,
            lcut,
            received_at,
            "Recognized",
            &EvaluatorResult::default(),
        )
    }

    pub fn recognized(
        source: &SpecsSource,
        lcut: u64,
        received_at: Option<u64>,
        eval_result: &EvaluatorResult,
    ) -> Self {
        Self::create_from_data(source, lcut, received_at, "Recognized", eval_result)
    }

    pub fn recognized_but_overridden(
        lcut: u64,
        received_at: Option<u64>,
        override_reason: &str,
        version: Option<u32>,
    ) -> Self {
        Self {
            reason: format!("{override_reason}:Recognized"),
            lcut: Some(lcut),
            received_at,
            version,
            served_version: None,
        }
    }

    #[must_use]
    pub fn unrecognized_no_data() -> Self {
        Self {
            reason: SpecsSource::NoValues.to_string(),
            lcut: None,
            received_at: None,
            version: None,
            served_version: None,
        }
    }

    #[must_use]
    pub fn error(sub_reason: &str) -> Self {
        Self {
            reason: format!("Error:{sub_reason}"),
            lcut: None,
            received_at: None,
            version: None,
            served_version: None,
        }
    }

    fn create_from_data(
        source: &SpecsSource,
        lcut: u64,
        received_at: Option<u64>,
        sub_reason: &str,
        eval_result: &EvaluatorResult,
    ) -> Self {
        if *source == SpecsSource::Uninitialized || *source == SpecsSource::NoValues {
            return Self {
                reason: source.label().into_owned(),
                lcut: None,
                received_at: None,
                version: eval_result.version,
                served_version: None,
            };
        }

        if eval_result.unsupported {
            return Self {
                reason: [source.label().as_ref(), ":Unsupported"].concat(),
                lcut: Some(lcut),
                received_at,
                version: eval_result.version,
                served_version: None,
            };
        }

        Self {
            reason: [source.label().as_ref(), ":", sub_reason].concat(),
            lcut: Some(lcut),
            received_at,
            version: eval_result.version,
            served_version: eval_result.served_version,
        }
    }
}
