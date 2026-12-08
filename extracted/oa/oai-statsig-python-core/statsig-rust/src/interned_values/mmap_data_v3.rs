//! Self-contained post-hydration evaluator archive. Each SDK handle resolves
//! data in this mapping, even when another project has the same entity name.
mod condition;
mod metadata;
mod remote;
mod spec;

use std::collections::HashMap;

use crate::{
    StatsigErr,
    specs_response::{
        proto_specs::{SpecsFieldChecksums, VerifiedRemoteConfigValues},
        spec_types::SpecsResponseFull,
        specs_hash_map::SpecsHashMap,
    },
};
use condition::DirectCondition;
use metadata::{DirectCMAB, DirectJson, DirectParameterStore};
use rkyv::{Archive, Serialize};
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

    pub(crate) const FORMAT_VERSION: u32 = 6;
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
            experiment_to_layer: s.experiment_to_layer.clone(),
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
