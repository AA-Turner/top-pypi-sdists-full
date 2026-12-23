use std::collections::HashMap;
use std::hash::BuildHasher;
use std::sync::{Arc, Weak};

use parking_lot::Mutex;

use crate::interned_string::InternedString;
use crate::specs_response::spec_types::SpecsResponseFull;
use crate::specs_response::statsig_config_specs as pb;

/// The producer's successfully published changes to the maps that CopyPrev seeds.
#[derive(Default)]
pub(crate) struct ProtobufMapChanges {
    pub(crate) reused_seed: bool,
    feature_gates: Vec<InternedString>,
    dynamic_configs: Vec<InternedString>,
    layer_configs: Vec<InternedString>,
    conditions: Vec<InternedString>,
    param_stores: Vec<InternedString>,
}

impl ProtobufMapChanges {
    pub(super) fn new(reused_seed: bool) -> Self {
        Self {
            reused_seed,
            ..Self::default()
        }
    }

    pub(super) fn record_entity(&mut self, kind: pb::SpecsEnvelopeKind, name: &str) {
        let keys = match kind {
            pb::SpecsEnvelopeKind::FeatureGate => &mut self.feature_gates,
            pb::SpecsEnvelopeKind::DynamicConfig => &mut self.dynamic_configs,
            pb::SpecsEnvelopeKind::LayerConfig => &mut self.layer_configs,
            pb::SpecsEnvelopeKind::Condition => &mut self.conditions,
            pb::SpecsEnvelopeKind::ParamStore => &mut self.param_stores,
            _ => return,
        };
        keys.push(InternedString::from_str_ref(name));
    }

    pub(super) fn record_deletions(&mut self, deletions: &pb::RulesetsResponseDeletions) {
        for (keys, deleted) in [
            (&mut self.feature_gates, &deletions.feature_gates),
            (&mut self.dynamic_configs, &deletions.dynamic_configs),
            (&mut self.layer_configs, &deletions.layer_configs),
            (&mut self.conditions, &deletions.condition_map),
            (&mut self.param_stores, &deletions.param_stores),
        ] {
            keys.extend(
                deleted
                    .iter()
                    .map(|name| InternedString::from_str_ref(name)),
            );
        }
    }

    fn reconcile(self, retired: &mut SpecsResponseFull, current: &SpecsResponseFull) {
        reconcile_map(
            &mut retired.feature_gates.0,
            &current.feature_gates.0,
            self.feature_gates,
        );
        reconcile_map(
            &mut retired.dynamic_configs.0,
            &current.dynamic_configs.0,
            self.dynamic_configs,
        );
        reconcile_map(
            &mut retired.layer_configs.0,
            &current.layer_configs.0,
            self.layer_configs,
        );
        reconcile_map(
            &mut retired.condition_map,
            &current.condition_map,
            self.conditions,
        );
        match &current.param_stores {
            Some(stores) => reconcile_map(
                retired.param_stores.get_or_insert_with(HashMap::new),
                stores,
                self.param_stores,
            ),
            None => retired.param_stores = None,
        }
    }
}

fn reconcile_map<V: Clone, S: BuildHasher>(
    retired: &mut HashMap<InternedString, V, S>,
    current: &HashMap<InternedString, V, S>,
    changed: Vec<InternedString>,
) {
    for key in changed {
        match current.get(&key) {
            Some(value) => {
                retired.insert(key, value.clone());
            }
            None => {
                retired.remove(&key);
            }
        }
    }
}

struct RetiredSnapshot {
    snapshot: Arc<SpecsResponseFull>,
    successor: Weak<SpecsResponseFull>,
    changes: ProtobufMapChanges,
}

impl RetiredSnapshot {
    fn is_predecessor_of(&self, current: &Arc<SpecsResponseFull>) -> bool {
        std::ptr::eq(self.successor.as_ptr(), Arc::as_ptr(current))
    }
}

#[derive(Default)]
struct ReuseSlot {
    retired: Option<RetiredSnapshot>,
    pinned: Weak<SpecsResponseFull>,
    previous_overlap: bool,
}

/// Retains at most one predecessor and claims it only when no reader can still use it.
#[derive(Default)]
pub(crate) struct ProtobufMapReuse(Mutex<ReuseSlot>);

impl ProtobufMapReuse {
    pub(crate) fn publish(
        &self,
        predecessor: &Arc<SpecsResponseFull>,
        successor: &Arc<SpecsResponseFull>,
        changes: ProtobufMapChanges,
    ) {
        // Drops can walk large maps, so leave the slot unlocked while dropping the old snapshot.
        let old = {
            let mut slot = self.0.lock();
            // A preloaded mmap snapshot can stay pinned indefinitely. Skip retention
            // only when readers overlap across two consecutive publications.
            let overlap = slot.pinned.strong_count() > 0 && Arc::strong_count(predecessor) > 1;
            let skip = overlap && slot.previous_overlap;
            slot.previous_overlap = overlap;
            if skip {
                slot.pinned = Arc::downgrade(predecessor);
                slot.retired.take()
            } else {
                slot.pinned = Weak::new();
                slot.retired.replace(RetiredSnapshot {
                    snapshot: Arc::clone(predecessor),
                    successor: Arc::downgrade(successor),
                    changes,
                })
            }
        };
        drop(old);
    }

    pub(crate) fn discard_stale(&self, current: &Arc<SpecsResponseFull>) {
        let old = self
            .0
            .lock()
            .retired
            .take_if(|retired| !retired.is_predecessor_of(current));
        drop(old);
    }

    pub(super) fn take_for(&self, current: &Arc<SpecsResponseFull>) -> Option<SpecsResponseFull> {
        let retired = {
            let mut slot = self.0.lock();
            let retired = slot
                .retired
                .take_if(|retired| retired.is_predecessor_of(current))?;
            // A hint for retention only. try_unwrap still decides exclusivity.
            if Arc::strong_count(&retired.snapshot) > 1 {
                slot.pinned = Arc::downgrade(&retired.snapshot);
            }
            retired
        };
        let mut values = Arc::try_unwrap(retired.snapshot).ok()?;
        retired.changes.reconcile(&mut values, current);
        Some(values)
    }
}

#[cfg(test)]
#[path = "../__tests__/protobuf_map_reuse_tests.rs"]
mod tests;
