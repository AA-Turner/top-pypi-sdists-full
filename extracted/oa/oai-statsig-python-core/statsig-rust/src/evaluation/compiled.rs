//! Resolve immutable spec inputs on first use. Nothing that depends on a
//! particular user, lookup result, override or exposure is stored here.
use std::sync::{Arc, OnceLock};

use ahash::AHashMap;
use parking_lot::Mutex;

use super::evaluator::SpecType;
use crate::{
    interned_string::InternedString,
    specs_response::{
        spec_types::{Condition, ConditionType, SpecsResponseFull},
        specs_hash_map::SpecPointer,
    },
};

pub(super) const SLOTS: usize = 4096;
pub(super) const PROBES: usize = 4;

pub(crate) struct ResolvedSpecCache {
    source: Arc<SpecsResponseFull>,
    entries: Box<[OnceLock<Arc<Node>>]>,
    // Only cold bindings use the mutex. Common conditions are owned once
    // per pool. Evaluating a rule borrows its inputs without cloning an Arc.
    pool: Mutex<AHashMap<InternedString, Arc<ResolvedCondition>>>,
    #[cfg(test)]
    bindings: std::sync::atomic::AtomicUsize,
}

pub(super) struct Node {
    name: InternedString,
    kind: SpecType,
    pub(super) spec: SpecPointer,
    // Consecutive offsets bound one rule in the flat slice, avoiding a separate
    // allocation per rule. Equal offsets represent an empty rule.
    rule_offsets: Vec<usize>,
    conditions: Vec<Arc<ResolvedCondition>>,
}

pub(super) struct ResolvedCondition {
    pub(super) condition: Option<Condition>,
    pub(super) gate: Option<InternedString>,
}

impl ResolvedSpecCache {
    pub(crate) fn for_snapshot(source: &Arc<SpecsResponseFull>) -> Arc<Self> {
        Arc::new(Self {
            source: Arc::clone(source),
            entries: (0..SLOTS).map(|_| OnceLock::new()).collect(),
            pool: Mutex::default(),
            #[cfg(test)]
            bindings: Default::default(),
        })
    }

    pub(crate) fn source(&self) -> &Arc<SpecsResponseFull> {
        &self.source
    }

    #[cfg(test)]
    pub(super) fn population(&self) -> usize {
        self.entries
            .iter()
            .filter(|cell| cell.get().is_some())
            .count()
    }

    #[cfg(test)]
    pub(super) fn bindings(&self) -> usize {
        self.bindings.load(std::sync::atomic::Ordering::Relaxed)
    }

    // Entries stay for the lifetime of this snapshot. If all four probes collide,
    // fall back to ordinary evaluation even if other slots are free.
    #[inline]
    pub(super) fn find(&self, key: &InternedString, kind: SpecType) -> Option<&Node> {
        let kind = match kind {
            SpecType::Experiment => SpecType::DynamicConfig,
            SpecType::ParameterStore => return None,
            k => k,
        };
        for offset in 0..PROBES {
            let cell = &self.entries[(key.hash as usize).wrapping_add(offset) & (SLOTS - 1)];
            let node = match cell.get() {
                Some(node) => node,
                None => self.initialize(cell, key, kind)?,
            };
            // Recheck after racing with another key for an empty slot.
            if node.kind == kind && &node.name == key {
                return Some(node);
            }
        }
        None
    }

    #[cold]
    fn initialize<'s>(
        &self,
        cell: &'s OnceLock<Arc<Node>>,
        key: &InternedString,
        kind: SpecType,
    ) -> Option<&'s Arc<Node>> {
        let pointer = lookup(&self.source, key, kind)?;
        // Missing or deferred definitions must leave the slot available.
        if pointer.deferred().is_some() {
            return None;
        }
        Some(cell.get_or_init(|| {
            #[cfg(test)]
            self.bindings
                .fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            let spec = pointer.view();
            let mut rule_offsets = Vec::with_capacity(spec.rules_len() + 1);
            let mut conditions = Vec::with_capacity(spec.rules_len());
            let mut pool = self.pool.lock();
            rule_offsets.push(0);
            for i in 0..spec.rules_len() {
                let rule = spec.rule(i);
                for j in 0..rule.conditions_len() {
                    let id = rule.condition_id(j).to_interned();
                    let dep = pool.entry(id).or_insert_with_key(|id| {
                        let condition = self.source.condition_map.get(id).cloned();
                        let gate = condition.as_ref().and_then(gate_name);
                        Arc::new(ResolvedCondition { condition, gate })
                    });
                    conditions.push(Arc::clone(dep));
                }
                rule_offsets.push(conditions.len());
            }
            Arc::new(Node {
                name: key.clone(),
                kind,
                spec: pointer.clone(),
                rule_offsets,
                conditions,
            })
        }))
    }
}

impl Node {
    #[inline]
    pub(super) fn rule(&self, index: usize) -> &[Arc<ResolvedCondition>] {
        &self.conditions[self.rule_offsets[index]..self.rule_offsets[index + 1]]
    }
}

fn lookup<'a>(
    data: &'a SpecsResponseFull,
    key: &InternedString,
    kind: SpecType,
) -> Option<&'a SpecPointer> {
    match kind {
        SpecType::Gate => &data.feature_gates,
        SpecType::DynamicConfig | SpecType::Experiment => &data.dynamic_configs,
        SpecType::Layer => &data.layer_configs,
        SpecType::ParameterStore => return None,
    }
    .get(key)
}

fn gate_name(condition: &Condition) -> Option<InternedString> {
    if !matches!(
        condition.compiled_condition_type,
        ConditionType::PassGate | ConditionType::FailGate
    ) {
        return None;
    }
    Some(
        condition
            .target_value
            .as_ref()?
            .as_value_ref()
            .interned_string_value()?
            .to_interned(),
    )
}
