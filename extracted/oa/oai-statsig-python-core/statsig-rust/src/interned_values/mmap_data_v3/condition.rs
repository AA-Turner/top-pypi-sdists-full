//! Rebuild condition metadata while keeping target values in the archive.
//! Conditions that share a target reuse one handle when loaded. Identify
//! shared targets by address so a hash collision cannot merge distinct values.

use super::spec::*;
use crate::{
    StatsigErr,
    evaluation::evaluator_value::{
        DirectEvaluatorHandle, EvaluatorValue, EvaluatorValueType, MemoizedEvaluatorValue,
    },
    interned_values::mmap_data_v2::MmapEvaluatorValueType,
    specs_response::spec_types::{Condition, ConditionOperator, ConditionType},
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

impl ArchivedDirectCondition {
    pub(super) fn restore(
        &'static self,
        targets: &mut HashMap<usize, Arc<DirectEvaluatorHandle>>,
    ) -> Condition {
        let target_value = self.target.as_ref().map(|p| {
            let target = &*p.1;
            let handle = targets
                .entry(target as *const _ as usize)
                .or_insert_with(|| Arc::new(DirectEvaluatorHandle::new(target)));
            EvaluatorValue::from_direct(p.0.to_native(), Arc::clone(handle))
        });
        let condition_type = self.condition_type.to_interned();
        let operator = self
            .operator
            .as_ref()
            .map(ArchivedDirectString::to_interned);
        let mut condition = Condition {
            compiled_cron_window: None,
            compiled_condition_type: ConditionType::from_str(condition_type.as_str()),
            compiled_operator: ConditionOperator::from_str(operator.as_deref()),
            condition_type,
            operator,
            target_value,
            field: self
                .field
                .as_ref()
                .map(ArchivedDirectDynamicString::to_dynamic),
            id_type: self.id_type.to_dynamic(),
            additional_values: self.additional_values.as_ref().map(|v| {
                v.iter()
                    .map(|e| (e.0.to_interned(), e.1.to_interned()))
                    .collect()
            }),
            checksum: self
                .checksum
                .as_ref()
                .map(ArchivedDirectString::to_interned),
        };
        condition.compile_cron_window();
        condition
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
impl ArchivedDirectTarget {
    pub(crate) fn value_type(&self) -> EvaluatorValueType {
        self.ty.to_native()
    }
    pub(crate) fn to_memoized(&'static self) -> MemoizedEvaluatorValue {
        MemoizedEvaluatorValue {
            value_type: self.value_type(),
            bool_value: self.bool_value.as_ref().copied(),
            float_value: self.float_value.as_ref().map(|v| v.to_native()),
            string_value: self
                .string_value
                .as_ref()
                .map(ArchivedDirectDynamicString::to_dynamic),
            regex_value: None,
            timestamp_value: self.timestamp_value.as_ref().map(|v| v.to_native()),
            array_value: self.array_value.as_ref().map(|a| {
                a.iter()
                    .map(|(k, p)| {
                        (
                            super::intern_key(k),
                            (p.0.to_native() as usize, p.1.to_interned()),
                        )
                    })
                    .collect()
            }),
            object_value: self.object_value.as_ref().map(|a| {
                a.iter()
                    .map(|(k, s)| (super::intern_key(k), s.to_dynamic()))
                    .collect()
            }),
        }
    }
}
