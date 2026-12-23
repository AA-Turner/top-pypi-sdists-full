use crate::pyo_utils::py_dict_to_json_value_map;
use crate::raw_evaluation_compat_py::{
    FeatureGatePartsPy, FrozenJsonAllocator, LayerParamExposureDataPy, py_intern_reason,
    raw_dynamic_config_projection_to_py_dict, raw_dynamic_config_to_py_dict,
    raw_experiment_to_py_dict, raw_gate_to_py_dict, raw_gate_to_py_parts, raw_layer_to_py_dict,
};
use crate::safe_gil::SafeGil;
use crate::statsig_options_py::{StatsigOptionsPy, safe_convert_to_statsig_options};
use crate::statsig_persistent_storage_override_adapter_py::convert_dict_to_user_persisted_values;
use crate::statsig_types_py::{
    BulkEvaluationOptionsPy, InitializeDetailsPy, ParameterStoreEvaluationOptionsPy,
    ParameterStorePy,
};
use crate::statsig_user_context_py::{
    StatsigRandomUserIDPy, StatsigUserContextPy, prepare_anonymous_user, prepare_user,
};
use crate::{
    statsig_types_py::{
        DynamicConfigEvaluationOptionsPy, ExperimentEvaluationOptionsPy,
        FeatureGateEvaluationOptionsPy, LayerEvaluationOptionsPy,
    },
    statsig_user_py::StatsigUserPy,
};
use parking_lot::Mutex;
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::{
    call::PyCallArgs,
    exceptions::PyTypeError,
    prelude::*,
    pybacked::PyBackedStr,
    types::{PyBytes, PyCFunction, PyDict, PyModule, PyString},
};
use pyo3_stub_gen::derive::*;
use serde_json::Value;
use statsig_rust::interned_string::InternedString;
use statsig_rust::statsig_types_raw::DynamicConfigRaw;
use statsig_rust::user::StatsigUserInternal;
use statsig_rust::{
    BulkEvaluationOptions, ClientInitResponseOptions, DynamicConfigEvaluationOptions,
    EvaluationDetails, ExperimentEvaluationOptions, FeatureGateEvaluationOptions, HashAlgorithm,
    LayerEvaluationOptions, MmapSpecs, ObservabilityClient, ParameterStoreEvaluationOptions,
    Statsig, UserPersistedValues, log_e, sdk_event_emitter::SubscriptionID,
};
use statsig_rust::{
    StatsigRuntime,
    interned_values::{InternedStore, MmapFormat},
    sdk_event_emitter::{SdkEvent, SdkEventCode},
};
use std::collections::HashMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

const TAG: &str = stringify!(StatsigBasePy);

fn check_payload_subscription(event_name: &str) -> PyResult<()> {
    if event_name == SdkEvent::SPECS_UPDATED {
        return Err(PyValueError::new_err(
            "Python payload subscriptions to specs_updated have been removed. Use subscribe_signal for updates or export_specs_snapshot for offline replay.",
        ));
    }
    Ok(())
}

fn python_event_payload(event: SdkEvent<'_>) -> Option<String> {
    // Wildcard listeners must skip specs before serialization and GIL acquisition.
    match event {
        SdkEvent::SpecsUpdated { .. } => None,
        _ => event.to_raw_json_string(),
    }
}

fn projection_fields(field_names: &Bound<'_, PyAny>) -> PyResult<Vec<PyBackedStr>> {
    if field_names.is_instance_of::<PyString>() || field_names.is_instance_of::<PyBytes>() {
        return Err(PyTypeError::new_err(
            "field_names must be a sequence of strings",
        ));
    }
    let mut fields = field_names.extract::<Vec<PyBackedStr>>()?;
    let py = field_names.py();
    for name in &mut fields {
        // Hash and compare plain strings even when the selector subclasses str.
        if !name.as_py_str().bind(py).is_exact_instance_of::<PyString>() {
            *name = PyString::new(py, name.as_str()).try_into()?;
        }
    }
    Ok(fields)
}

/// Immutable evaluator data loaded before fork for worker-local SDKs.
#[gen_stub_pyclass]
#[pyclass(name = "MmapSpecs", module = "statsig_python_core", frozen)]
pub struct MmapSpecsPy {
    inner: MmapSpecs,
}

// PyO3 disables direct construction. Describe the factory-only handle in the generated stub.
pyo3_stub_gen::inventory::submit! {
    gen_methods_from_python! {
        r#"
        import typing_extensions

        class MmapSpecsPy:
            def __new__(cls, _private: typing_extensions.Never) -> MmapSpecs: ...
        "#
    }
}

#[gen_stub_pymethods]
#[pymethods]
impl MmapSpecsPy {
    /// Load a compatible snapshot from disk. By default, snapshots have no age limit.
    /// Returns None when no compatible snapshot is available or reads are disabled.
    #[staticmethod]
    #[pyo3(signature = (sdk_key, *, max_age_seconds=None))]
    fn load(sdk_key: &str, max_age_seconds: Option<u64>, py: Python<'_>) -> Option<Self> {
        let max_age = max_age_seconds.map(Duration::from_secs);
        py.detach(|| MmapSpecs::load_with_max_age(sdk_key, max_age))
            .map(|inner| Self { inner })
    }
}

#[gen_stub_pyclass]
#[pyclass(module = "statsig_python_core", subclass)]
pub struct StatsigBasePy {
    pub(crate) inner: Arc<Statsig>,
    observability_client: Mutex<Option<Arc<dyn ObservabilityClient>>>,
    can_export_snapshot: AtomicBool,
}

#[gen_stub_pymethods]
#[pymethods]
impl StatsigBasePy {
    #[new]
    #[pyo3(signature = (sdk_key, options=None, *, mmap_specs_max_age_seconds=None, preloaded_mmap_specs=None))]
    pub fn new(
        sdk_key: &str,
        options: Option<StatsigOptionsPy>,
        mmap_specs_max_age_seconds: Option<u64>,
        preloaded_mmap_specs: Option<&MmapSpecsPy>,
        py: Python,
    ) -> PyResult<Self> {
        let (opts, ob_client) = safe_convert_to_statsig_options(py, options);
        let options = opts.map(Arc::new);
        let inner = py.detach(move || {
            match (mmap_specs_max_age_seconds, preloaded_mmap_specs) {
                (Some(_), Some(_)) => Err(PyValueError::new_err(
                    "mmap_specs_max_age_seconds and preloaded_mmap_specs are mutually exclusive",
                )),
                (None, Some(specs)) => Ok(Statsig::new_with_preloaded_mmap_specs(
                    sdk_key,
                    options,
                    &specs.inner,
                )),
                (Some(max_age), None) => Ok(Statsig::new_with_mmap_specs(
                    sdk_key,
                    options,
                    Duration::from_secs(max_age),
                )),
                (None, None) => Ok(Statsig::new(sdk_key, options)),
            }
        })?;
        inner.set_io_wait(SafeGil::wait_for_io);

        Ok(Self {
            can_export_snapshot: AtomicBool::new(
                inner
                    .options
                    .experimental_flags
                    .as_ref()
                    .is_some_and(|flags| flags.contains("python_specs_snapshot_export")),
            ),
            inner: Arc::new(inner),
            observability_client: Mutex::new(ob_client),
        })
    }

    /// Fetch and publish evaluator data in the writer process. The future resolves
    /// once workers can attach the complete generation or raises RuntimeError on failure.
    #[staticmethod]
    #[pyo3(signature = (sdk_key, specs_url=None))]
    #[gen_stub(override_return_type(
        type_repr = "concurrent.futures.Future[None]",
        imports = ("concurrent.futures")
    ))]
    fn publish_mmap_specs(
        sdk_key: String,
        specs_url: Option<&str>,
        py: Python<'_>,
    ) -> PyResult<Py<PyAny>> {
        let (future, writer_future) = create_python_future(py)?;
        future.call_method0(py, "set_running_or_notify_cancel")?;
        py.detach(move || {
            let mut completion = PublishCompletion(Some(writer_future));
            let publish =
                match InternedStore::prepare_mmap_write(sdk_key, specs_url, Some(MmapFormat::V3)) {
                    Ok(publish) => publish,
                    Err(error) => return completion.resolve(Err(error.name())),
                };
            let handle = match StatsigRuntime::get_runtime().get_handle() {
                Ok(handle) => handle,
                Err(error) => return completion.resolve(Err(error.name())),
            };
            // Capture the completion before spawning so a reset before the first poll
            // also resolves the Python future.
            handle.spawn(async move {
                // Display may contain source URLs, response text, and local paths.
                let result = publish.await.map_err(|error| error.name());
                completion.resolve(result);
            });
        });
        Ok(future)
    }

    pub fn initialize(&self, py: Python) -> PyResult<Py<PyAny>> {
        let (completion_event, event_clone) = get_completion_event(py)?;

        let inst = self.inner.clone();
        let spawn_result = self.inner.statsig_runtime.spawn(TAG, |_| async move {
            if let Err(e) = inst.initialize().await {
                log_e!(TAG, "Failed to initialize Statsig: {}", e);
            }

            SafeGil::run(|py| {
                let py = match py {
                    Some(py) => py,
                    None => return,
                };

                call_completion_event(&event_clone, py);
            });
        });

        if let Err(e) = spawn_result {
            log_e!(TAG, "Failed to spawn statsig initialize task: {e}");
            call_completion_event(&completion_event, py);
        }

        Ok(completion_event)
    }

    pub fn initialize_with_details(&self, py: Python) -> PyResult<Py<PyAny>> {
        let (future, future_clone) = create_python_future(py)?;

        let inst = self.inner.clone();
        let spawn_result = self.inner.statsig_runtime.spawn(TAG, |_| async move {
            let result = inst.initialize_with_details().await;

            SafeGil::run(|py| {
                let py = match py {
                    Some(py) => py,
                    None => return,
                };

                match result {
                    Ok(details) => {
                        let py_details = InitializeDetailsPy::from(details);
                        call_completion_future(&future_clone, py, (py_details,));
                    }
                    Err(e) => {
                        let error_details = InitializeDetailsPy::from_error(
                            "initialize_failed",
                            Some(e.to_string()),
                        );
                        call_completion_future(&future_clone, py, (error_details,));
                    }
                };
            });
        });

        if let Err(e) = spawn_result {
            log_e!(
                TAG,
                "Failed to spawn statsig initialize with details task: {e}"
            );
            let error_details =
                InitializeDetailsPy::from_error("initialize_failed", Some(e.to_string()));
            call_completion_future(&future, py, (error_details,));
        }

        Ok(future)
    }

    pub fn get_initialize_details(&self) -> PyResult<InitializeDetailsPy> {
        let details = self.inner.get_initialize_details();
        let py_details = InitializeDetailsPy::from(details);
        Ok(py_details)
    }

    pub fn is_initialized(&self) -> bool {
        self.inner.is_initialized()
    }

    pub fn is_config_spec_ready(&self) -> bool {
        self.inner.is_config_spec_ready()
    }

    pub fn flush_events(&self, py: Python) -> PyResult<Py<PyAny>> {
        let (completion_event, event_clone) = get_completion_event(py)?;

        let inst = self.inner.clone();
        let spawn_result = self.inner.statsig_runtime.spawn(TAG, |_| async move {
            inst.flush_events().await;

            SafeGil::run(|py| {
                let py = match py {
                    Some(py) => py,
                    None => return,
                };

                call_completion_event(&event_clone, py);
            });
        });

        if let Err(e) = spawn_result {
            log_e!(TAG, "Failed to spawn statsig flush events task: {e}");
            call_completion_event(&completion_event, py);
        }

        Ok(completion_event)
    }

    pub fn shutdown(&self, py: Python) -> PyResult<Py<PyAny>> {
        let (completion_event, event_clone) = get_completion_event(py)?;

        let inst = self.inner.clone();
        let obs_client = match self
            .observability_client
            .try_lock_for(Duration::from_secs(5))
        {
            Some(mut lock) => lock.take(),
            None => {
                log_e!(TAG, "Failed to lock observability client");
                None
            }
        };

        let spawn_result = self.inner.statsig_runtime.spawn(TAG, |_| async move {
            if let Err(e) = inst.shutdown().await {
                log_e!(TAG, "Failed to gracefully shutdown StatsigPy: {}", e);
            }

            SafeGil::run(|py| {
                let py = match py {
                    Some(py) => py,
                    None => return,
                };

                call_completion_event(&event_clone, py);
            });

            // held until the shutdown is complete
            drop(obs_client);
        });

        if let Err(e) = spawn_result {
            log_e!(TAG, "Failed to spawn statsig shutdown task: {e}");
            call_completion_event(&completion_event, py);
        }

        Ok(completion_event)
    }

    /// Call the zero-argument callback synchronously on the emitting thread.
    /// No event payload is serialized. Cancel with unsubscribe_by_id using
    /// the returned ID. Unknown events raise ValueError and non-callable
    /// callbacks raise TypeError.
    pub fn subscribe_signal(
        &self,
        py: Python<'_>,
        event_name: &str,
        #[gen_stub(override_type(type_repr = "typing.Callable[[], None]"))] callback: Py<PyAny>,
    ) -> PyResult<String> {
        if SdkEventCode::from_name(event_name) == SdkEventCode::Unknown {
            return Err(PyValueError::new_err(format!(
                "Unknown SDK event: {event_name}"
            )));
        }
        if !callback.bind(py).is_callable() {
            return Err(PyTypeError::new_err("callback must be callable"));
        }
        let subscription = self.inner.event_emitter.subscribe(event_name, move |_| {
            SafeGil::run(|py| {
                let Some(py) = py else { return };
                if let Err(e) = callback.call0(py) {
                    log_e!(TAG, "Failed to call SDK event callback: {:?}", e);
                }
            });
        });
        Ok(subscription.encode())
    }

    /// Export the installed full specs as a JSON string once per client for offline replay.
    /// Disabled by default. Include "python_specs_snapshot_export" in
    /// StatsigOptions.experimental_flags at client creation to enable it.
    /// Returns None if disabled, already exported, or another export is in progress.
    /// If no complete snapshot is available, returns None and allows a retry.
    pub fn export_specs_snapshot(&self, py: Python<'_>) -> Option<String> {
        if !self.can_export_snapshot.swap(false, Ordering::Relaxed) {
            return None;
        }
        let json = py.detach(|| self.inner.specs_snapshot_json());
        if json.is_none() {
            self.can_export_snapshot.store(true, Ordering::Relaxed);
        }
        json
    }

    #[pyo3(name="_INTERNAL_subscribe", signature = (event_name, callback))]
    pub fn _internal_subscribe(&self, event_name: &str, callback: Py<PyAny>) -> PyResult<String> {
        check_payload_subscription(event_name)?;
        let sub_id = self
            .inner
            .event_emitter
            .subscribe(event_name, move |event| {
                let raw_event = match python_event_payload(event) {
                    Some(value) => value,
                    None => return,
                };

                SafeGil::run(|py| {
                    let py = match py {
                        Some(py) => py,
                        None => return,
                    };

                    if let Err(e) = callback.as_ref().call1(py, (raw_event,)) {
                        log_e!(TAG, "Failed to call SDK event callback: {:?}", e);
                    }
                });
            });

        Ok(sub_id.encode())
    }

    #[pyo3(name = "_INTERNAL_current_sdk_configs_event")]
    pub fn _internal_current_sdk_configs_event(&self) -> Option<String> {
        if !self.inner.has_mmap_bootstrap() {
            return None;
        }
        let snapshot = self.inner.specs_snapshot();
        let sdk_configs = snapshot.sdk_configs.as_ref()?;
        SdkEvent::InternalSdkConfigsUpdated { sdk_configs }.to_raw_json_string()
    }

    #[pyo3(name="_INTERNAL_subscribe_internal", signature = (event_name, callback))]
    pub fn _internal_subscribe_internal(
        &self,
        event_name: &str,
        callback: Py<PyAny>,
    ) -> PyResult<()> {
        check_payload_subscription(event_name)?;
        self.inner
            .event_emitter
            .subscribe_internal(event_name, move |event| {
                let raw_event = match python_event_payload(event) {
                    Some(value) => value,
                    None => return true,
                };

                SafeGil::run(|py| {
                    let py = match py {
                        Some(py) => py,
                        None => return false,
                    };

                    match callback.as_ref().call1(py, (raw_event,)) {
                        Ok(value) => value.extract::<bool>(py).unwrap_or(true),
                        Err(e) => {
                            log_e!(TAG, "Failed to call internal SDK event callback: {:?}", e);
                            true
                        }
                    }
                })
            });
        Ok(())
    }

    #[pyo3(signature = (event_name))]
    pub fn unsubscribe(&self, event_name: &str) {
        self.inner.event_emitter.unsubscribe(event_name);
    }

    #[pyo3(signature = (subscription_id))]
    pub fn unsubscribe_by_id(&self, subscription_id: &str) {
        let sub_id = match SubscriptionID::decode(subscription_id) {
            Some(sub_id) => sub_id,
            None => {
                log_e!(TAG, "Invalid subscription ID: {}", subscription_id);
                return;
            }
        };

        self.inner.event_emitter.unsubscribe_by_id(&sub_id);
    }

    #[pyo3(signature = ())]
    pub fn unsubscribe_all(&self) {
        self.inner.event_emitter.unsubscribe_all();
    }

    #[pyo3(signature = (user, event_name, value=None, metadata=None, timestamp_ms=None))]
    pub fn log_event(
        &self,
        user: &StatsigUserPy,
        event_name: &str,
        value: Option<Bound<PyAny>>,
        metadata: Option<Bound<PyDict>>,
        timestamp_ms: Option<u64>,
    ) -> PyResult<()> {
        let local_metadata = extract_event_metadata(metadata);
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));

        if let Some(num_value) = convert_to_number(value.as_ref()) {
            self.inner
                .log_event_with_number_and_typed_metadata_and_timestamp_for_internal_user(
                    &user_internal,
                    event_name,
                    Some(num_value),
                    local_metadata,
                    timestamp_ms,
                );
        } else {
            self.inner
                .log_event_with_typed_metadata_and_timestamp_for_internal_user(
                    &user_internal,
                    event_name,
                    convert_to_string(value.as_ref()),
                    local_metadata,
                    timestamp_ms,
                );
        }

        Ok(())
    }

    /// Evaluate with a fresh native cryptographic identity and optional request fields.
    #[pyo3(signature = (name, id_options, *, context=None, custom=None, custom_ids=None, ip=None, country=None, locale=None, user_agent=None, options=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn check_gate_anonymous(
        &self,
        py: Python<'_>,
        name: &str,
        id_options: &StatsigRandomUserIDPy,
        context: Option<&StatsigUserContextPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        #[gen_stub(override_type(type_repr = "typing.Optional[CustomIdsDict]"))] custom_ids: Option<
            &Bound<'_, PyDict>,
        >,
        ip: Option<&str>,
        country: Option<&str>,
        locale: Option<&str>,
        user_agent: Option<&str>,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<bool> {
        let user = prepare_anonymous_user(
            id_options, context, custom, custom_ids, ip, country, locale, user_agent,
        )?;
        let statsig = &self.inner;
        let options = options.map_or(FeatureGateEvaluationOptions::default(), Into::into);
        // name's immutable Python string is kept alive by the scoped method call.
        Ok(SafeGil::detach_for_gate_check(
            py,
            statsig.has_remote_id_list_resolver(),
            move || {
                let internal = StatsigUserInternal::from_prepared_user(&user, Some(statsig));
                statsig.check_gate_with_options_for_internal_user(&internal, name, options)
            },
        ))
    }

    #[pyo3(name="_INTERNAL_get_feature_gate_anonymous_parts", signature = (name, id_options, context=None, custom=None, custom_ids=None, ip=None, country=None, locale=None, user_agent=None, options=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_feature_gate_anonymous_parts(
        &self,
        py: Python<'_>,
        name: &str,
        id_options: &StatsigRandomUserIDPy,
        context: Option<&StatsigUserContextPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        #[gen_stub(override_type(type_repr = "typing.Optional[CustomIdsDict]"))] custom_ids: Option<
            &Bound<'_, PyDict>,
        >,
        ip: Option<&str>,
        country: Option<&str>,
        locale: Option<&str>,
        user_agent: Option<&str>,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<FeatureGatePartsPy> {
        let user = prepare_anonymous_user(
            id_options, context, custom, custom_ids, ip, country, locale, user_agent,
        )?;
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), Into::into),
                |raw| Ok(raw_gate_to_py_parts(py, raw)),
            )
    }

    #[pyo3(name="_INTERNAL_get_layer_anonymous", signature = (name, id_options, context=None, custom=None, custom_ids=None, ip=None, country=None, locale=None, user_agent=None, options=None, evaluation_cache_keys=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_layer_anonymous(
        &self,
        py: Python<'_>,
        name: &str,
        id_options: &StatsigRandomUserIDPy,
        context: Option<&StatsigUserContextPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        #[gen_stub(override_type(type_repr = "typing.Optional[CustomIdsDict]"))] custom_ids: Option<
            &Bound<'_, PyDict>,
        >,
        ip: Option<&str>,
        country: Option<&str>,
        locale: Option<&str>,
        user_agent: Option<&str>,
        options: Option<LayerEvaluationOptionsPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]", imports = ("typing", "collections.abc", "builtins")))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyDict>> {
        let mut options_actual = options
            .as_ref()
            .map_or(LayerEvaluationOptions::default(), Into::into);
        options_actual.user_persisted_values = options
            .and_then(|o| o.user_persisted_values)
            .and_then(|v| extract_user_persisted_values(py, name, v));
        let user = prepare_anonymous_user(
            id_options, context, custom, custom_ids, ip, country, locale, user_agent,
        )?;
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner.use_raw_layer_with_options_for_internal_user(
            &internal,
            name,
            options_actual,
            |raw| raw_layer_to_py_dict(py, raw, evaluation_cache_keys.as_ref(), None),
        )
    }

    /// Evaluate with reusable metadata and an independently supplied identity.
    #[pyo3(signature = (context, name, user_id=None, custom=None, options=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn check_gate_with_context(
        &self,
        py: Python<'_>,
        context: Option<&StatsigUserContextPy>,
        name: &str,
        user_id: Option<&str>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> bool {
        let statsig = &self.inner;
        let user = prepare_user(context, user_id, custom);
        let options = options.map_or(FeatureGateEvaluationOptions::default(), Into::into);
        SafeGil::detach_for_gate_check(py, statsig.has_remote_id_list_resolver(), move || {
            let internal = StatsigUserInternal::from_prepared_user(&user, Some(statsig));
            statsig.check_gate_with_options_for_internal_user(&internal, name, options)
        })
    }

    #[pyo3(name="_INTERNAL_get_feature_gate_with_context", signature = (context, name, user_id=None, custom=None, options=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_feature_gate_with_context(
        &self,
        py: Python<'_>,
        context: Option<&StatsigUserContextPy>,
        name: &str,
        user_id: Option<&str>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<Py<PyDict>> {
        let user = prepare_user(context, user_id, custom);
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), Into::into),
                |raw| raw_gate_to_py_dict(py, raw),
            )
    }

    #[pyo3(name="_INTERNAL_get_feature_gate_with_context_parts", signature = (context, name, user_id=None, custom=None, options=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_feature_gate_with_context_parts(
        &self,
        py: Python<'_>,
        context: Option<&StatsigUserContextPy>,
        name: &str,
        user_id: Option<&str>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<FeatureGatePartsPy> {
        let user = prepare_user(context, user_id, custom);
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), Into::into),
                |raw| Ok(raw_gate_to_py_parts(py, raw)),
            )
    }

    // An absent return signals "not attempted". After an attempted evaluation
    // the error boundary must not cause a second random draw or SDK evaluation.
    #[pyo3(name="_INTERNAL_dynamic_value_with_context", signature = (context, name, user_id, custom, options))]
    pub fn _internal_dynamic_value_with_context(
        &self,
        py: Python<'_>,
        context: &StatsigUserContextPy,
        name: &str,
        user_id: &str,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: DynamicConfigEvaluationOptionsPy,
    ) -> PyResult<Option<(Py<PyDict>, Py<PyString>)>> {
        if !options.disable_exposure_logging
            || options.freeze_value
            || !self
                .inner
                .options
                .experimental_flags
                .as_ref()
                .is_some_and(|f| f.contains("python_dynamic_context_value_reason"))
        {
            return Ok(None);
        }
        let user = prepare_user(Some(context), Some(user_id), custom);
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner
            .use_raw_dynamic_config_with_options_for_internal_user(
                &internal,
                name,
                options.into(),
                |raw| crate::raw_evaluation_compat_py::dynamic_value_and_reason(py, raw),
            )
            .map(Some)
    }

    #[pyo3(name="_INTERNAL_get_dynamic_config_with_context", signature = (context, name, user_id=None, custom=None, options=None, evaluation_cache_keys=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_dynamic_config_with_context(
        &self,
        py: Python<'_>,
        context: Option<&StatsigUserContextPy>,
        name: &str,
        user_id: Option<&str>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: Option<DynamicConfigEvaluationOptionsPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]", imports = ("typing", "collections.abc", "builtins")))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyDict>> {
        let frozen_json = FrozenJsonAllocator::for_call(
            py,
            options.as_ref().is_some_and(|options| options.freeze_value),
            evaluation_cache_keys.as_ref(),
        )?;
        let user = prepare_user(context, user_id, custom);
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner
            .use_raw_dynamic_config_with_options_for_internal_user(
                &internal,
                name,
                options.map_or(DynamicConfigEvaluationOptions::default(), Into::into),
                |raw| {
                    raw_dynamic_config_to_py_dict(
                        py,
                        raw,
                        evaluation_cache_keys.as_ref(),
                        None,
                        frozen_json.as_ref(),
                    )
                },
            )
    }

    #[pyo3(name="_INTERNAL_get_layer_with_context", signature = (context, name, user_id=None, custom=None, options=None, evaluation_cache_keys=None))]
    #[allow(clippy::too_many_arguments)]
    pub fn _internal_get_layer_with_context(
        &self,
        py: Python<'_>,
        context: Option<&StatsigUserContextPy>,
        name: &str,
        user_id: Option<&str>,
        #[gen_stub(override_type(type_repr = "typing.Optional[AttributesDict]"))] custom: Option<
            &Bound<'_, PyDict>,
        >,
        options: Option<LayerEvaluationOptionsPy>,
        #[gen_stub(override_type(type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]", imports = ("typing", "collections.abc", "builtins")))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyDict>> {
        let mut options_actual = options
            .as_ref()
            .map_or(LayerEvaluationOptions::default(), Into::into);
        options_actual.user_persisted_values = options
            .and_then(|o| o.user_persisted_values)
            .and_then(|v| extract_user_persisted_values(py, name, v));
        let user = prepare_user(context, user_id, custom);
        let internal = StatsigUserInternal::from_prepared_user(&user, Some(&self.inner));
        self.inner.use_raw_layer_with_options_for_internal_user(
            &internal,
            name,
            options_actual,
            |raw| raw_layer_to_py_dict(py, raw, evaluation_cache_keys.as_ref(), None),
        )
    }

    #[pyo3(signature = (user, name, options=None))]
    pub fn check_gate(
        &self,
        py: Python<'_>,
        user: &StatsigUserPy,
        name: &str,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> bool {
        let options = options.map_or(FeatureGateEvaluationOptions::default(), Into::into);
        SafeGil::detach_for_gate_check(py, self.inner.has_remote_id_list_resolver(), || {
            let user = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
            self.inner
                .check_gate_with_options_for_internal_user(&user, name, options)
        })
    }

    #[pyo3(name="_INTERNAL_get_feature_gate", signature = (user, name, options=None))]
    pub fn _internal_get_feature_gate(
        &self,
        py: Python,
        user: &StatsigUserPy,
        name: &str,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<Py<PyDict>> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &user_internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), |o| o.into()),
                |raw| raw_gate_to_py_dict(py, raw),
            )
    }

    #[pyo3(name="_INTERNAL_get_feature_gate_parts", signature = (user, name, options=None))]
    pub fn _internal_get_feature_gate_parts(
        &self,
        py: Python,
        user: &StatsigUserPy,
        name: &str,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<FeatureGatePartsPy> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &user_internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), Into::into),
                |raw| Ok(raw_gate_to_py_parts(py, raw)),
            )
    }

    #[pyo3(name="_INTERNAL_get_feature_gate_fields", signature = (user, name, options=None))]
    pub fn _internal_get_feature_gate_fields(
        &self,
        py: Python,
        user: &StatsigUserPy,
        name: &str,
        options: Option<FeatureGateEvaluationOptionsPy>,
    ) -> PyResult<(bool, Py<PyString>)> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_feature_gate_with_options_for_internal_user(
                &user_internal,
                name,
                options.map_or(FeatureGateEvaluationOptions::default(), Into::into),
                |raw| {
                    Ok((
                        raw.value,
                        py_intern_reason(py, &raw.details.reason).unbind(),
                    ))
                },
            )
    }

    #[pyo3(signature = (user, name))]
    pub fn manually_log_gate_exposure(&self, user: &StatsigUserPy, name: &str) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_gate_exposure_for_internal_user(&user_internal, &interned_name);
        Ok(())
    }

    #[pyo3(name="_INTERNAL_get_dynamic_config", signature = (user, name, options=None, evaluation_cache_keys=None))]
    pub fn _internal_get_dynamic_config(
        &self,
        py: Python,
        user: &StatsigUserPy,
        name: &str,
        options: Option<DynamicConfigEvaluationOptionsPy>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]",
            imports = ("typing", "collections.abc", "builtins")
        ))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyDict>> {
        let frozen_json = FrozenJsonAllocator::for_call(
            py,
            options.as_ref().is_some_and(|options| options.freeze_value),
            evaluation_cache_keys.as_ref(),
        )?;
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_dynamic_config_with_options_for_internal_user(
                &user_internal,
                name,
                options.map_or(DynamicConfigEvaluationOptions::default(), |o| o.into()),
                |raw| {
                    raw_dynamic_config_to_py_dict(
                        py,
                        raw,
                        evaluation_cache_keys.as_ref(),
                        None,
                        frozen_json.as_ref(),
                    )
                },
            )
    }

    #[pyo3(name="_INTERNAL_get_dynamic_config_async", signature = (user, name, options=None, evaluation_cache_keys=None))]
    pub fn _internal_get_dynamic_config_async(
        &self,
        py: Python<'_>,
        user: &StatsigUserPy,
        name: &str,
        options: Option<DynamicConfigEvaluationOptionsPy>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]",
            imports = ("typing", "collections.abc", "builtins")
        ))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyAny>> {
        self.inner.with_diagnostic_output_policy(|| {
            let (future, completion) = create_python_future(py)?;
            let cancelled = python_future_cancellation(py, &future)?;
            let mut completion = DynamicConfigFutureCompletion {
                future: completion,
                name: name.to_owned(),
                completed: false,
            };
            let statsig = Arc::clone(&self.inner);
            let user = statsig.clone_user_for_evaluation(&user.inner);
            let config_name = name.to_owned();
            let freeze_value = options.as_ref().is_some_and(|options| options.freeze_value);
            let options = options.map_or(DynamicConfigEvaluationOptions::default(), Into::into);
            let cache_keys = evaluation_cache_keys.map(Bound::unbind);
            let spawn_result = self.inner.statsig_runtime.spawn(TAG, move |_| async move {
                let internal = StatsigUserInternal::from_fast_user(&user, Some(&statsig));
                let evaluation = statsig
                    .use_raw_dynamic_config_with_options_for_internal_user_async(
                        &internal,
                        &config_name,
                        options,
                        |raw| {
                            SafeGil::run(|py| {
                                py.map(|py| {
                                    let cache_keys = cache_keys.as_ref().map(|keys| keys.bind(py));
                                    let frozen_json = FrozenJsonAllocator::for_call(
                                        py,
                                        freeze_value,
                                        cache_keys,
                                    )?;
                                    raw_dynamic_config_to_py_dict(
                                        py,
                                        raw,
                                        cache_keys,
                                        None,
                                        frozen_json.as_ref(),
                                    )
                                })
                            })
                        },
                    );
                let result = tokio::select! {
                    biased;
                    _ = cancelled => None,
                    result = evaluation => result,
                };
                // Complete only after core finalization has queued any valid exposure.
                if let Some(result) = result {
                    SafeGil::run(|py| {
                        if let Some(py) = py {
                            completion.complete(py, result);
                        }
                    });
                }
            });
            if let Err(error) = spawn_result {
                log_e!(TAG, "Failed to spawn dynamic config evaluation: {error}");
                let details = EvaluationDetails::error("Unavailable");
                let raw = DynamicConfigRaw::empty(name, &details);
                let result = raw_dynamic_config_to_py_dict(py, &raw, None, None, None);
                complete_dynamic_config_future(&future, py, result);
            }
            Ok(future)
        })
    }

    #[pyo3(name="_INTERNAL_get_dynamic_config_fields", signature = (user, name, field_names, options=None))]
    pub fn _internal_get_dynamic_config_fields(
        &self,
        py: Python,
        user: &StatsigUserPy,
        name: &str,
        #[gen_stub(override_type(
            type_repr = "collections.abc.Sequence[builtins.str]",
            imports = ("collections.abc", "builtins")
        ))]
        field_names: Bound<PyAny>,
        options: Option<DynamicConfigEvaluationOptionsPy>,
    ) -> PyResult<Option<Py<PyDict>>> {
        if !self
            .inner
            .options
            .experimental_flags
            .as_ref()
            .is_some_and(|flags| flags.contains("python_dynamic_config_field_projection"))
        {
            return Ok(None);
        }
        let fields = projection_fields(&field_names)?;
        let frozen = FrozenJsonAllocator::for_call(
            py,
            options.as_ref().is_some_and(|options| options.freeze_value),
            None,
        )?;
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_dynamic_config_with_options_for_internal_user(
                &user_internal,
                name,
                options.map_or(DynamicConfigEvaluationOptions::default(), |o| o.into()),
                |raw| raw_dynamic_config_projection_to_py_dict(py, raw, &fields, frozen.as_ref()),
            )
            .map(Some)
    }

    #[pyo3(name = "_INTERNAL_get_typed_config", signature = (user, name, options=None, allow_packaged_fallback=false))]
    pub fn _internal_get_typed_config(
        &self,
        py: Python<'_>,
        user: &StatsigUserPy,
        name: &str,
        options: Option<DynamicConfigEvaluationOptionsPy>,
        allow_packaged_fallback: bool,
    ) -> PyResult<Py<PyDict>> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner.use_typed_config_with_packaged_fallback(
            &user_internal,
            name,
            options.map_or(DynamicConfigEvaluationOptions::default(), Into::into),
            allow_packaged_fallback,
            |raw, source, revisions, packaged_fallback_eligible, packaged_fallback_tier| {
                let result =
                    crate::typed_config_py::typed_config_to_py_dict(py, raw, source, revisions)?;
                let dict = result.bind(py);
                dict.set_item(
                    "__typed_packaged_fallback_eligible",
                    packaged_fallback_eligible,
                )?;
                if packaged_fallback_eligible {
                    dict.set_item("__typed_packaged_fallback_tier", packaged_fallback_tier)?;
                }
                Ok(result)
            },
        )
    }

    #[pyo3(name="_INTERNAL_get_typed_config_async", signature = (user, name, options=None, allow_packaged_fallback=false))]
    pub fn _internal_get_typed_config_async(
        &self,
        py: Python<'_>,
        user: &StatsigUserPy,
        name: &str,
        options: Option<DynamicConfigEvaluationOptionsPy>,
        allow_packaged_fallback: bool,
    ) -> PyResult<Py<PyAny>> {
        self.inner.with_diagnostic_output_policy(|| {
            let (future, completion) = create_python_future(py)?;
            let cancelled = python_future_cancellation(py, &future)?;
            let mut completion = DynamicConfigFutureCompletion {
                future: completion,
                name: name.to_owned(),
                completed: false,
            };
            let statsig = Arc::clone(&self.inner);
            let user = statsig.clone_user_for_evaluation(&user.inner);
            let config_name = name.to_owned();
            let options = options.map_or(DynamicConfigEvaluationOptions::default(), Into::into);
            let spawn_result = self.inner.statsig_runtime.spawn(TAG, move |_| async move {
                let internal = StatsigUserInternal::from_fast_user(&user, Some(&statsig));
                let evaluation = statsig.use_typed_config_with_packaged_fallback_async(
                    &internal,
                    &config_name,
                    options,
                    allow_packaged_fallback,
                    |raw, source, revisions, eligible, tier| {
                        SafeGil::run(|py| {
                            py.map(|py| {
                                let result = crate::typed_config_py::typed_config_to_py_dict(
                                    py, raw, source, revisions,
                                )?;
                                let dict = result.bind(py);
                                dict.set_item("__typed_packaged_fallback_eligible", eligible)?;
                                if eligible {
                                    dict.set_item("__typed_packaged_fallback_tier", tier)?;
                                }
                                Ok(result)
                            })
                        })
                    },
                );
                let result = tokio::select! {
                    biased;
                    _ = cancelled => None,
                    result = evaluation => result,
                };
                // Complete only after core finalization has queued any valid exposure.
                if let Some(result) = result {
                    SafeGil::run(|py| {
                        if let Some(py) = py {
                            completion.complete(py, result);
                        }
                    });
                }
            });
            if let Err(error) = spawn_result {
                log_e!(TAG, "Failed to spawn dynamic config evaluation: {error}");
                let details = EvaluationDetails::error("Unavailable");
                let raw = DynamicConfigRaw::empty(name, &details);
                let result = raw_dynamic_config_to_py_dict(py, &raw, None, None, None);
                complete_dynamic_config_future(&future, py, result);
            }
            Ok(future)
        })
    }

    #[pyo3(name = "_INTERNAL_typed_config_context")]
    pub fn _internal_typed_config_context(
        &self,
        user: &StatsigUserPy,
        name: &str,
    ) -> crate::typed_config_py::NativeTypedConfigContext {
        crate::typed_config_py::NativeTypedConfigContext {
            statsig: self.inner.clone(),
            user: self.inner.clone_user_for_evaluation(&user.inner),
            name: name.to_string(),
        }
    }

    #[pyo3(name = "_INTERNAL_typed_config_updates")]
    pub fn _internal_typed_config_updates(&self) -> crate::typed_config_py::NativeConfigUpdates {
        crate::typed_config_py::NativeConfigUpdates {
            inner: self.inner.typed_config_updates(),
        }
    }

    #[pyo3(signature = (user, name))]
    pub fn manually_log_dynamic_config_exposure(
        &self,
        user: &StatsigUserPy,
        name: &str,
    ) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_dynamic_config_exposure_for_internal_user(&user_internal, &interned_name);
        Ok(())
    }

    #[pyo3(name="_INTERNAL_get_experiment", signature = (user, name, options=None, exposure_metadata=None, evaluation_cache_keys=None))]
    pub fn _internal_get_experiment(
        &self,
        user: &StatsigUserPy,
        name: &str,
        options: Option<ExperimentEvaluationOptionsPy>,
        exposure_metadata: Option<Bound<PyDict>>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]",
            imports = ("typing", "collections.abc", "builtins")
        ))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
        py: Python,
    ) -> PyResult<Py<PyDict>> {
        let mut options_actual = options
            .as_ref()
            .map_or(ExperimentEvaluationOptions::default(), |o| o.into());

        options_actual.user_persisted_values = options
            .and_then(|o| o.user_persisted_values)
            .and_then(|v| extract_user_persisted_values(py, name, v));

        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .use_raw_experiment_with_options_for_internal_user_with_metadata(
                &user_internal,
                name,
                options_actual,
                extract_event_metadata(exposure_metadata),
                |raw| raw_experiment_to_py_dict(py, raw, evaluation_cache_keys.as_ref(), None),
            )
    }

    /// Log a saved experiment assignment when the consuming operation runs.
    /// Very error-prone. Prefer get_layer() and layer.get(parameter, default) at
    /// the point of use. Consult the Statsig team before adopting this method
    /// for a custom cross-service flow.
    /// Pass the opaque payload from the trusted producer in the same Statsig
    /// project and environment. This instance logs the saved IDs and rule at
    /// the current time. Call once per executed exposure point. A retry or a
    /// payload from the wrong policy can bias results. Invalid payloads raise ValueError.
    #[pyo3(name = "log_deferred_experiment_exposure_DO_NOT_USE")]
    pub fn log_deferred_experiment_exposure(&self, payload: &str) -> PyResult<()> {
        self.inner
            .log_deferred_experiment_exposure(payload)
            .map_err(|error| pyo3::exceptions::PyValueError::new_err(error.to_string()))
    }

    #[pyo3(signature = (user, name))]
    pub fn manually_log_experiment_exposure(
        &self,
        user: &StatsigUserPy,
        name: &str,
    ) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_experiment_exposure_for_internal_user(&user_internal, &interned_name);
        Ok(())
    }

    #[pyo3(name="_INTERNAL_manually_log_experiment_exposure", signature = (user, name, exposure_metadata=None))]
    pub fn _internal_manually_log_experiment_exposure(
        &self,
        user: &StatsigUserPy,
        name: &str,
        exposure_metadata: Option<Bound<PyDict>>,
    ) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_experiment_exposure_for_internal_user_with_metadata(
                &user_internal,
                &interned_name,
                extract_event_metadata(exposure_metadata),
            );
        Ok(())
    }

    #[pyo3(name="_INTERNAL_get_layer", signature = (user, name, options=None, evaluation_cache_keys=None))]
    pub fn _internal_get_layer(
        &self,
        user: &StatsigUserPy,
        name: &str,
        options: Option<LayerEvaluationOptionsPy>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]",
            imports = ("typing", "collections.abc", "builtins")
        ))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
        py: Python,
    ) -> PyResult<Py<PyDict>> {
        let mut options_actual = options
            .as_ref()
            .map_or(LayerEvaluationOptions::default(), |o| o.into());

        options_actual.user_persisted_values = options
            .and_then(|o| o.user_persisted_values)
            .and_then(|v| extract_user_persisted_values(py, name, v));

        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner.use_raw_layer_with_options_for_internal_user(
            &user_internal,
            name,
            options_actual,
            |raw| raw_layer_to_py_dict(py, raw, evaluation_cache_keys.as_ref(), None),
        )
    }

    #[pyo3(name="_INTERNAL_log_layer_param_exposure", signature = (raw, param_name, exposure_metadata=None))]
    pub fn _internal_log_layer_param_exposure(
        &self,
        raw: PyRef<LayerParamExposureDataPy>,
        param_name: String,
        exposure_metadata: Option<Bound<PyDict>>,
    ) {
        self.inner
            .log_layer_param_exposure_from_partial_raw_ref_with_metadata(
                &raw.inner,
                param_name,
                extract_event_metadata(exposure_metadata),
            );
    }

    #[pyo3(signature = (user, name, param_name))]
    pub fn manually_log_layer_parameter_exposure(
        &self,
        user: &StatsigUserPy,
        name: &str,
        param_name: String,
    ) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_layer_parameter_exposure_for_internal_user(
                &user_internal,
                &interned_name,
                InternedString::from_string(param_name),
            );
        Ok(())
    }

    #[pyo3(name="_INTERNAL_manually_log_layer_parameter_exposure", signature = (user, name, param_name, exposure_metadata=None))]
    pub fn _internal_manually_log_layer_parameter_exposure(
        &self,
        user: &StatsigUserPy,
        name: &str,
        param_name: String,
        exposure_metadata: Option<Bound<PyDict>>,
    ) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        let interned_name = InternedString::from_str_ref(name);
        self.inner
            .manually_log_layer_parameter_exposure_for_internal_user_with_metadata(
                &user_internal,
                &interned_name,
                InternedString::from_string(param_name),
                extract_event_metadata(exposure_metadata),
            );
        Ok(())
    }

    #[pyo3(signature = (user, name, options=None))]
    pub fn get_parameter_store(
        &self,
        user: &StatsigUserPy,
        name: &str,
        options: Option<ParameterStoreEvaluationOptionsPy>,
    ) -> ParameterStorePy {
        let options_actual =
            options.map_or(ParameterStoreEvaluationOptions::default(), |o| o.into());
        ParameterStorePy {
            name: name.to_string(),
            inner_statsig: Arc::downgrade(&self.inner),
            user: user.inner.to_public_user(),
            options: options_actual,
        }
    }

    #[pyo3(signature = (user, hash=None, client_sdk_key=None, include_local_overrides=None))]
    pub fn get_client_initialize_response(
        &self,
        user: &StatsigUserPy,
        hash: Option<&str>,
        client_sdk_key: Option<&str>,
        include_local_overrides: Option<bool>,
    ) -> String {
        let mut opts = ClientInitResponseOptions::default();
        if hash == Some("none") {
            opts.hash_algorithm = Some(HashAlgorithm::None);
        }
        if hash == Some("sha256") {
            opts.hash_algorithm = Some(HashAlgorithm::Sha256);
        }
        if let Some(client_sdk_key) = client_sdk_key {
            opts.client_sdk_key = Some(client_sdk_key.to_string());
        }
        opts.include_local_overrides = include_local_overrides;
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner
            .get_client_init_response_with_options_as_string_for_internal_user(
                &user_internal,
                &opts,
            )
    }

    #[pyo3(signature = (user, options=None))]
    pub fn bulk_evaluate(
        &self,
        py: Python,
        user: &StatsigUserPy,
        options: Option<BulkEvaluationOptionsPy>,
    ) -> PyResult<Py<PyDict>> {
        bulk_evaluate_for_python(py, &self.inner, user, options, None)
    }

    #[pyo3(name="_INTERNAL_bulk_evaluate", signature = (user, options=None, evaluation_cache_keys=None))]
    pub fn _internal_bulk_evaluate(
        &self,
        py: Python,
        user: &StatsigUserPy,
        options: Option<BulkEvaluationOptionsPy>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[collections.abc.KeysView[builtins.int]]",
            imports = ("typing", "collections.abc", "builtins")
        ))]
        evaluation_cache_keys: Option<Bound<PyAny>>,
    ) -> PyResult<Py<PyDict>> {
        bulk_evaluate_for_python(
            py,
            &self.inner,
            user,
            options,
            evaluation_cache_keys.as_ref(),
        )
    }

    #[pyo3(signature = (token))]
    pub fn log_delayed_exposure(&self, token: &str) -> bool {
        self.inner.log_delayed_exposure(token)
    }

    #[pyo3(signature = (token, parameter_name))]
    pub fn log_delayed_layer_parameter_exposure(&self, token: &str, parameter_name: &str) -> bool {
        self.inner
            .log_delayed_layer_parameter_exposure(token, parameter_name)
    }

    #[pyo3(signature = (token))]
    pub fn release_delayed_exposure(&self, token: &str) -> bool {
        self.inner.release_delayed_exposure(token)
    }

    #[pyo3(signature = (tokens))]
    pub fn release_delayed_exposures(&self, tokens: Vec<String>) -> usize {
        self.inner.release_delayed_exposures(&tokens)
    }

    #[pyo3(signature = (gate_name, value, id=None))]
    pub fn override_gate(&self, gate_name: &str, value: bool, id: Option<&str>) -> PyResult<()> {
        self.inner.override_gate(gate_name, value, id);
        Ok(())
    }

    #[pyo3(signature = (config_name, value, id=None))]
    pub fn override_dynamic_config(
        &self,
        config_name: &str,
        value: Bound<PyDict>,
        id: Option<&str>,
    ) -> PyResult<()> {
        let value_inner = py_dict_to_json_value_map(&value);
        self.inner
            .override_dynamic_config(config_name, value_inner, id);
        Ok(())
    }

    #[pyo3(signature = (experiment_name, value, id=None))]
    pub fn override_experiment(
        &self,
        experiment_name: &str,
        value: Bound<PyDict>,
        id: Option<&str>,
    ) -> PyResult<()> {
        let value_inner = py_dict_to_json_value_map(&value);
        self.inner
            .override_experiment(experiment_name, value_inner, id);
        Ok(())
    }

    #[pyo3(signature = (layer_name, value, id=None))]
    pub fn override_layer(
        &self,
        layer_name: &str,
        value: Bound<PyDict>,
        id: Option<&str>,
    ) -> PyResult<()> {
        let value_inner = py_dict_to_json_value_map(&value);
        self.inner.override_layer(layer_name, value_inner, id);
        Ok(())
    }

    #[pyo3(signature = (parameter_store_name, value, id=None))]
    pub fn override_parameter_store(
        &self,
        parameter_store_name: &str,
        value: Bound<PyDict>,
        id: Option<&str>,
    ) -> PyResult<()> {
        let value_inner = py_dict_to_json_value_map(&value);
        self.inner
            .override_parameter_store(parameter_store_name, value_inner, id);
        Ok(())
    }

    #[pyo3(signature = (experiment_name, group_name, id=None))]
    pub fn override_experiment_by_group_name(
        &self,
        experiment_name: &str,
        group_name: &str,
        id: Option<&str>,
    ) -> PyResult<()> {
        self.inner
            .override_experiment_by_group_name(experiment_name, group_name, id);
        Ok(())
    }

    #[pyo3(signature = (gate_name, id=None))]
    pub fn remove_gate_override(&self, gate_name: &str, id: Option<&str>) -> PyResult<()> {
        self.inner.remove_gate_override(gate_name, id);
        Ok(())
    }

    #[pyo3(signature = (config_name, id=None))]
    pub fn remove_dynamic_config_override(
        &self,
        config_name: &str,
        id: Option<&str>,
    ) -> PyResult<()> {
        self.inner.remove_dynamic_config_override(config_name, id);
        Ok(())
    }

    #[pyo3(signature = (experiment_name, id=None))]
    pub fn remove_experiment_override(
        &self,
        experiment_name: &str,
        id: Option<&str>,
    ) -> PyResult<()> {
        self.inner.remove_experiment_override(experiment_name, id);
        Ok(())
    }

    #[pyo3(signature = (layer_name, id=None))]
    pub fn remove_layer_override(&self, layer_name: &str, id: Option<&str>) -> PyResult<()> {
        self.inner.remove_layer_override(layer_name, id);
        Ok(())
    }

    #[pyo3(signature = (parameter_store_name, id=None))]
    pub fn remove_parameter_store_override(
        &self,
        parameter_store_name: &str,
        id: Option<&str>,
    ) -> PyResult<()> {
        self.inner
            .remove_parameter_store_override(parameter_store_name, id);
        Ok(())
    }

    #[pyo3(signature = ())]
    pub fn remove_all_overrides(&self) -> PyResult<()> {
        self.inner.remove_all_overrides();
        Ok(())
    }

    #[pyo3(name = "get_feature_gate_list")]
    pub fn get_feature_gate_list(&self) -> Vec<String> {
        self.inner.get_feature_gate_list()
    }

    #[pyo3(name = "get_dynamic_config_list")]
    pub fn get_dynamic_config_list(&self) -> Vec<String> {
        self.inner.get_dynamic_config_list()
    }

    #[pyo3(name = "get_experiment_list")]
    pub fn get_experiment_list(&self) -> Vec<String> {
        self.inner.get_experiment_list()
    }

    #[pyo3(name = "get_parameter_store_list")]
    pub fn get_parameter_store_list(&self) -> Vec<String> {
        self.inner.get_parameter_store_list()
    }

    #[pyo3(signature = (user))]
    pub fn identify(&self, user: &StatsigUserPy) -> PyResult<()> {
        let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(&self.inner));
        self.inner.identify_internal_user(&user_internal);
        Ok(())
    }
}

fn get_completion_event(py: Python) -> PyResult<(Py<PyAny>, Py<PyAny>)> {
    let threading = PyModule::import(py, "threading")?;
    let event = threading.call_method0("Event")?;
    let event_clone: Py<PyAny> = event.clone().unbind();

    Ok((event.unbind(), event_clone))
}

fn create_python_future(py: Python) -> PyResult<(Py<PyAny>, Py<PyAny>)> {
    let concurrent = PyModule::import(py, "concurrent.futures")?;
    let future = concurrent.getattr("Future")?.call0()?;
    let future_clone: Py<PyAny> = future.clone().unbind();

    Ok((future.unbind(), future_clone))
}

fn convert_to_number(value: Option<&Bound<PyAny>>) -> Option<f64> {
    let value = value?;

    value.extract::<f64>().ok()
}

fn convert_to_string(value: Option<&Bound<PyAny>>) -> Option<String> {
    let value = value?;

    value.extract::<String>().ok()
}

fn extract_event_metadata(metadata: Option<Bound<PyDict>>) -> Option<HashMap<String, Value>> {
    metadata.map(|m| py_dict_to_json_value_map(&m))
}

fn bulk_evaluate_for_python(
    py: Python,
    statsig: &Statsig,
    user: &StatsigUserPy,
    options: Option<BulkEvaluationOptionsPy>,
    evaluation_cache_keys: Option<&Bound<PyAny>>,
) -> PyResult<Py<PyDict>> {
    let frozen_json = FrozenJsonAllocator::for_call(
        py,
        options
            .as_ref()
            .is_some_and(|options| options.freeze_dynamic_configs),
        evaluation_cache_keys,
    )?;
    let options = options.map_or_else(
        || BulkEvaluationOptions {
            include_local_override: true,
            ..BulkEvaluationOptions::default()
        },
        Into::into,
    );
    let resolved = statsig.resolve_bulk_evaluation_options(options);
    let user_internal = StatsigUserInternal::from_fast_user(&user.inner, Some(statsig))
        .with_bulk_evaluation_deadlines(statsig);
    bulk_evaluate_to_py_dict(
        py,
        statsig,
        &user_internal,
        resolved,
        evaluation_cache_keys,
        frozen_json.as_ref(),
    )
}

fn bulk_evaluate_to_py_dict(
    py: Python,
    statsig: &Statsig,
    user_internal: &StatsigUserInternal<'_, '_>,
    resolved: statsig_rust::ResolvedBulkEvaluationOptions,
    evaluation_cache_keys: Option<&Bound<PyAny>>,
    frozen_json: Option<&FrozenJsonAllocator<'_>>,
) -> PyResult<Py<PyDict>> {
    let result = PyDict::new(py);
    let include_local_override = resolved.include_local_override;
    let pending_cache = evaluation_cache_keys.map(|_| PyDict::new(py));

    let gates = PyDict::new(py);
    for name in resolved.feature_gates {
        let (dict, exposure_token) = statsig
            .use_raw_feature_gate_with_delayed_exposure_with_options_for_internal_user(
                user_internal,
                &name,
                include_local_override,
                |raw| raw_gate_to_py_dict(py, raw),
            );
        let dict = dict?;
        set_exposure_token(py, &dict, exposure_token.as_deref())?;
        gates.set_item(name, dict)?;
    }
    result.set_item("feature_gates", gates)?;

    let configs = PyDict::new(py);
    for name in resolved.dynamic_configs {
        let (dict, exposure_token) = statsig
            .use_raw_dynamic_config_with_delayed_exposure_with_options_for_internal_user(
                user_internal,
                &name,
                include_local_override,
                |raw| {
                    raw_dynamic_config_to_py_dict(
                        py,
                        raw,
                        evaluation_cache_keys,
                        pending_cache.as_ref(),
                        frozen_json,
                    )
                },
            );
        let dict = dict?;
        set_exposure_token(py, &dict, exposure_token.as_deref())?;
        configs.set_item(name, dict)?;
    }
    result.set_item("dynamic_configs", configs)?;

    let experiments = PyDict::new(py);
    for name in resolved.experiments {
        let options = ExperimentEvaluationOptions::default();
        let (dict, exposure_token) = statsig
            .use_raw_experiment_with_delayed_exposure_with_options_for_internal_user(
                user_internal,
                &name,
                options,
                include_local_override,
                |raw| {
                    raw_experiment_to_py_dict(
                        py,
                        raw,
                        evaluation_cache_keys,
                        pending_cache.as_ref(),
                    )
                },
            );
        let dict = dict?;
        set_exposure_token(py, &dict, exposure_token.as_deref())?;
        experiments.set_item(name, dict)?;
    }
    result.set_item("experiments", experiments)?;

    let layers = PyDict::new(py);
    for name in resolved.layers {
        let options = LayerEvaluationOptions::default();
        let (dict, exposure_token) = statsig
            .use_raw_layer_with_delayed_exposure_with_options_for_internal_user(
                user_internal,
                &name,
                options,
                include_local_override,
                |raw| raw_layer_to_py_dict(py, raw, evaluation_cache_keys, pending_cache.as_ref()),
            );
        let dict = dict?;
        set_exposure_token(py, &dict, exposure_token.as_deref())?;
        layers.set_item(name, dict)?;
    }
    result.set_item("layer_configs", layers)?;

    Ok(result.unbind())
}

fn set_exposure_token(py: Python, dict: &Py<PyDict>, exposure_token: Option<&str>) -> PyResult<()> {
    dict.bind(py).set_item("exposureToken", exposure_token)?;
    Ok(())
}

fn extract_user_persisted_values(
    py: Python,
    spec_name: &str,
    values: Py<PyDict>,
) -> Option<UserPersistedValues> {
    match convert_dict_to_user_persisted_values(py, values, spec_name) {
        Ok(persisted) => Some(persisted),
        Err(e) => {
            log_e!(
                TAG,
                "Failed to convert persisted values from pydict to rust: {} {:?}",
                spec_name,
                e
            );
            None
        }
    }
}

fn call_completion_event(event: &Py<PyAny>, py: Python) {
    if let Err(e) = event.as_ref().call_method0(py, "set") {
        log_e!(TAG, "Failed to set event: {}", e);
    }
}

fn call_completion_future<'py, A>(future: &Py<PyAny>, py: Python<'py>, args: A)
where
    A: PyCallArgs<'py>,
{
    if let Err(e) = future.as_ref().call_method1(py, "set_result", args) {
        log_e!(TAG, "Failed to set future result: {}", e);
    }
}

fn complete_dynamic_config_future(
    future: &Py<PyAny>,
    py: Python<'_>,
    result: PyResult<Py<PyDict>>,
) {
    if future
        .bind(py)
        .call_method0("done")
        .and_then(|value| value.extract::<bool>())
        .unwrap_or(true)
    {
        return;
    }
    match result {
        Ok(value) => call_completion_future(future, py, (value,)),
        Err(error) => {
            if let Err(error) = future
                .bind(py)
                .call_method1("set_exception", (error.value(py),))
            {
                log_e!(TAG, "Failed to complete dynamic config future: {error}");
            }
        }
    }
}

// Runtime shutdown can drop a task before it starts or while awaiting a download.
// Always settle its Python Future so callers cannot wait forever.
struct DynamicConfigFutureCompletion {
    future: Py<PyAny>,
    name: String,
    completed: bool,
}

impl DynamicConfigFutureCompletion {
    fn complete(&mut self, py: Python<'_>, result: PyResult<Py<PyDict>>) {
        self.completed = true;
        complete_dynamic_config_future(&self.future, py, result);
    }
}

impl Drop for DynamicConfigFutureCompletion {
    fn drop(&mut self) {
        if self.completed {
            return;
        }
        SafeGil::run(|py| {
            if let Some(py) = py {
                let details = EvaluationDetails::error("Unavailable");
                let raw = DynamicConfigRaw::empty(&self.name, &details);
                let result = raw_dynamic_config_to_py_dict(py, &raw, None, None, None);
                complete_dynamic_config_future(&self.future, py, result);
            }
        });
    }
}

fn python_future_cancellation(
    py: Python<'_>,
    future: &Py<PyAny>,
) -> PyResult<tokio::sync::oneshot::Receiver<()>> {
    let (sender, receiver) = tokio::sync::oneshot::channel();
    let sender = Mutex::new(Some(sender));
    let callback = PyCFunction::new_closure(py, None, None, move |args, _| -> PyResult<()> {
        if !args.get_item(0)?.call_method0("cancelled")?.is_truthy()? {
            return Ok(());
        }
        if let Some(sender) = sender.lock().take() {
            let _ = sender.send(());
        }
        Ok(())
    })?;
    future
        .bind(py)
        .call_method1("add_done_callback", (callback,))?;
    Ok(receiver)
}

struct PublishCompletion(Option<Py<PyAny>>);

impl PublishCompletion {
    fn resolve(&mut self, result: Result<(), &'static str>) {
        let Some(future) = self.0.take() else { return };
        SafeGil::run(|py| {
            let Some(py) = py else { return };
            let resolved = match result {
                Ok(()) => future.call_method1(py, "set_result", (py.None(),)),
                Err(name) => {
                    future.call_method1(py, "set_exception", (PyRuntimeError::new_err(name),))
                }
            };
            if resolved.is_err() {
                log_e!(
                    "Statsig.publish_mmap_specs",
                    "Failed to resolve publication future"
                );
            }
        });
    }
}

impl Drop for PublishCompletion {
    fn drop(&mut self) {
        self.resolve(Err("PublicationInterrupted"));
    }
}
