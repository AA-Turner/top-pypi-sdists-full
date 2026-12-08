use std::{collections::HashMap, sync::Arc};

use crate::{
    StatsigErr,
    evaluation::{
        dynamic_returnable::{DynamicReturnable, DynamicReturnableValue},
        dynamic_string::DynamicString,
        rkyv_value::RkyvValue,
    },
    interned_string::{InternedString, InternedStringValue},
    specs_response::spec_types::{Rule, Spec},
};
use rkyv::{Archive, Serialize};

#[derive(Archive, Serialize)]
pub(crate) struct DirectString {
    pub(crate) hash: u64,
    text: Arc<String>,
}

impl From<&InternedString> for DirectString {
    fn from(s: &InternedString) -> Self {
        let text = match &s.value {
            InternedStringValue::Pointer(s) | InternedStringValue::Uninterned(s) => Arc::clone(s),
            InternedStringValue::Static(s) => Arc::new((*s).to_owned()),
        };
        Self { hash: s.hash, text }
    }
}

#[derive(Archive, Serialize)]
pub(crate) struct DirectDynamicString {
    pub(crate) value: DirectString,
    pub(crate) lowercased_value: DirectString,
    hash_value: u64,
}

impl From<&DynamicString> for DirectDynamicString {
    fn from(s: &DynamicString) -> Self {
        Self {
            value: (&s.value).into(),
            lowercased_value: (&s.lowercased_value).into(),
            hash_value: s.hash_value,
        }
    }
}

#[derive(Archive, Serialize)]
pub(crate) enum DirectReturnable {
    Null,
    Bool(bool),
    Json {
        hash: u64,
        stable_hash: u64,
        value: Arc<HashMap<String, RkyvValue>>,
    },
}

impl DirectReturnable {
    pub(super) fn capture(v: &DynamicReturnable) -> Result<Self, StatsigErr> {
        let object = match &v.value {
            DynamicReturnableValue::Null => return Ok(Self::Null),
            DynamicReturnableValue::Bool(v) => return Ok(Self::Bool(*v)),
            DynamicReturnableValue::JsonPointer(v) => Arc::clone(v),
            DynamicReturnableValue::JsonStatic(v) => Arc::new((*v).clone()),
            DynamicReturnableValue::JsonArchived(v) => Arc::new(
                rkyv::deserialize::<_, rkyv::rancor::Error>(*v)
                    .map_err(|e| StatsigErr::SerializationError(e.to_string()))?,
            ),
        };
        Ok(Self::Json {
            hash: v.hash,
            stable_hash: v.get_stable_hash(),
            value: object,
        })
    }
}

#[derive(Archive, Serialize)]
pub(crate) struct DirectSpec {
    pub(crate) checksum: Option<DirectString>,
    pub(crate) spec_type: DirectString,
    pub(crate) salt: DirectString,
    pub(crate) default_value: DirectReturnable,
    pub(crate) enabled: bool,
    pub(crate) rules: Vec<DirectRule>,
    pub(crate) id_type: DirectString,
    pub(crate) explicit_parameters: Option<Vec<DirectString>>,
    pub(crate) entity: DirectString,
    pub(crate) has_shared_params: Option<bool>,
    pub(crate) is_active: Option<bool>,
    pub(crate) version: Option<u32>,
    pub(crate) served_version: Option<u32>,
    pub(crate) target_app_ids: Option<Vec<DirectString>>,
    pub(crate) forward_all_exposures: Option<bool>,
    pub(crate) fields_used: Option<Vec<DirectString>>,
    pub(crate) use_new_layer_eval: Option<bool>,
    pub(crate) session_update_mode: Option<DirectString>,
}

#[cfg(test)]
impl super::ArchivedMmapDataV3 {
    pub(crate) fn dynamic_config_session_mode_for_test(&self, name: &str) -> Option<&str> {
        self.dynamic_configs
            .get(name)?
            .session_update_mode
            .as_ref()
            .map(|s| s.text.as_str())
    }
}

fn capture_strings(s: &[InternedString]) -> Vec<DirectString> {
    s.iter().map(Into::into).collect()
}

impl DirectSpec {
    pub(super) fn capture(s: &Spec) -> Result<Self, StatsigErr> {
        Ok(Self {
            checksum: s.checksum.as_ref().map(Into::into),
            spec_type: (&s._type).into(),
            salt: (&s.salt).into(),
            default_value: DirectReturnable::capture(&s.default_value)?,
            enabled: s.enabled,
            rules: s
                .rules
                .iter()
                .map(DirectRule::capture)
                .collect::<Result<_, _>>()?,
            id_type: (&s.id_type).into(),
            explicit_parameters: s
                .explicit_parameters
                .as_ref()
                .map(|v| capture_strings(v.as_slice())),
            entity: (&s.entity).into(),
            has_shared_params: s.has_shared_params,
            is_active: s.is_active,
            version: s.version,
            served_version: s.served_version,
            target_app_ids: s.target_app_ids.as_deref().map(capture_strings),
            forward_all_exposures: s.forward_all_exposures,
            fields_used: s.fields_used.as_deref().map(capture_strings),
            use_new_layer_eval: s.use_new_layer_eval,
            session_update_mode: s.session_update_mode.as_ref().map(Into::into),
        })
    }
}
#[derive(Archive, Serialize)]
pub(crate) struct DirectRule {
    pub(crate) name: DirectString,
    pub(crate) pass_percentage: f64,
    pub(crate) return_value: DirectReturnable,
    pub(crate) id: DirectString,
    pub(crate) salt: Option<DirectString>,
    pub(crate) conditions: Vec<DirectString>,
    pub(crate) id_type: DirectDynamicString,
    pub(crate) group_name: Option<DirectString>,
    pub(crate) config_delegate: Option<DirectString>,
    pub(crate) is_experiment_group: Option<bool>,
    pub(crate) sampling_rate: Option<u64>,
    pub(crate) shared_control_experiments: Option<Vec<(DirectString, DirectString)>>,
}

impl DirectRule {
    pub(super) fn capture(r: &Rule) -> Result<Self, StatsigErr> {
        Ok(Self {
            name: (&r.name).into(),
            pass_percentage: r.pass_percentage,
            return_value: DirectReturnable::capture(&r.return_value)?,
            id: (&r.id).into(),
            salt: r.salt.as_ref().map(Into::into),
            conditions: capture_strings(&r.conditions),
            id_type: (&r.id_type).into(),
            group_name: r.group_name.as_ref().map(Into::into),
            config_delegate: r.config_delegate.as_ref().map(Into::into),
            is_experiment_group: r.is_experiment_group,
            sampling_rate: r.sampling_rate,
            shared_control_experiments: r.shared_control_experiments.as_ref().map(|v| {
                v.iter()
                    .map(|e| ((&e.name).into(), (&e.control_group_id).into()))
                    .collect()
            }),
        })
    }
}
