//! Verification belongs to an installed returnable in one config. Its proof
//! and slot are archived together; the normalized object is already in the spec.

use crate::{
    StatsigErr,
    specs_adapter::remote_config_value_hydrator::{MmapRemoteValueProof, VerifiedRemoteValue},
    specs_response::{proto_specs::VerifiedRemoteConfigValues, spec_types::SpecsResponseFull},
};
use rkyv::{Archive, Serialize};
use std::collections::HashMap;

pub(super) type ProofList = Vec<(Slot, MmapRemoteValueProof)>;

#[derive(Archive, Serialize)]
pub(super) struct DirectProofs(pub(super) HashMap<String, ProofList>);

#[derive(Archive, Serialize, Clone, Copy)]
pub(super) enum Slot {
    Default,
    Rule(u32),
}

impl DirectProofs {
    pub(super) fn capture(
        s: &SpecsResponseFull,
        verified: &VerifiedRemoteConfigValues,
    ) -> Result<Self, StatsigErr> {
        let mut configs = HashMap::new();
        for (name, values) in verified {
            let Some(spec) = s.dynamic_configs.get(name) else {
                continue;
            };
            let spec = spec.as_spec_ref();
            let mut slots = HashMap::new();
            slots.insert(
                VerifiedRemoteValue::backing_identity(&spec.default_value),
                Slot::Default,
            );
            for (i, r) in spec.rules.iter().enumerate() {
                let i = u32::try_from(i).map_err(|_| {
                    StatsigErr::SerializationError(
                        "Remote value rule index exceeds archive limit".into(),
                    )
                })?;
                slots
                    .entry(VerifiedRemoteValue::backing_identity(&r.return_value))
                    .or_insert(Slot::Rule(i));
            }
            let mut proofs = Vec::new();
            for value in values.values() {
                let Some(slot) = slots.get(&VerifiedRemoteValue::backing_identity(&value.value))
                else {
                    continue;
                };
                if let Some(proof) = value.mmap_proof() {
                    proofs.push((*slot, proof))
                }
            }
            if !proofs.is_empty() {
                configs.insert(name.to_string(), proofs);
            }
        }
        Ok(Self(configs))
    }
}
