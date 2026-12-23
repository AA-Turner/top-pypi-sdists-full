//! Storage for isolated binding builds. Keep the flat map, compiled enums and
//! operands inline. Only user buckets and unknown-type logging need the wire
//! metadata during evaluation.
use super::{
    Arc, ConditionMetadata, ConditionOperator, ConditionType, CronWindow, DynamicString,
    EvaluatorValue, InternedString, Serialize, Serializer,
};

impl ConditionMetadata {
    pub(super) fn shared(self, ty: ConditionType, op: ConditionOperator) -> Arc<Self> {
        use std::sync::OnceLock;
        const TYPES: usize = ConditionType::Unknown as usize;
        const OPS: usize = ConditionOperator::Unknown as usize;
        static KNOWN: [OnceLock<Arc<ConditionMetadata>>; TYPES * OPS * 2] =
            [const { OnceLock::new() }; TYPES * OPS * 2];
        let ty = ty as usize;
        let op = op as usize;
        // Known variants have one exact wire spelling each. The last bit
        // preserves the distinction between absent and empty parameters.
        // Keep authored data and unrecognized strings out of the shared table.
        if ty >= TYPES
            || op >= OPS
            || self
                .additional_values
                .as_ref()
                .is_some_and(|v| !v.is_empty())
        {
            return Arc::new(self);
        }
        let index = (ty * OPS + op) * 2 + usize::from(self.additional_values.is_some());
        Arc::clone(KNOWN[index].get_or_init(|| Arc::new(self)))
    }
}

#[derive(PartialEq, Debug, Clone)]
pub struct Condition {
    pub(crate) metadata: Arc<ConditionMetadata>,
    pub(crate) compiled_condition_type: ConditionType,
    pub target_value: Option<EvaluatorValue>,
    pub(crate) compiled_operator: ConditionOperator,
    pub(crate) compiled_cron_window: Option<Arc<CronWindow>>,
    pub field: Option<DynamicString>,
    pub id_type: DynamicString,
    pub checksum: Option<InternedString>,
}

impl std::ops::Deref for Condition {
    type Target = ConditionMetadata;
    fn deref(&self) -> &Self::Target {
        &self.metadata
    }
}

impl std::ops::DerefMut for Condition {
    fn deref_mut(&mut self) -> &mut Self::Target {
        Arc::make_mut(&mut self.metadata)
    }
}

impl Serialize for Condition {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        use serde::ser::SerializeStruct;
        let mut state = serializer.serialize_struct("Condition", 7)?;
        state.serialize_field("type", &self.condition_type)?;
        state.serialize_field("targetValue", &self.target_value)?;
        state.serialize_field("operator", &self.operator)?;
        state.serialize_field("field", &self.field)?;
        state.serialize_field("additionalValues", &self.additional_values)?;
        state.serialize_field("idType", &self.id_type)?;
        state.serialize_field("checksum", &self.checksum)?;
        state.end()
    }
}
