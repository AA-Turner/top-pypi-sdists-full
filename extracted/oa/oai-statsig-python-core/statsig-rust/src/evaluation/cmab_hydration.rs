use std::{collections::HashMap, sync::Arc};

use crate::specs_response::spec_types::SpecsResponseFull;

#[derive(Default)]
struct ExperimentDraws {
    values: Vec<f64>,
    next: usize,
}

/// Random inputs belong to one getter. Resuming a suspended evaluation keeps
/// the cursor; if changed inputs require a restart, unchanged experiments replay
/// their original draws. A newly reached visit still gets a fresh draw.
#[derive(Default)]
pub(crate) struct HydrationCmabDraws {
    snapshot: Option<Arc<SpecsResponseFull>>,
    experiments: HashMap<String, ExperimentDraws>,
}

impl HydrationCmabDraws {
    pub(crate) fn prepare(&mut self, snapshot: &Arc<SpecsResponseFull>) {
        if let Some(previous) = &self.snapshot {
            if !Arc::ptr_eq(previous, snapshot) {
                self.experiments.retain(|name, _| {
                    let before = previous.cmab_configs.as_ref().and_then(|all| all.get(name));
                    let after = snapshot.cmab_configs.as_ref().and_then(|all| all.get(name));
                    // Compare the definition, not just its version: hydration
                    // may publish a new snapshot without changing the CMAB.
                    before.is_some() && before == after
                });
            }
        }
        for experiment in self.experiments.values_mut() {
            experiment.next = 0;
        }
        self.snapshot = Some(Arc::clone(snapshot));
    }

    pub(crate) fn draw(&mut self, name: &str, fresh: impl FnOnce() -> f64) -> f64 {
        if !self.experiments.contains_key(name) {
            self.experiments
                .insert(name.to_owned(), ExperimentDraws::default());
        }
        let experiment = self.experiments.get_mut(name).unwrap();
        if experiment.next == experiment.values.len() {
            experiment.values.push(fresh());
        }
        let draw = experiment.values[experiment.next];
        experiment.next += 1;
        draw
    }
}

#[cfg(test)]
#[path = "__tests__/cmab_hydration_tests.rs"]
mod tests;
