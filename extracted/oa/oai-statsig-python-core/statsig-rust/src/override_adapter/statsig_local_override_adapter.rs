use crate::evaluation::dynamic_returnable::DynamicReturnable;
use crate::evaluation::evaluator::SpecType;
use crate::evaluation::evaluator_result::EvaluatorResult;
use crate::interned_string::InternedString;
use crate::specs_response::param_store_types::{Parameter, StaticValueParameter};
use crate::specs_response::spec_types::Spec;
use crate::{OverrideAdapter, StatsigUser, log_d, read_lock_or_return, write_lock_or_noop};
use parking_lot::RwLock;
use serde_json::Value;
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};

enum ExperimentOverrides {
    Value(DynamicReturnable),
    GroupName(String),
}

type NamedOverrides<T> = HashMap<String, HashMap<String, T>>;

#[derive(Default)]
struct OverrideStore {
    gate: NamedOverrides<bool>,
    config: NamedOverrides<DynamicReturnable>,
    experiment: NamedOverrides<ExperimentOverrides>,
    layer: NamedOverrides<DynamicReturnable>,
    parameter_store: NamedOverrides<HashMap<String, Parameter>>,
}

impl OverrideStore {
    fn is_empty(&self) -> bool {
        self.gate.is_empty()
            && self.config.is_empty()
            && self.experiment.is_empty()
            && self.layer.is_empty()
            && self.parameter_store.is_empty()
    }
}

const TAG: &str = stringify!(StatsigLocalOverrideAdapter);
const LOCAL_OVERRIDE_REASON: &str = "LocalOverride";
const NO_ID_OVERRIDE: &str = "__STATSIG_NO_ID__";

lazy_static::lazy_static! {
    static ref OVERRIDE_RULE_ID: InternedString = InternedString::from_str_ref("override");
}

#[derive(Default)]
pub struct StatsigLocalOverrideAdapter {
    store: RwLock<OverrideStore>,
    has_any_overrides: AtomicBool,
}

impl StatsigLocalOverrideAdapter {
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    pub(crate) fn has_override_for_user(
        &self,
        user: &StatsigUser,
        name: &str,
        kind: &SpecType,
    ) -> bool {
        fn has<T>(overrides: &NamedOverrides<T>, name: &str, user: &StatsigUser) -> bool {
            overrides
                .get(name)
                .and_then(|by_id| lookup_override(user, by_id))
                .is_some()
        }

        let store = read_lock_or_return!(TAG, self.store, true);
        match kind {
            SpecType::Gate => has(&store.gate, name, user),
            SpecType::DynamicConfig => has(&store.config, name, user),
            SpecType::Experiment => has(&store.experiment, name, user),
            SpecType::Layer => has(&store.layer, name, user),
            SpecType::ParameterStore => has(&store.parameter_store, name, user),
        }
    }

    fn remove_override<T>(
        &self,
        key: &str,
        id: Option<&str>,
        select: impl FnOnce(&mut OverrideStore) -> &mut NamedOverrides<T>,
    ) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let by_name = select(&mut store);
        if let Some(id) = id {
            let Some(by_id) = by_name.get_mut(key) else {
                return;
            };
            by_id.remove(id);
            if !by_id.is_empty() {
                return;
            }
        }
        by_name.remove(key);
        if store.is_empty() {
            self.has_any_overrides.store(false, Ordering::Relaxed);
        }
    }
}

impl OverrideAdapter for StatsigLocalOverrideAdapter {
    fn as_local_override_adapter(&self) -> Option<&Self> {
        Some(self)
    }

    fn has_any_overrides_for_gate(&self, gate_name: &str) -> bool {
        if !self.has_any_overrides.load(Ordering::Relaxed) {
            return false;
        }
        let store = read_lock_or_return!(TAG, self.store, true);
        store.gate.contains_key(gate_name)
    }

    fn has_any_overrides_for_dynamic_config(&self, dynamic_config_name: &str) -> bool {
        if !self.has_any_overrides.load(Ordering::Relaxed) {
            return false;
        }
        let store = read_lock_or_return!(TAG, self.store, true);
        store.config.contains_key(dynamic_config_name)
    }

    fn has_any_overrides_for_experiment(&self, experiment_name: &str) -> bool {
        if !self.has_any_overrides.load(Ordering::Relaxed) {
            return false;
        }
        let store = read_lock_or_return!(TAG, self.store, true);
        store.experiment.contains_key(experiment_name)
    }

    fn has_any_overrides_for_layer(&self, layer_name: &str) -> bool {
        if !self.has_any_overrides.load(Ordering::Relaxed) {
            return false;
        }
        let store = read_lock_or_return!(TAG, self.store, true);
        store.layer.contains_key(layer_name)
    }

    fn has_any_overrides_for_parameter_store(&self, parameter_store_name: &str) -> bool {
        if !self.has_any_overrides.load(Ordering::Relaxed) {
            return false;
        }
        let store = read_lock_or_return!(TAG, self.store, true);
        store.parameter_store.contains_key(parameter_store_name)
    }

    fn get_gate_override(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        result: &mut EvaluatorResult,
    ) -> bool {
        let store = read_lock_or_return!(TAG, self.store, false);

        let gate_overrides = match store.gate.get(gate_name) {
            Some(overrides) => overrides,
            None => return false,
        };

        log_d!(TAG, "gate_overrides found for {}", gate_name);

        find_override_for_user(
            user,
            gate_overrides,
            |value, res| {
                res.bool_value = *value;
            },
            result,
        )
    }

    fn get_dynamic_config_override(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        result: &mut EvaluatorResult,
    ) -> bool {
        let store = read_lock_or_return!(TAG, self.store, false);

        let config_overrides = match store.config.get(dynamic_config_name) {
            Some(overrides) => overrides,
            None => return false,
        };

        find_override_for_user(
            user,
            config_overrides,
            |value, res| {
                res.json_value = Some(value.clone());
            },
            result,
        )
    }

    fn get_experiment_override(
        &self,
        user: &StatsigUser,
        experiment_name: &str,
        result: &mut EvaluatorResult,
        opt_spec: Option<&Spec>,
    ) -> bool {
        let store = read_lock_or_return!(TAG, self.store, false);

        let experiment_overrides = match store.experiment.get(experiment_name) {
            Some(overrides) => overrides,
            None => return false,
        };

        find_override_for_user(
            user,
            experiment_overrides,
            |override_value, res| match override_value {
                ExperimentOverrides::Value(map) => {
                    res.json_value = Some(map.clone());
                }
                ExperimentOverrides::GroupName(group_name) => {
                    res.json_value = get_experiment_with_group_name(opt_spec, group_name);
                }
            },
            result,
        )
    }

    fn get_layer_override(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        result: &mut EvaluatorResult,
    ) -> bool {
        let store = read_lock_or_return!(TAG, self.store, false);

        let layer_overrides = match store.layer.get(layer_name) {
            Some(overrides) => overrides,
            None => return false,
        };

        find_override_for_user(
            user,
            layer_overrides,
            |value, res| {
                res.json_value = Some(value.clone());
            },
            result,
        )
    }

    fn get_parameter_store_override(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        result: &mut EvaluatorResult,
    ) -> bool {
        let store = read_lock_or_return!(TAG, self.store, false);

        let parameter_store_overrides = match store.parameter_store.get(parameter_store_name) {
            Some(overrides) => overrides,
            None => return false,
        };

        find_override_for_user(
            user,
            parameter_store_overrides,
            |value, res| {
                let mut serialized = HashMap::with_capacity(value.len());
                for (param_name, parameter) in value.iter() {
                    if let Ok(serialized_param) = serde_json::to_value(parameter) {
                        serialized.insert(param_name.clone(), serialized_param);
                    }
                }
                res.json_value = Some(DynamicReturnable::from_map(serialized));
            },
            result,
        )
    }

    fn override_gate(&self, key: &str, value: bool, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        store
            .gate
            .entry(key.to_string())
            .or_default()
            .insert(id_str.to_string(), value);
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn override_dynamic_config(&self, key: &str, value: HashMap<String, Value>, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        store
            .config
            .entry(key.to_string())
            .or_default()
            .insert(id_str.to_string(), DynamicReturnable::from_map(value));
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn override_experiment(&self, key: &str, value: HashMap<String, Value>, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        store.experiment.entry(key.to_string()).or_default().insert(
            id_str.to_string(),
            ExperimentOverrides::Value(DynamicReturnable::from_map(value)),
        );
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn override_experiment_by_group_name(&self, key: &str, group_name: &str, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        store.experiment.entry(key.to_string()).or_default().insert(
            id_str.to_string(),
            ExperimentOverrides::GroupName(group_name.to_string()),
        );
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn override_layer(&self, key: &str, value: HashMap<String, Value>, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        store
            .layer
            .entry(key.to_string())
            .or_default()
            .insert(id_str.to_string(), DynamicReturnable::from_map(value));
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn override_parameter_store(&self, key: &str, value: HashMap<String, Value>, id: Option<&str>) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        let id_str = id.unwrap_or(NO_ID_OVERRIDE);
        let mut parameters = HashMap::with_capacity(value.len());

        for (param_name, param_value) in value {
            let parameter = match serde_json::from_value::<Parameter>(param_value.clone()) {
                Ok(parameter) => parameter,
                Err(_) => Parameter::StaticValue(StaticValueParameter {
                    ref_type: "static".to_string(),
                    param_type: infer_param_type(&param_value).to_string(),
                    value: param_value,
                    name: None,
                }),
            };
            parameters.insert(param_name, parameter);
        }

        store
            .parameter_store
            .entry(key.to_string())
            .or_default()
            .insert(id_str.to_string(), parameters);
        self.has_any_overrides.store(true, Ordering::Relaxed);
    }

    fn remove_gate_override(&self, key: &str, id: Option<&str>) {
        self.remove_override(key, id, |store| &mut store.gate);
    }

    fn remove_dynamic_config_override(&self, key: &str, id: Option<&str>) {
        self.remove_override(key, id, |store| &mut store.config);
    }

    fn remove_experiment_override(&self, key: &str, id: Option<&str>) {
        self.remove_override(key, id, |store| &mut store.experiment);
    }

    fn remove_layer_override(&self, key: &str, id: Option<&str>) {
        self.remove_override(key, id, |store| &mut store.layer);
    }

    fn remove_parameter_store_override(&self, key: &str, id: Option<&str>) {
        self.remove_override(key, id, |store| &mut store.parameter_store);
    }

    fn remove_all_overrides(&self) {
        let mut store = write_lock_or_noop!(TAG, self.store);
        store.gate.clear();
        store.config.clear();
        store.experiment.clear();
        store.layer.clear();
        store.parameter_store.clear();
        self.has_any_overrides.store(false, Ordering::Relaxed);
    }
}

fn find_override_for_user<T, F>(
    user: &StatsigUser,
    overrides: &HashMap<String, T>,
    apply_override: F,
    result: &mut EvaluatorResult,
) -> bool
where
    F: Fn(&T, &mut EvaluatorResult),
{
    let Some(value) = lookup_override(user, overrides) else {
        return false;
    };
    apply_override(value, result);
    result.override_reason = Some(LOCAL_OVERRIDE_REASON);
    result.rule_id = Some(OVERRIDE_RULE_ID.clone());
    true
}

fn lookup_override<'a, T>(user: &StatsigUser, overrides: &'a HashMap<String, T>) -> Option<&'a T> {
    let custom_ids = user.data.custom_ids.iter().flat_map(|ids| ids.values());
    let ids = user.data.user_id.iter().chain(custom_ids);
    for id in ids.filter_map(|id| id.string_value.as_ref()) {
        if let Some(value) = overrides.get(id.value.as_str()) {
            log_d!(TAG, "override found for ID {}", id.value.as_str());
            return Some(value);
        }
    }
    overrides.get(NO_ID_OVERRIDE)
}

fn get_experiment_with_group_name(
    opt_spec: Option<&Spec>,
    group_name: &str,
) -> Option<DynamicReturnable> {
    let spec = opt_spec?;

    for rule in &spec.rules {
        let rule_group_name = match &rule.group_name {
            Some(rule_group_name) => rule_group_name,
            None => continue,
        };

        if rule_group_name == group_name {
            return Some(rule.return_value.clone());
        }
    }

    None
}

fn infer_param_type(value: &Value) -> &'static str {
    match value {
        Value::Null => "null",
        Value::Bool(_) => "boolean",
        Value::Number(_) => "number",
        Value::String(_) => "string",
        Value::Array(_) => "array",
        Value::Object(_) => "object",
    }
}
