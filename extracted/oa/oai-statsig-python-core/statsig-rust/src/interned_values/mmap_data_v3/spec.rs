use std::{collections::HashMap, sync::Arc};

use crate::{
    StatsigErr,
    evaluation::{
        dynamic_returnable::{DynamicReturnable, DynamicReturnableValue},
        dynamic_string::DynamicString,
        rkyv_value::RkyvValue,
    },
    interned_string::{InternedString, InternedStringValue},
    interned_values::interned_store::intern_verified_returnable,
    specs_response::{
        explicit_params::ExplicitParameters,
        spec_types::{Rule, SharedControlExperiment, SharedControlExperiments, Spec},
    },
};
use rkyv::{Archive, Serialize};

#[derive(Archive, Serialize)]
#[rkyv(derive(PartialEq))]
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

impl ArchivedDirectString {
    pub(crate) fn as_str(&self) -> &str {
        self.text.as_str()
    }
    pub(crate) fn to_interned(&'static self) -> InternedString {
        InternedString::from_static(self.hash.to_native(), self.as_str())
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

impl ArchivedDirectDynamicString {
    pub(crate) fn to_dynamic(&'static self) -> DynamicString {
        DynamicString {
            value: self.value.to_interned(),
            lowercased_value: self.lowercased_value.to_interned(),
            hash_value: self.hash_value.to_native(),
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

impl ArchivedDirectReturnable {
    pub(crate) fn json_hash(&self) -> Option<u64> {
        match self {
            Self::Json { hash, .. } => Some(hash.to_native()),
            _ => None,
        }
    }

    /// Copy a verified value before the writer drops its temporary mapping.
    /// An unreadable value is a cache miss. An interner collision stops publication.
    pub(crate) fn copy_verified_json(&self) -> Result<Option<DynamicReturnable>, StatsigErr> {
        let Self::Json {
            hash,
            stable_hash,
            value,
        } = self
        else {
            return Ok(None);
        };
        let Ok(owned) = rkyv::deserialize::<_, rkyv::rancor::Error>(value) else {
            return Ok(None);
        };
        intern_verified_returnable(hash.to_native(), stable_hash.to_native(), owned).map(Some)
    }

    pub(crate) fn to_returnable(&'static self) -> DynamicReturnable {
        match self {
            Self::Null => DynamicReturnable::empty(),
            Self::Bool(v) => DynamicReturnable::from_bool(*v),
            Self::Json {
                hash,
                stable_hash,
                value,
            } => DynamicReturnable::from_cached_value(
                hash.to_native(),
                DynamicReturnableValue::JsonArchived(value),
                stable_hash.to_native(),
            ),
        }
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
    pub(crate) parameter_sources: Option<Vec<DirectLayerParameterSource>>,
}

#[derive(Archive, Serialize)]
pub(crate) struct DirectLayerParameterSource {
    pub(crate) layer_name: DirectString,
    pub(crate) parameter_names: Vec<DirectString>,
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
pub(crate) fn intern_strings(
    s: &'static rkyv::vec::ArchivedVec<ArchivedDirectString>,
) -> Vec<InternedString> {
    s.iter().map(ArchivedDirectString::to_interned).collect()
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
            parameter_sources: None,
        })
    }
}
impl ArchivedDirectSpec {
    pub(crate) fn materialize_explicit_parameters(&'static self) -> Option<ExplicitParameters> {
        self.explicit_parameters
            .as_ref()
            .map(|values| ExplicitParameters::from_interned(intern_strings(values)))
    }

    pub(crate) fn to_spec(&'static self, parameters: Option<&ExplicitParameters>) -> Spec {
        Spec {
            checksum: self
                .checksum
                .as_ref()
                .map(ArchivedDirectString::to_interned),
            _type: self.spec_type.to_interned(),
            salt: self.salt.to_interned(),
            default_value: self.default_value.to_returnable(),
            enabled: self.enabled,
            rules: self.rules.iter().map(ArchivedDirectRule::to_rule).collect(),
            id_type: self.id_type.to_interned(),
            explicit_parameters: parameters.cloned(),
            entity: self.entity.to_interned(),
            has_shared_params: self.has_shared_params.as_ref().copied(),
            is_active: self.is_active.as_ref().copied(),
            version: self.version.as_ref().map(|v| v.to_native()),
            served_version: self.served_version.as_ref().map(|v| v.to_native()),
            target_app_ids: self.target_app_ids.as_ref().map(intern_strings),
            forward_all_exposures: self.forward_all_exposures.as_ref().copied(),
            fields_used: self.fields_used.as_ref().map(intern_strings),
            use_new_layer_eval: self.use_new_layer_eval.as_ref().copied(),
            session_update_mode: self
                .session_update_mode
                .as_ref()
                .map(ArchivedDirectString::to_interned),
        }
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

impl ArchivedDirectRule {
    pub(crate) fn shared_control_experiments(&'static self) -> Option<SharedControlExperiments> {
        self.shared_control_experiments.as_ref().map(|v| {
            v.iter()
                .map(|entry| SharedControlExperiment {
                    name: entry.0.to_interned(),
                    control_group_id: entry.1.to_interned(),
                })
                .collect::<Vec<_>>()
                .into()
        })
    }
    pub(super) fn to_rule(&'static self) -> Rule {
        Rule {
            name: self.name.to_interned(),
            pass_percentage: self.pass_percentage.to_native(),
            return_value: self.return_value.to_returnable(),
            id: self.id.to_interned(),
            salt: self.salt.as_ref().map(ArchivedDirectString::to_interned),
            conditions: intern_strings(&self.conditions),
            id_type: self.id_type.to_dynamic(),
            group_name: self
                .group_name
                .as_ref()
                .map(ArchivedDirectString::to_interned),
            config_delegate: self
                .config_delegate
                .as_ref()
                .map(ArchivedDirectString::to_interned),
            is_experiment_group: self.is_experiment_group.as_ref().copied(),
            sampling_rate: self.sampling_rate.as_ref().map(|v| v.to_native()),
            shared_control_experiments: self.shared_control_experiments(),
        }
    }
}
