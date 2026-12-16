//! Loading policy is response metadata, independent of remote value metadata.
//! Reading it does not enable lazy loading; the local SDK control must also opt in.

use serde::Deserialize;
use serde_json::value::RawValue;

use super::statsig_config_specs as pb;

/// The effective policy. Unknown, absent, empty, or malformed values stay eager.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub enum DynamicConfigLoadMode {
    #[default]
    Eager,
    Lazy,
}

impl DynamicConfigLoadMode {
    pub fn from_wire(entity: &str, load_mode: Option<&str>) -> Self {
        if entity == "dynamic_config" && load_mode == Some("lazy") {
            Self::Lazy
        } else {
            Self::Eager
        }
    }

    /// Reads only the policy and entity from a JSON dynamic-config entry. Values
    /// and rules remain raw, including remote pointers and unusual number lexemes.
    pub fn from_json_spec(raw: &str) -> Self {
        #[derive(Deserialize)]
        struct Policy<'a> {
            #[serde(borrow)]
            entity: Option<&'a RawValue>,
            #[serde(rename = "loadMode", borrow)]
            load_mode: Option<&'a RawValue>,
        }
        let Ok(policy) = serde_json::from_str::<Policy<'_>>(raw) else {
            return Self::Eager;
        };
        let entity = policy
            .entity
            .and_then(|value| serde_json::from_str::<String>(value.get()).ok());
        let load_mode = policy
            .load_mode
            .and_then(|value| serde_json::from_str::<String>(value.get()).ok());
        Self::from_wire(entity.as_deref().unwrap_or_default(), load_mode.as_deref())
    }

    /// Call only for a DynamicConfig envelope. The same wire Spec message is
    /// shared by gates and layers, whose policies do not request lazy DC loading.
    pub fn from_protobuf_spec(spec: &pb::Spec) -> Self {
        if spec.entity == pb::EntityType::EntityDynamicConfig as i32
            && spec.load_mode == Some(pb::LoadMode::Lazy as i32)
        {
            Self::Lazy
        } else {
            Self::Eager
        }
    }
}

#[cfg(test)]
#[path = "__tests__/dynamic_config_load_mode_tests.rs"]
mod tests;
