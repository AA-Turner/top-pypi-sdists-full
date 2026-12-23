//! Parameter-store access and local overrides.

use super::{
    DeserializeOwned, EvaluationDetails, EvaluatorResult, HashMap, InternedString, Parameter,
    ParameterStore, ParameterStoreEvaluationOptions, Statsig, StatsigUser, Value,
};

impl Statsig {
    pub fn get_string_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<String>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<String> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_boolean_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<bool>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<bool> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_float_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<f64>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<f64> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_integer_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<i64>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<i64> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_array_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<Vec<Value>>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<Vec<Value>> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_object_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<HashMap<String, Value>>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<HashMap<String, Value>> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_parameter_from_store<T: DeserializeOwned>(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<T>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<T> {
        let _output_scope = self.output_policy.enter();
        let store = self.get_parameter_store_with_user_and_options(
            Some(user),
            parameter_store_name,
            options.unwrap_or_default(),
        );
        match fallback {
            Some(fallback) => Some(store.get(user, parameter_name, fallback)),
            None => store.get_opt(user, parameter_name),
        }
    }

    pub fn get_parameter_store(&self, parameter_store_name: &str) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_options(
            parameter_store_name,
            ParameterStoreEvaluationOptions::default(),
        )
    }

    pub fn get_parameter_store_for_user(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
    ) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_user_and_options(
            Some(user),
            parameter_store_name,
            ParameterStoreEvaluationOptions::default(),
        )
    }

    pub fn get_parameter_store_with_options(
        &self,
        parameter_store_name: &str,
        options: ParameterStoreEvaluationOptions,
    ) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_user_and_options(None, parameter_store_name, options)
    }

    pub(super) fn get_parameter_store_with_user_and_options(
        &self,
        user: Option<&StatsigUser>,
        parameter_store_name: &str,
        options: ParameterStoreEvaluationOptions,
    ) -> ParameterStore<'_> {
        let store_name_intern = InternedString::from_str_ref(parameter_store_name);

        self.event_logger
            .increment_non_exposure_checks(parameter_store_name);

        let data = self.spec_store.load_data();

        if let Some(user) = user {
            if let Some((override_result, parameters)) =
                self.get_parameter_store_override(user, parameter_store_name)
            {
                let details = EvaluationDetails::recognized_but_overridden(
                    data.published_lcut(),
                    data.time_received_at,
                    override_result.override_reason.unwrap_or("Override"),
                    override_result.version,
                );

                return ParameterStore {
                    name: parameter_store_name.to_string(),
                    parameters,
                    details,
                    options,
                    _statsig_ref: self,
                };
            }
        }

        let stores = &data.snapshot.param_stores;
        let store = match stores {
            Some(stores) => stores.get(&store_name_intern),
            None => {
                return ParameterStore {
                    name: parameter_store_name.to_string(),
                    parameters: HashMap::new(),
                    details: data.unrecognized_details(),
                    options,
                    _statsig_ref: self,
                };
            }
        };
        match store {
            Some(store) => ParameterStore {
                name: parameter_store_name.to_string(),
                parameters: store.parameters.clone(),
                details: EvaluationDetails::recognized(
                    &data.source,
                    data.published_lcut(),
                    data.time_received_at,
                    &EvaluatorResult::default(),
                ),
                options,
                _statsig_ref: self,
            },
            None => ParameterStore {
                name: parameter_store_name.to_string(),
                parameters: HashMap::new(),
                details: data.unrecognized_details(),
                options,
                _statsig_ref: self,
            },
        }
    }

    pub(crate) fn get_parameter_store_override(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
    ) -> Option<(EvaluatorResult, HashMap<String, Parameter>)> {
        let adapter = self.override_adapter.as_ref()?;

        let mut result = EvaluatorResult::default();
        if !adapter.get_parameter_store_override(user, parameter_store_name, &mut result) {
            return None;
        }

        let mut parameters = HashMap::new();
        if let Some(json_value) = &result.json_value {
            if let Some(map) = json_value.get_json() {
                for (param_name, param_value) in map {
                    if let Ok(parameter) = serde_json::from_value::<Parameter>(param_value) {
                        parameters.insert(param_name, parameter);
                    }
                }
            }
        }

        Some((result, parameters))
    }
}
