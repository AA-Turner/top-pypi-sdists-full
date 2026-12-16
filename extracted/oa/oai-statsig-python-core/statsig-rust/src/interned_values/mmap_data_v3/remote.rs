//! Tie each remote value's verification record to a config default or rule.
//! The archive keeps the parsed value in the spec and omits the raw payload.
//! Preload indexes those values by config and digest.
//! A refresh can skip the download when the SHA-256 and metadata match.

use super::{
    ArchivedConfigPart, ArchivedDirectReturnable, ArchivedDirectSpec, ArchivedMmapDataV3,
    ArchivedNamed, intern_key,
};
use crate::{
    StatsigErr,
    specs_adapter::remote_config_value_hydrator::{
        MmapRemoteValueProof, PublishedValueIndex, VerifiedRemoteValue,
    },
    specs_response::{proto_specs::VerifiedRemoteConfigValues, spec_types::SpecsResponseFull},
};
use rkyv::{Archive, Serialize};
use std::{collections::HashMap, sync::Arc};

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
impl ArchivedDirectProofs {
    pub(super) fn restore(
        &'static self,
        configs: &'static ArchivedNamed<ArchivedDirectSpec>,
    ) -> Result<VerifiedRemoteConfigValues, StatsigErr> {
        let mut verified = VerifiedRemoteConfigValues::new();
        for (name, proofs) in self.0.iter() {
            let spec = configs.get(name.as_str()).ok_or_else(invalid)?;
            restore_config(&mut verified, name, spec, proofs)?;
        }
        Ok(verified)
    }
}

impl ArchivedMmapDataV3 {
    pub(crate) fn index_verified_values<'a>(
        &'a self,
        parts: impl Iterator<Item = &'a ArchivedConfigPart<'static>>,
    ) -> Result<PublishedValueIndex<'a>, StatsigErr> {
        let mut index = PublishedValueIndex::default();
        let mut add = |spec: &'a ArchivedDirectSpec, proofs: &rkyv::Archived<ProofList>| {
            // Share the reader's slot and duplicate-digest checks without materializing values.
            read_proofs(spec, proofs, |proof, slot| index.insert(proof, slot)).map(|_| ())
        };
        for (name, proofs) in self.remote_proofs.0.iter() {
            let spec = self
                .dynamic_configs
                .get(name.as_str())
                .ok_or_else(invalid)?;
            add(spec, proofs)?;
        }
        for part in parts {
            for entry in part.entries.iter() {
                add(&entry.spec, &entry.proofs)?;
            }
        }
        Ok(index)
    }
}

fn invalid() -> StatsigErr {
    StatsigErr::SerializationError("Invalid evaluator archive remote value proof".into())
}

pub(super) fn restore_config(
    verified: &mut VerifiedRemoteConfigValues,
    name: &'static rkyv::string::ArchivedString,
    spec: &'static ArchivedDirectSpec,
    proofs: &rkyv::Archived<ProofList>,
) -> Result<(), StatsigErr> {
    if proofs.is_empty() {
        return Ok(());
    }
    let values = read_proofs(spec, proofs, |proof, value| {
        VerifiedRemoteValue::from_verified_mmap(proof, value.to_returnable()).map(Arc::new)
    })?;
    verified.insert(intern_key(name), Arc::new(values));
    Ok(())
}

fn read_proofs<'a, T>(
    spec: &'a ArchivedDirectSpec,
    proofs: &rkyv::Archived<ProofList>,
    mut restore: impl FnMut(&MmapRemoteValueProof, &'a ArchivedDirectReturnable) -> Option<T>,
) -> Result<HashMap<String, T>, StatsigErr> {
    let mut values = HashMap::with_capacity(proofs.len());
    for entry in proofs.iter() {
        let value = match entry.0 {
            ArchivedSlot::Default => &spec.default_value,
            ArchivedSlot::Rule(index) => {
                &spec
                    .rules
                    .get(index.to_native() as usize)
                    .ok_or_else(invalid)?
                    .return_value
            }
        };
        let proof: MmapRemoteValueProof =
            rkyv::deserialize::<_, rkyv::rancor::Error>(&entry.1).map_err(|_| invalid())?;
        let value = restore(&proof, value).ok_or_else(invalid)?;
        if values.insert(proof.sha256, value).is_some() {
            return Err(invalid());
        }
    }
    Ok(values)
}
