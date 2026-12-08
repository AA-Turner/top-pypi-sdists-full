use super::spec::*;
use crate::{
    StatsigErr, evaluation::evaluator_value::MemoizedEvaluatorValue,
    interned_values::mmap_data_v2::MmapEvaluatorValueType, specs_response::spec_types::Condition,
};
use rkyv::{Archive, Serialize};
use std::{collections::HashMap, sync::Arc};

#[derive(Archive, Serialize)]
pub(super) struct DirectCondition {
    condition_type: DirectString,
    operator: Option<DirectString>,
    field: Option<DirectDynamicString>,
    id_type: DirectDynamicString,
    additional_values: Option<Vec<(DirectString, DirectString)>>,
    checksum: Option<DirectString>,
    target: Option<(u64, Arc<DirectTarget>)>,
}

impl DirectCondition {
    pub(super) fn capture(
        c: &Condition,
        targets: &mut HashMap<*const MemoizedEvaluatorValue, Arc<DirectTarget>>,
    ) -> Result<Self, StatsigErr> {
        let target = if let Some(v) = &c.target_value {
            let source = v.as_ref();
            let target = match targets.entry(source as *const _) {
                std::collections::hash_map::Entry::Occupied(entry) => Arc::clone(entry.get()),
                std::collections::hash_map::Entry::Vacant(entry) => {
                    Arc::clone(entry.insert(Arc::new(DirectTarget::capture(source)?)))
                }
            };
            Some((v.hash, target))
        } else {
            None
        };
        Ok(Self {
            condition_type: (&c.condition_type).into(),
            operator: c.operator.as_ref().map(Into::into),
            field: c.field.as_ref().map(Into::into),
            id_type: (&c.id_type).into(),
            additional_values: c
                .additional_values
                .as_ref()
                .map(|v| v.iter().map(|(k, v)| (k.into(), v.into())).collect()),
            checksum: c.checksum.as_ref().map(Into::into),
            target,
        })
    }
}

#[derive(Archive, Serialize)]
pub(crate) struct DirectTarget {
    ty: MmapEvaluatorValueType,
    pub(crate) bool_value: Option<bool>,
    pub(crate) float_value: Option<f64>,
    pub(crate) string_value: Option<DirectDynamicString>,
    pub(crate) has_regex: bool,
    pub(crate) timestamp_value: Option<i64>,
    // Compare complete key spellings. Case mode and original indexes come
    // from the writer's compiled target, including duplicate-key semantics.
    pub(crate) array_value: Option<HashMap<String, (u32, DirectString)>>,
    pub(crate) object_value: Option<HashMap<String, DirectDynamicString>>,
}

impl DirectTarget {
    fn capture(v: &MemoizedEvaluatorValue) -> Result<Self, StatsigErr> {
        Ok(Self {
            ty: v.value_type.into(),
            bool_value: v.bool_value,
            float_value: v.float_value,
            string_value: v.string_value.as_ref().map(Into::into),
            has_regex: v.regex_value.is_some(),
            timestamp_value: v.timestamp_value,
            array_value: v
                .array_value
                .as_ref()
                .map(|a| {
                    a.iter()
                        .map(|(key, (index, original))| {
                            let index = u32::try_from(*index).map_err(|_| {
                                StatsigErr::SerializationError(
                                    "Target array index exceeds archive limit".into(),
                                )
                            })?;
                            Ok((key.to_string(), (index, original.into())))
                        })
                        .collect::<Result<_, StatsigErr>>()
                })
                .transpose()?,
            object_value: v
                .object_value
                .as_ref()
                .map(|a| a.iter().map(|(k, s)| (k.to_string(), s.into())).collect()),
        })
    }
}
