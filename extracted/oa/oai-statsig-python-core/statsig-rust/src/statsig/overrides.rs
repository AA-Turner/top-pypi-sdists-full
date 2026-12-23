//! Public local override management.

use super::{HashMap, Statsig};

impl Statsig {
    pub fn override_gate(&self, gate_name: &str, value: bool, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_gate(gate_name, value, id);
        }
    }

    pub fn override_dynamic_config(
        &self,
        config_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_dynamic_config(config_name, value, id);
        }
    }

    pub fn override_layer(
        &self,
        layer_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_layer(layer_name, value, id);
        }
    }

    pub fn override_parameter_store(
        &self,
        param_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_parameter_store(param_name, value, id);
        }
    }

    pub fn override_experiment(
        &self,
        experiment_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_experiment(experiment_name, value, id);
        }
    }

    pub fn override_experiment_by_group_name(
        &self,
        experiment_name: &str,
        group_name: &str,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_experiment_by_group_name(experiment_name, group_name, id);
        }
    }

    pub fn remove_gate_override(&self, gate_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_gate_override(gate_name, id);
        }
    }

    pub fn remove_dynamic_config_override(&self, config_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_dynamic_config_override(config_name, id);
        }
    }

    pub fn remove_experiment_override(&self, experiment_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_experiment_override(experiment_name, id);
        }
    }

    pub fn remove_layer_override(&self, layer_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_layer_override(layer_name, id);
        }
    }

    pub fn remove_parameter_store_override(&self, parameter_store_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_parameter_store_override(parameter_store_name, id);
        }
    }

    pub fn remove_all_overrides(&self) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_all_overrides();
        }
    }
}
