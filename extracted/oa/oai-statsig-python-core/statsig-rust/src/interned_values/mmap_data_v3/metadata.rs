use std::collections::HashMap;

use super::spec::*;
use crate::{
    StatsigErr,
    specs_response::{cmab_types::CMABConfig, param_store_types::*},
};
use rkyv::{Archive, Serialize};
use serde::Serialize as SerdeSerialize;
use serde_json::Value;

// serde_json numbers can carry more precision than f64. Keep the complete
// number spelling and object iteration order for JSON-valued public APIs.
#[derive(Archive, Serialize)]
#[rkyv(serialize_bounds(__S: rkyv::ser::Writer + rkyv::ser::Allocator, __S::Error: rkyv::rancor::Source))]
#[rkyv(bytecheck(bounds(__C:rkyv::validation::ArchiveContext)))]
pub(super) enum DirectJson {
    Null,
    Bool(bool),
    Number(String),
    String(String),
    Array(#[rkyv(omit_bounds)] Vec<DirectJson>),
    Object(#[rkyv(omit_bounds)] Vec<(String, DirectJson)>),
}

impl From<Value> for DirectJson {
    fn from(v: Value) -> Self {
        match v {
            Value::Null => Self::Null,
            Value::Bool(v) => Self::Bool(v),
            Value::Number(v) => Self::Number(v.to_string()),
            Value::String(v) => Self::String(v),
            Value::Array(v) => Self::Array(v.into_iter().map(Into::into).collect()),
            Value::Object(v) => Self::Object(v.into_iter().map(|(k, v)| (k, v.into())).collect()),
        }
    }
}

impl DirectJson {
    pub(super) fn capture(v: &impl SerdeSerialize) -> Result<Self, StatsigErr> {
        serde_json::to_value(v)
            .map(Into::into)
            .map_err(|error| StatsigErr::SerializationError(error.to_string()))
    }
}

#[derive(Archive, Serialize)]
pub(super) struct DirectParameterStore {
    parameters: HashMap<String, DirectParameter>,
    target_app_ids: Option<Vec<DirectString>>,
    version: Option<u32>,
    checksum: Option<DirectString>,
}

impl DirectParameterStore {
    pub(super) fn capture(store: &ParameterStore) -> Self {
        Self {
            parameters: store
                .parameters
                .iter()
                .map(|(k, v)| (k.clone(), DirectParameter::capture(v)))
                .collect(),
            target_app_ids: store
                .target_app_ids
                .as_ref()
                .map(|v| v.iter().map(Into::into).collect()),
            version: store.version,
            checksum: store.checksum.as_ref().map(Into::into),
        }
    }
}

#[derive(Archive, Serialize)]
pub(super) struct DirectCMAB {
    salt: String,
    target_app_ids: Option<Vec<DirectString>>,
    default_value: DirectReturnable,
    id_type: DirectDynamicString,
    enabled: bool,
    version: u32,
    sample_rate: f64,
    higher_is_better: bool,
    groups: Vec<(String, DirectReturnable, DirectString)>,
    config: Option<DirectJson>,
    targeting_gate_name: Option<DirectString>,
}
impl DirectCMAB {
    pub(super) fn capture(v: &CMABConfig) -> Result<Self, StatsigErr> {
        Ok(Self {
            salt: v.salt.clone(),
            target_app_ids: v
                .target_app_ids
                .as_ref()
                .map(|v| v.iter().map(Into::into).collect()),
            default_value: DirectReturnable::capture(&v.default_value)?,
            id_type: (&v.id_type).into(),
            enabled: v.enabled,
            version: v.version,
            sample_rate: v.sample_rate,
            higher_is_better: v.higher_is_better,
            groups: v
                .groups
                .iter()
                .map(|g| {
                    Ok((
                        g.name.clone(),
                        DirectReturnable::capture(&g.parameter_values)?,
                        (&g.id).into(),
                    ))
                })
                .collect::<Result<_, StatsigErr>>()?,
            config: v.config.as_ref().map(DirectJson::capture).transpose()?,
            targeting_gate_name: v.targeting_gate_name.as_ref().map(Into::into),
        })
    }
}

#[derive(Archive, Serialize)]
enum DirectParameter {
    StaticValue {
        name: Option<String>,
        ref_type: String,
        param_type: String,
        value: DirectJson,
    },
    Gate {
        name: Option<String>,
        ref_type: String,
        param_type: String,
        gate_name: String,
        pass_value: DirectJson,
        fail_value: DirectJson,
    },
    DynamicConfig {
        name: Option<String>,
        ref_type: String,
        param_type: String,
        config_name: String,
        param_name: String,
    },
    Experiment {
        name: Option<String>,
        ref_type: String,
        param_type: String,
        experiment_name: String,
        param_name: String,
    },
    Layer {
        name: Option<String>,
        ref_type: String,
        param_type: String,
        layer_name: String,
        param_name: String,
    },
}
impl DirectParameter {
    fn capture(p: &Parameter) -> Self {
        match p {
            Parameter::StaticValue(p) => Self::StaticValue {
                name: p.name.clone(),
                ref_type: p.ref_type.clone(),
                param_type: p.param_type.clone(),
                value: p.value.clone().into(),
            },
            Parameter::Gate(p) => Self::Gate {
                name: p.name.clone(),
                ref_type: p.ref_type.clone(),
                param_type: p.param_type.clone(),
                gate_name: p.gate_name.clone(),
                pass_value: p.pass_value.clone().into(),
                fail_value: p.fail_value.clone().into(),
            },
            Parameter::DynamicConfig(p) => Self::DynamicConfig {
                name: p.name.clone(),
                ref_type: p.ref_type.clone(),
                param_type: p.param_type.clone(),
                config_name: p.config_name.clone(),
                param_name: p.param_name.clone(),
            },
            Parameter::Experiment(p) => Self::Experiment {
                name: p.name.clone(),
                ref_type: p.ref_type.clone(),
                param_type: p.param_type.clone(),
                experiment_name: p.experiment_name.clone(),
                param_name: p.param_name.clone(),
            },
            Parameter::Layer(p) => Self::Layer {
                name: p.name.clone(),
                ref_type: p.ref_type.clone(),
                param_type: p.param_type.clone(),
                layer_name: p.layer_name.clone(),
                param_name: p.param_name.clone(),
            },
        }
    }
}
