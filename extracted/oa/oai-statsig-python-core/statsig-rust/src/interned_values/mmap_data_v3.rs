//! Store resolved evaluator data and restore the indexes used to read it.
//! In a split snapshot, each config stays in one archive with its rules,
//! values and verification records. Offsets stay local to each file.
//!
//! Loading builds one config lookup for this SDK key across all parts.
//! Each entry points into one of this key's mappings. Loading also restores
//! settings and other metadata that need owned Rust values.

mod condition;
mod metadata;
mod remote;
mod spec;

use std::{collections::HashMap, sync::Arc};

use crate::{
    StatsigErr, hashing,
    interned_string::InternedString,
    specs_response::{
        proto_specs::{SpecsFieldChecksums, VerifiedRemoteConfigValues},
        spec_types::SpecsResponseFull,
        specs_hash_map::{SpecPointer, SpecsHashMap},
    },
};
pub(crate) use condition::ArchivedDirectTarget;
use condition::DirectCondition;
use metadata::{ArchivedDirectJson, DirectCMAB, DirectJson, DirectParameterStore};
use rkyv::{Archive, Serialize};
pub(crate) use spec::{
    ArchivedDirectReturnable, ArchivedDirectRule, ArchivedDirectSpec, ArchivedDirectString,
    intern_strings,
};
use spec::{DirectRule, DirectSpec};

#[derive(Archive, Serialize)]
pub(crate) struct MmapDataV3 {
    pub(crate) magic: [u8; 8],
    pub(crate) format_version: u32,
    pub(crate) time: u64,
    pub(crate) checksum: Option<String>,
    has_updates: bool,
    company_id: Option<String>,
    response_format: Option<String>,
    feature_gates: HashMap<String, DirectSpec>,
    dynamic_configs: HashMap<String, DirectSpec>,
    layer_configs: HashMap<String, DirectSpec>,
    condition_map: HashMap<String, DirectCondition>,
    param_stores: Option<HashMap<String, DirectParameterStore>>,
    cmab_configs: Option<HashMap<String, DirectCMAB>>,
    override_rules: Option<HashMap<String, DirectRule>>,
    app_id: Option<DirectJson>,
    default_environment: Option<String>,
    diagnostics: Option<HashMap<String, f64>>,
    experiment_to_layer: HashMap<String, String>,
    hashed_sdk_keys_to_app_ids: Option<HashMap<String, DirectJson>>,
    id_lists: Option<HashMap<String, bool>>,
    overrides: Option<DirectJson>,
    sdk_configs: Option<HashMap<String, DirectJson>>,
    sdk_flags: Option<HashMap<String, bool>>,
    sdk_keys_to_app_ids: Option<HashMap<String, DirectJson>>,
    session_replay_info: Option<DirectJson>,
    auto_capture_settings: Option<DirectJson>,
    gcir_config: Option<DirectJson>,
    field_checksums: SpecsFieldChecksums,
    remote_proofs: remote::DirectProofs,
}

#[derive(Archive, Serialize)]
pub(crate) struct ConfigEntry {
    name: String,
    spec: DirectSpec,
    proofs: remote::ProofList,
}

#[derive(Archive, Serialize)]
pub(crate) struct ConfigPart<'a> {
    magic: [u8; 8],
    version: u32,
    #[rkyv(with = rkyv::with::InlineAsBox)]
    entries: &'a [ConfigEntry],
}

impl<'a> ConfigPart<'a> {
    const MAGIC: [u8; 8] = *b"STGCFG01";

    pub(crate) fn new(entries: &'a [ConfigEntry]) -> Self {
        Self {
            magic: Self::MAGIC,
            version: MmapDataV3::FORMAT_VERSION,
            entries,
        }
    }
}

impl MmapDataV3 {
    const SPLIT_MAGIC: [u8; 8] = *b"STGMAIN1";

    pub(crate) fn take_configs(&mut self) -> Vec<ConfigEntry> {
        self.magic = Self::SPLIT_MAGIC;
        let mut entries: Vec<_> = self
            .dynamic_configs
            .drain()
            .map(|(name, spec)| {
                let proofs = self.remote_proofs.0.remove(&name).unwrap_or_default();
                ConfigEntry { name, spec, proofs }
            })
            .collect();
        entries.sort_unstable_by(|left, right| left.name.cmp(&right.name));
        entries
    }

    pub(crate) const FORMAT_VERSION: u32 = 7;
    pub(crate) const MAGIC: [u8; 8] = *b"STGEVAL3";

    pub(crate) fn supports_response_format(format: Option<&str>) -> bool {
        matches!(format, None | Some("v2" | "dcs-v2"))
    }

    pub(crate) fn from_specs(
        s: &SpecsResponseFull,
        verified: &VerifiedRemoteConfigValues,
    ) -> Result<Self, StatsigErr> {
        let capture_specs = |m: &SpecsHashMap| {
            m.iter()
                .map(|(k, v)| Ok((k.to_string(), DirectSpec::capture(v.as_spec_ref())?)))
                .collect::<Result<_, StatsigErr>>()
        };
        let capture_dynamic_map = |m: &HashMap<String, crate::DynamicValue>| {
            m.iter()
                .map(|(k, v)| (k.clone(), v.json_value.clone().into()))
                .collect()
        };
        Ok(Self {
            remote_proofs: remote::DirectProofs::capture(s, verified)?,
            magic: Self::MAGIC,
            format_version: Self::FORMAT_VERSION,
            time: s.time,
            checksum: s.checksum.clone(),
            has_updates: s.has_updates,
            company_id: s.company_id.clone(),
            response_format: s.response_format.clone(),
            feature_gates: capture_specs(&s.feature_gates)?,
            dynamic_configs: capture_specs(&s.dynamic_configs)?,
            layer_configs: capture_specs(&s.layer_configs)?,
            condition_map: {
                let mut targets = HashMap::new();
                s.condition_map
                    .iter()
                    .map(|(name, condition)| {
                        Ok((
                            name.to_string(),
                            DirectCondition::capture(condition, &mut targets)?,
                        ))
                    })
                    .collect::<Result<_, StatsigErr>>()?
            },
            param_stores: s.param_stores.as_ref().map(|m| {
                m.iter()
                    .map(|(k, v)| (k.to_string(), DirectParameterStore::capture(v)))
                    .collect()
            }),
            cmab_configs: s
                .cmab_configs
                .as_ref()
                .map(|m| {
                    m.iter()
                        .map(|(k, v)| Ok((k.clone(), DirectCMAB::capture(v)?)))
                        .collect::<Result<_, StatsigErr>>()
                })
                .transpose()?,
            override_rules: s
                .override_rules
                .as_ref()
                .map(|m| {
                    m.iter()
                        .map(|(k, v)| Ok((k.clone(), DirectRule::capture(v)?)))
                        .collect::<Result<_, StatsigErr>>()
                })
                .transpose()?,
            app_id: s.app_id.as_ref().map(|v| v.json_value.clone().into()),
            default_environment: s.default_environment.clone(),
            diagnostics: s.diagnostics.clone(),
            experiment_to_layer: s.experiment_to_layer.as_ref().clone(),
            id_lists: s.id_lists.clone(),
            sdk_flags: s.sdk_flags.clone(),
            hashed_sdk_keys_to_app_ids: s
                .hashed_sdk_keys_to_app_ids
                .as_ref()
                .map(capture_dynamic_map),
            sdk_configs: s.sdk_configs.as_ref().map(capture_dynamic_map),
            sdk_keys_to_app_ids: s.sdk_keys_to_app_ids.as_ref().map(capture_dynamic_map),
            overrides: s.overrides.as_ref().map(DirectJson::capture).transpose()?,
            session_replay_info: s
                .session_replay_info
                .as_ref()
                .map(DirectJson::capture)
                .transpose()?,
            auto_capture_settings: s
                .auto_capture_settings
                .as_ref()
                .map(DirectJson::capture)
                .transpose()?,
            gcir_config: s
                .gcir_config
                .as_ref()
                .map(DirectJson::capture)
                .transpose()?,
            field_checksums: SpecsFieldChecksums::from_specs(s),
        })
    }
}
fn intern_key(s: &'static rkyv::string::ArchivedString) -> InternedString {
    InternedString::from_static(hashing::hash_one(s.as_bytes()), s.as_str())
}

type ArchivedNamed<T> =
    rkyv::collections::swiss_table::ArchivedHashMap<rkyv::string::ArchivedString, T>;

impl ArchivedConfigPart<'_> {
    pub(crate) fn len(&self) -> usize {
        self.entries.len()
    }

    pub(crate) fn validate<'a>(&'a self, previous: &mut Option<&'a str>) -> bool {
        if self.magic != ConfigPart::MAGIC
            || self.version.to_native() != MmapDataV3::FORMAT_VERSION
            || self.entries.is_empty()
        {
            return false;
        }
        for config in self.entries.iter() {
            let name = config.name.as_str();
            if previous.is_some_and(|p| p >= name) {
                return false;
            }
            *previous = Some(name);
        }
        true
    }

    pub(crate) fn attach(
        &'static self,
        configs: &mut SpecsHashMap,
        verified: &mut VerifiedRemoteConfigValues,
    ) -> Result<(), StatsigErr> {
        for entry in self.entries.iter() {
            let key = intern_key(&entry.name);
            remote::restore_config(verified, &entry.name, &entry.spec, &entry.proofs)?;
            if configs
                .0
                .insert(key, SpecPointer::from_direct_mmap(&entry.spec))
                .is_some()
            {
                return Err(StatsigErr::SerializationError(
                    "Duplicate config in evaluator snapshot".into(),
                ));
            }
        }
        Ok(())
    }
}

impl ArchivedMmapDataV3 {
    pub(crate) fn valid_main(&self, split: bool) -> bool {
        let valid = if split {
            self.magic == MmapDataV3::SPLIT_MAGIC
                && self.dynamic_configs.is_empty()
                && self.remote_proofs.0.is_empty()
        } else {
            self.magic == MmapDataV3::MAGIC
        };
        valid
            && self.format_version.to_native() == MmapDataV3::FORMAT_VERSION
            && self.has_updates
            && self.time.to_native() != 0
            && MmapDataV3::supports_response_format(
                self.response_format.as_ref().map(|format| format.as_str()),
            )
    }

    pub(crate) fn materialize(
        &'static self,
    ) -> Result<
        (
            SpecsResponseFull,
            SpecsFieldChecksums,
            VerifiedRemoteConfigValues,
        ),
        StatsigErr,
    > {
        let attach_specs = |m: &'static ArchivedNamed<ArchivedDirectSpec>| {
            SpecsHashMap(
                m.iter()
                    .map(|(k, v)| (intern_key(k), SpecPointer::from_direct_mmap(v)))
                    .collect(),
            )
        };
        let restore_dynamic_map = |m: &ArchivedNamed<ArchivedDirectJson>| {
            m.iter()
                .map(|(k, v)| Ok((k.to_string(), crate::DynamicValue::from(v.value()?))))
                .collect::<Result<_, StatsigErr>>()
        };
        let s = SpecsResponseFull {
            time: self.time.to_native(),
            checksum: self.checksum.as_ref().map(ToString::to_string),
            has_updates: self.has_updates,
            company_id: self.company_id.as_ref().map(ToString::to_string),
            response_format: self.response_format.as_ref().map(ToString::to_string),
            feature_gates: attach_specs(&self.feature_gates),
            dynamic_configs: attach_specs(&self.dynamic_configs),
            layer_configs: attach_specs(&self.layer_configs),
            condition_map: {
                let mut targets = HashMap::new();
                self.condition_map
                    .iter()
                    .map(|(k, v)| (intern_key(k), v.restore(&mut targets)))
                    .collect()
            },
            param_stores: self
                .param_stores
                .as_ref()
                .map(|m| {
                    m.iter()
                        .map(|(k, v)| Ok((intern_key(k), v.restore()?)))
                        .collect::<Result<_, StatsigErr>>()
                })
                .transpose()?,
            cmab_configs: self
                .cmab_configs
                .as_ref()
                .map(|m| {
                    m.iter()
                        .map(|(k, v)| Ok((k.to_string(), v.restore()?)))
                        .collect::<Result<_, StatsigErr>>()
                })
                .transpose()?,
            override_rules: self.override_rules.as_ref().map(|m| {
                m.iter()
                    .map(|(k, v)| (k.to_string(), v.to_rule()))
                    .collect()
            }),
            app_id: self
                .app_id
                .as_ref()
                .map(|v| v.value().map(crate::DynamicValue::from))
                .transpose()?,
            default_environment: self.default_environment.as_ref().map(ToString::to_string),
            diagnostics: self.diagnostics.as_ref().map(|m| {
                m.iter()
                    .map(|(k, v)| (k.to_string(), v.to_native()))
                    .collect()
            }),
            experiment_to_layer: Arc::new(
                self.experiment_to_layer
                    .iter()
                    .map(|(k, v)| (k.to_string(), v.to_string()))
                    .collect(),
            ),
            id_lists: self
                .id_lists
                .as_ref()
                .map(|m| m.iter().map(|(k, v)| (k.to_string(), *v)).collect()),
            sdk_flags: self
                .sdk_flags
                .as_ref()
                .map(|m| m.iter().map(|(k, v)| (k.to_string(), *v)).collect()),
            hashed_sdk_keys_to_app_ids: self
                .hashed_sdk_keys_to_app_ids
                .as_ref()
                .map(restore_dynamic_map)
                .transpose()?,
            sdk_configs: self
                .sdk_configs
                .as_ref()
                .map(restore_dynamic_map)
                .transpose()?,
            sdk_keys_to_app_ids: self
                .sdk_keys_to_app_ids
                .as_ref()
                .map(restore_dynamic_map)
                .transpose()?,
            overrides: self
                .overrides
                .as_ref()
                .map(ArchivedDirectJson::restore)
                .transpose()?,
            session_replay_info: self
                .session_replay_info
                .as_ref()
                .map(ArchivedDirectJson::restore)
                .transpose()?,
            auto_capture_settings: self
                .auto_capture_settings
                .as_ref()
                .map(ArchivedDirectJson::restore)
                .transpose()?,
            gcir_config: self
                .gcir_config
                .as_ref()
                .map(ArchivedDirectJson::restore)
                .transpose()?,
        };
        let checksums =
            rkyv::deserialize::<SpecsFieldChecksums, rkyv::rancor::Error>(&self.field_checksums)
                .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
        Ok((
            s,
            checksums,
            self.remote_proofs.restore(&self.dynamic_configs)?,
        ))
    }
}

#[cfg(test)]
mod tests;
