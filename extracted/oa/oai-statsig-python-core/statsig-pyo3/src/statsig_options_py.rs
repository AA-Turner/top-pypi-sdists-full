use crate::event_logging_adapter_base_py::EventLoggingAdapterBasePy;
use crate::output_logger_provider_base_py::OutputLoggerProviderBasePy;
use crate::safe_gil::SafeGil;
use crate::statsig_persistent_storage_override_adapter_py::{
    PersistentStorageBasePy, StatsigPersistentStorageOverrideAdapter,
};
use crate::valid_primitives_py::ValidPrimitivesPy;
use crate::{
    data_store_base_py::DataStoreBasePy, observability_client_base_py::ObservabilityClientBasePy,
};
use pyo3::prelude::*;
use pyo3::types::{PyInt, PyList};
use pyo3_stub_gen::derive::*;
use statsig_rust::data_store_interface::DataStoreTrait;
use statsig_rust::networking::proxy_config::ProxyConfig;
use statsig_rust::output_logger::OutputLogProvider;
use statsig_rust::statsig_options::DEFAULT_INIT_TIMEOUT_MS;
use statsig_rust::{ConfigCompressionMode, PersistentStorage, SpecAdapterConfig, log_w};
use statsig_rust::{ObservabilityClient, StatsigOptions, output_logger::LogLevel};
use std::collections::{HashMap, HashSet};
use std::sync::{Arc, Weak};

const TAG: &str = stringify!(StatsigOptionsPy);

#[gen_stub_pyclass]
#[pyclass(
    name = "SpecAdapterConfig",
    module = "statsig_python_core",
    from_py_object
)]
#[derive(Clone)]
pub struct SpecAdapterConfigPy {
    #[pyo3(get, set)]
    pub adapter_type: String,

    #[pyo3(get, set)]
    pub specs_url: Option<String>,

    #[pyo3(get, set)]
    pub init_timeout_ms: Option<u64>,
}

#[pymethods]
impl SpecAdapterConfigPy {
    #[new]
    #[pyo3(signature = (adapter_type, specs_url=None, init_timeout_ms=None))]
    pub fn new(
        adapter_type: String,
        specs_url: Option<String>,
        init_timeout_ms: Option<u64>,
    ) -> Self {
        Self {
            adapter_type,
            specs_url,
            init_timeout_ms,
        }
    }
}

impl From<SpecAdapterConfigPy> for SpecAdapterConfig {
    fn from(value: SpecAdapterConfigPy) -> Self {
        Self {
            adapter_type: value.adapter_type.into(),
            init_timeout_ms: value.init_timeout_ms.unwrap_or(DEFAULT_INIT_TIMEOUT_MS),
            specs_url: value.specs_url,
            authentication_mode: None,
            ca_cert_path: None,
            client_cert_path: None,
            domain_name: None,
            client_key_path: None,
        }
    }
}

#[gen_stub_pyclass]
#[pyclass(name = "ProxyConfig", module = "statsig_python_core", from_py_object)]
#[derive(Clone)]
pub struct ProxyConfigPy {
    #[pyo3(get, set)]
    pub proxy_host: Option<String>,
    #[pyo3(get, set)]
    pub proxy_port: Option<u16>,
    #[pyo3(get, set)]
    pub proxy_auth: Option<String>,
    #[pyo3(get, set)]
    pub proxy_protocol: Option<String>,
    #[pyo3(get, set)]
    pub ca_cert_path: Option<String>,
}

#[gen_stub_pymethods]
#[pymethods]
impl ProxyConfigPy {
    #[new]
    #[pyo3(signature = (proxy_host=None, proxy_port=None, proxy_auth=None, proxy_protocol=None, ca_cert_path=None))]
    fn new(
        proxy_host: Option<String>,
        proxy_port: Option<u16>,
        proxy_auth: Option<String>,
        proxy_protocol: Option<String>,
        ca_cert_path: Option<String>,
    ) -> Self {
        ProxyConfigPy {
            proxy_host,
            proxy_port,
            proxy_auth,
            proxy_protocol,
            ca_cert_path,
        }
    }
}

#[gen_stub_pyclass]
#[pyclass(name = "StatsigOptions", module = "statsig_python_core")]
#[derive(FromPyObject, Default)]
pub struct StatsigOptionsPy {
    #[pyo3(get, set)]
    pub specs_url: Option<String>,
    #[pyo3(get, set)]
    pub specs_sync_interval_ms: Option<u32>,
    #[pyo3(get, set)]
    pub init_timeout_ms: Option<u64>,
    #[pyo3(get, set)]
    pub log_event_url: Option<String>,
    #[pyo3(get, set)]
    pub disable_all_logging: Option<bool>,
    /// Skip Statsig-side diagnostics and SDK exception uploads for this SDK instance.
    /// True opts in; False or None preserves existing reporting. ObservabilityClient,
    /// local output logs, exposures, and custom events remain enabled. Read when the
    /// SDK is constructed; create a new SDK instance to change this setting.
    #[pyo3(get, set)]
    pub disable_remote_telemetry: Option<bool>,
    #[pyo3(get, set)]
    pub disable_network: Option<bool>,
    #[pyo3(get, set)]
    pub log_event_connection_reuse: Option<bool>,
    /// Prefer HTTP/2 while allowing HTTP/1.1. Disabled by default; True opts in.
    #[pyo3(get, set)]
    pub prefer_http2: Option<bool>,
    #[pyo3(get, set)]
    pub event_logging_flush_interval_ms: Option<u32>,
    #[pyo3(get, set)]
    pub event_logging_max_queue_size: Option<u32>,
    #[pyo3(get, set)]
    pub event_logging_max_pending_batch_queue_size: Option<u32>,
    /// When true, fetch the manifest at startup and load all lists
    /// reachable from a spec before evaluation. Synchronous getters wait up to
    /// 120 ms by default. On timeout, they return a partial result while loading continues.
    /// Set STATSIG_LAZY_ID_LIST_LOAD_TIMEOUT_MS before SDK construction to override
    /// the wait with 1..=4294967295 milliseconds; missing/invalid values use 120.
    /// False or None selects eager loading. Recreate the SDK to switch modes.
    #[pyo3(get, set)]
    pub lazy_load_id_lists: Option<bool>,
    /// Exact list names to load at initialization even in lazy mode. Unset/empty keeps
    /// all lists lazy; eager mode still loads everything. Missing names retry on polls,
    /// remote lists stay remote, and selected lists stay refreshed. Recreate the SDK to change.
    #[pyo3(get, set)]
    pub id_lists_to_load_on_init: Option<Vec<String>>,
    /// Enabled ID lists use Elias–Fano by default and request snapshots from a compatible
    /// download_id_list_file_api. Set to False for raw downloads and hash storage.
    #[pyo3(get, set)]
    pub enable_id_list_elias_fano: Option<bool>,
    /// Maximum simultaneous index builds during eager private ID-list initialization.
    /// Use an integer from 1 to 32. Unset or out-of-range values use 1 (serial).
    /// Create a new SDK instance to change this setting.
    #[pyo3(get, set)]
    pub id_list_init_build_concurrency: Option<Py<PyInt>>,
    #[pyo3(get, set)]
    pub enable_id_list_access_metrics: Option<bool>,
    #[pyo3(get, set)]
    pub enable_dcs_deltas: Option<bool>,
    /// Load dynamic configs marked lazy on demand. True opts in; False or None keeps eager loading.
    /// Read at SDK construction; recreate the SDK to change this setting.
    #[pyo3(get, set)]
    pub enable_lazy_load_dc_to_lazy_load: Option<bool>,
    #[pyo3(get, set)]
    pub wait_for_user_agent_init: Option<bool>,
    #[pyo3(get, set)]
    pub wait_for_country_lookup_init: Option<bool>,
    #[pyo3(get, set)]
    pub disable_country_lookup: Option<bool>,
    #[pyo3(get, set)]
    pub id_lists_url: Option<String>,
    /// Trusted directory where eager and lazy workers share initial indexes.
    /// Each worker fetches its own manifest and updates. Omit for private lists.
    #[pyo3(get, set)]
    pub shared_id_lists_dir: Option<String>,
    #[pyo3(get, set)]
    pub download_id_list_file_api: Option<String>,
    #[pyo3(get, set)]
    pub id_lists_sync_interval_ms: Option<u32>,
    #[pyo3(get, set)]
    pub fallback_to_statsig_api: Option<bool>,
    /// Total primary attempts for each built-in HTTP specs, ID-list manifest, or file/range read.
    /// Values 1..=4294967295 override all primary budgets; 1 disables primary retries.
    /// Unset or out-of-range values retain defaults: foreground specs/manifests 2,
    /// background specs 4 (body-read failures at most 2), files 2.
    /// Retries wait exponentially from 200 ms plus 0..100 ms jitter. Success, terminal errors,
    /// shutdown, or the existing initialization deadline may stop earlier. Fallback remains
    /// one eligible attempt; hydration and event-write retry budgets are unchanged.
    #[pyo3(get, set)]
    pub state_read_primary_attempts: Option<i64>,
    #[pyo3(get, set)]
    pub environment: Option<String>,
    #[pyo3(get, set)]
    pub service_name: Option<String>,
    #[pyo3(get, set)]
    pub sdk_instance_id: Option<String>,
    #[pyo3(get, set)]
    pub sdk_runtime_thread_count: Option<usize>,
    /// Configuring this uses the shared Statsig-owned Tokio runtime; see the core option docs.
    pub runtime_thread_start_callback: Option<Py<PyAny>>,
    #[pyo3(get, set)]
    pub output_log_level: Option<String>,
    #[pyo3(get, set)]
    pub global_custom_fields: Option<HashMap<String, ValidPrimitivesPy>>,
    #[pyo3(get, set)]
    pub observability_client: Option<Py<ObservabilityClientBasePy>>,
    #[pyo3(get, set)]
    pub output_logger_provider: Option<Py<OutputLoggerProviderBasePy>>,
    #[pyo3(get, set)]
    pub event_logging_adapter: Option<Py<EventLoggingAdapterBasePy>>,
    #[pyo3(get, set)]
    pub data_store: Option<Py<DataStoreBasePy>>,
    #[pyo3(get, set)]
    pub data_store_key_schema_version: Option<String>,
    #[pyo3(get, set)]
    pub persistent_storage: Option<Py<PersistentStorageBasePy>>,
    #[pyo3(get, set)]
    pub config_compression_mode: Option<String>,
    #[pyo3(get, set)]
    pub proxy_config: Option<Py<ProxyConfigPy>>,
    #[pyo3(get, set)]
    pub spec_adapter_configs: Option<Py<PyList>>,
    #[pyo3(get, set)]
    pub use_third_party_ua_parser: Option<bool>,
    #[pyo3(get, set)]
    pub disable_disk_access: Option<bool>,
    #[pyo3(get, set)]
    pub experimental_flags: Option<HashSet<String>>,
    pub evaluation_cache: Option<Py<PyAny>>,
}

#[gen_stub_pymethods]
#[pymethods]
impl StatsigOptionsPy {
    #[new]
    #[pyo3(signature = (
        specs_url=None,
        specs_sync_interval_ms=None,
        init_timeout_ms=None,
        log_event_url=None,
        disable_all_logging=None,
        disable_network=None,
        log_event_connection_reuse=None,
        event_logging_flush_interval_ms=None,
        event_logging_max_queue_size=None,
        event_logging_max_pending_batch_queue_size=None,
        *,
        enable_dcs_deltas=None,
        wait_for_user_agent_init=None,
        wait_for_country_lookup_init=None,
        disable_country_lookup=None,
        id_lists_url=None,
        download_id_list_file_api=None,
        id_lists_sync_interval_ms=None,
        fallback_to_statsig_api=None,
        environment=None,
        service_name=None,
        sdk_instance_id=None,
        sdk_runtime_thread_count=None,
        runtime_thread_start_callback=None,
        output_log_level=None,
        global_custom_fields=None,
        observability_client=None,
        data_store=None,
        data_store_key_schema_version=None,
        persistent_storage=None,
        config_compression_mode=None,
        proxy_config=None,
        output_logger_provider=None,
        spec_adapter_configs=None,
        use_third_party_ua_parser=None,
        disable_disk_access=None,
        experimental_flags=None,
        event_logging_adapter=None,
        evaluation_cache=None,
        prefer_http2=None,
        state_read_primary_attempts=None,
        shared_id_lists_dir=None,
        enable_id_list_elias_fano=None,
        disable_remote_telemetry=None,
        id_list_init_build_concurrency=None,
        enable_id_list_access_metrics=None,
        lazy_load_id_lists=None,
        enable_lazy_load_dc_to_lazy_load=None,
        id_lists_to_load_on_init=None,
    ))]
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        specs_url: Option<String>,
        specs_sync_interval_ms: Option<u32>,
        init_timeout_ms: Option<u64>,
        log_event_url: Option<String>,
        disable_all_logging: Option<bool>,
        disable_network: Option<bool>,
        log_event_connection_reuse: Option<bool>,
        event_logging_flush_interval_ms: Option<u32>,
        event_logging_max_queue_size: Option<u32>,
        event_logging_max_pending_batch_queue_size: Option<u32>,
        enable_dcs_deltas: Option<bool>,
        wait_for_user_agent_init: Option<bool>,
        wait_for_country_lookup_init: Option<bool>,
        disable_country_lookup: Option<bool>,
        id_lists_url: Option<String>,
        download_id_list_file_api: Option<String>,
        id_lists_sync_interval_ms: Option<u32>,
        fallback_to_statsig_api: Option<bool>,
        environment: Option<String>,
        service_name: Option<String>,
        sdk_instance_id: Option<String>,
        sdk_runtime_thread_count: Option<usize>,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[typing.Callable[[], None]]",
            imports = ("typing")
        ))]
        runtime_thread_start_callback: Option<Py<PyAny>>,
        output_log_level: Option<String>,
        global_custom_fields: Option<HashMap<String, ValidPrimitivesPy>>,
        observability_client: Option<Py<ObservabilityClientBasePy>>,
        data_store: Option<Py<DataStoreBasePy>>,
        data_store_key_schema_version: Option<String>,
        persistent_storage: Option<Py<PersistentStorageBasePy>>,
        config_compression_mode: Option<String>,
        proxy_config: Option<Py<ProxyConfigPy>>,
        output_logger_provider: Option<Py<OutputLoggerProviderBasePy>>,
        spec_adapter_configs: Option<Py<PyList>>,
        use_third_party_ua_parser: Option<bool>,
        disable_disk_access: Option<bool>,
        experimental_flags: Option<HashSet<String>>,
        event_logging_adapter: Option<Py<EventLoggingAdapterBasePy>>,
        // The evaluation_cache property shadows the module name in the stub.
        #[gen_stub(override_type(
            type_repr = "typing.Optional[_evaluation_cache.EvaluationCache]",
            imports = ("typing", "statsig_python_core.evaluation_cache as _evaluation_cache")
        ))]
        evaluation_cache: Option<Py<PyAny>>,
        prefer_http2: Option<bool>,
        state_read_primary_attempts: Option<i64>,
        shared_id_lists_dir: Option<String>,
        enable_id_list_elias_fano: Option<bool>,
        disable_remote_telemetry: Option<bool>,
        id_list_init_build_concurrency: Option<Py<PyInt>>,
        enable_id_list_access_metrics: Option<bool>,
        lazy_load_id_lists: Option<bool>,
        enable_lazy_load_dc_to_lazy_load: Option<bool>,
        id_lists_to_load_on_init: Option<Vec<String>>,
    ) -> Self {
        Self {
            specs_url,
            specs_sync_interval_ms,
            init_timeout_ms,
            log_event_url,
            disable_all_logging,
            disable_remote_telemetry,
            log_event_connection_reuse,
            prefer_http2,
            state_read_primary_attempts,
            event_logging_flush_interval_ms,
            event_logging_max_queue_size,
            event_logging_max_pending_batch_queue_size,
            lazy_load_id_lists,
            id_lists_to_load_on_init,
            enable_id_list_elias_fano,
            id_list_init_build_concurrency,
            enable_id_list_access_metrics,
            enable_dcs_deltas,
            enable_lazy_load_dc_to_lazy_load,
            wait_for_user_agent_init,
            wait_for_country_lookup_init,
            disable_country_lookup,
            id_lists_url,
            shared_id_lists_dir,
            download_id_list_file_api,
            id_lists_sync_interval_ms,
            fallback_to_statsig_api,
            environment,
            service_name,
            sdk_instance_id,
            sdk_runtime_thread_count,
            runtime_thread_start_callback,
            output_log_level,
            global_custom_fields,
            observability_client,
            data_store,
            data_store_key_schema_version,
            disable_network,
            persistent_storage,
            config_compression_mode,
            proxy_config,
            output_logger_provider,
            event_logging_adapter,
            spec_adapter_configs,
            use_third_party_ua_parser,
            disable_disk_access,
            experimental_flags,
            evaluation_cache,
        }
    }

    #[getter]
    #[gen_stub(override_return_type(
        type_repr = "typing.Optional[typing.Callable[[], None]]",
        imports = ("typing")
    ))]
    fn runtime_thread_start_callback(&self, py: Python<'_>) -> Option<Py<PyAny>> {
        self.runtime_thread_start_callback
            .as_ref()
            .map(|callback| callback.clone_ref(py))
    }

    #[setter]
    fn set_runtime_thread_start_callback(
        &mut self,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[typing.Callable[[], None]]",
            imports = ("typing")
        ))]
        runtime_thread_start_callback: Option<Py<PyAny>>,
    ) {
        self.runtime_thread_start_callback = runtime_thread_start_callback;
    }

    #[getter]
    #[gen_stub(override_return_type(
        type_repr = "typing.Optional[_evaluation_cache.EvaluationCache]",
        imports = ("typing", "statsig_python_core.evaluation_cache as _evaluation_cache")
    ))]
    fn evaluation_cache(&self, py: Python<'_>) -> Option<Py<PyAny>> {
        self.evaluation_cache
            .as_ref()
            .map(|cache| cache.clone_ref(py))
    }

    #[setter]
    fn set_evaluation_cache(
        &mut self,
        #[gen_stub(override_type(
            type_repr = "typing.Optional[_evaluation_cache.EvaluationCache]",
            imports = ("typing", "statsig_python_core.evaluation_cache as _evaluation_cache")
        ))]
        evaluation_cache: Option<Py<PyAny>>,
    ) {
        self.evaluation_cache = evaluation_cache;
    }
}

pub(crate) fn safe_convert_to_statsig_options(
    py: Python,
    opts: Option<StatsigOptionsPy>,
) -> (Option<StatsigOptions>, Option<Arc<dyn ObservabilityClient>>) {
    let opts = match opts {
        Some(opts) => opts,
        None => return (None, None),
    };

    let (ob_client_weak, ob_client_strong) =
        extract_observability_client(py, &opts.observability_client);

    let opts = create_inner_statsig_options(py, opts, ob_client_weak);

    (Some(opts), ob_client_strong)
}

#[allow(deprecated)]
fn create_inner_statsig_options(
    py: Python,
    opts: StatsigOptionsPy,
    ob_client_weak: Option<Weak<dyn ObservabilityClient>>,
) -> StatsigOptions {
    let mut global_custom_fields = None;
    if let Some(fields) = opts.global_custom_fields {
        let converted = fields
            .into_iter()
            .map(|(k, v)| (k, v.into_dynamic_value()))
            .collect();

        global_custom_fields = Some(converted);
    }

    let runtime_thread_start_callback = opts.runtime_thread_start_callback.map(|callback| {
        Arc::new(move || {
            SafeGil::run(|py| {
                let Some(py) = py else {
                    return;
                };
                if let Err(error) = callback.call0(py) {
                    eprintln!("{TAG}: runtime thread start callback failed: {error}");
                }
            });
        }) as statsig_rust::statsig_options::RuntimeThreadStartCallback
    });

    StatsigOptions {
        specs_url: opts.specs_url.clone(),
        remote_config_value_source_url: None,
        dynamic_values: None,
        preserve_dcs_session_update_mode: None,
        specs_adapter: None,
        specs_sync_interval_ms: opts.specs_sync_interval_ms,
        init_timeout_ms: opts.init_timeout_ms,
        data_store: opts
            .data_store
            .and_then(|store| match store.extract::<DataStoreBasePy>(py) {
                Ok(store_unwrapped) => {
                    let store_actual = Arc::new(store_unwrapped) as Arc<dyn DataStoreTrait>;
                    Some(store_actual)
                }
                Err(_) => {
                    log_w!(TAG, "Failed to convert data store");
                    None
                }
            }),
        data_store_key_schema_version: opts
            .data_store_key_schema_version
            .map(|v| v.as_str().into()),
        log_event_url: opts.log_event_url.clone(),
        disable_all_logging: opts.disable_all_logging,
        disable_remote_telemetry: opts.disable_remote_telemetry,
        event_logging_adapter: opts.event_logging_adapter.and_then(|adapter| {
            match adapter.extract::<EventLoggingAdapterBasePy>(py) {
                Ok(adapter) => {
                    Some(Arc::new(adapter) as Arc<dyn statsig_rust::EventLoggingAdapter>)
                }
                Err(_) => {
                    log_w!(TAG, "Failed to convert event logging adapter");
                    None
                }
            }
        }),
        event_logging_flush_interval_ms: None,
        event_logging_max_queue_size: opts.event_logging_max_queue_size,
        event_logging_max_pending_batch_queue_size: opts.event_logging_max_pending_batch_queue_size,
        lazy_load_id_lists: opts.lazy_load_id_lists,
        id_lists_to_load_on_init: opts.id_lists_to_load_on_init,
        enable_id_list_elias_fano: opts.enable_id_list_elias_fano,
        id_list_init_build_concurrency: opts
            .id_list_init_build_concurrency
            .and_then(|value| value.extract::<i32>(py).ok()),
        enable_id_list_access_metrics: opts.enable_id_list_access_metrics,
        enable_dcs_deltas: opts.enable_dcs_deltas,
        enable_lazy_load_dc_to_lazy_load: opts.enable_lazy_load_dc_to_lazy_load,
        id_lists_url: opts.id_lists_url.clone(),
        shared_id_lists_dir: opts.shared_id_lists_dir.clone(),
        download_id_list_file_api: opts.download_id_list_file_api.clone(),
        id_lists_sync_interval_ms: opts.id_lists_sync_interval_ms,
        fallback_to_statsig_api: opts.fallback_to_statsig_api,
        environment: opts.environment.clone(),
        service_name: opts.service_name.clone(),
        sdk_instance_id: opts.sdk_instance_id.clone(),
        sdk_runtime_thread_count: opts.sdk_runtime_thread_count,
        runtime_thread_start_callback,
        id_lists_adapter: None,
        override_adapter: None,
        output_log_level: opts
            .output_log_level
            .as_ref()
            .map(|level| LogLevel::from(level.as_str())),
        observability_client: ob_client_weak,
        wait_for_user_agent_init: opts.wait_for_user_agent_init,
        wait_for_country_lookup_init: opts.wait_for_country_lookup_init,
        global_custom_fields,
        disable_network: opts.disable_network,
        log_event_connection_reuse: opts.log_event_connection_reuse,
        prefer_http2: opts.prefer_http2,
        state_read_primary_attempts: opts.state_read_primary_attempts,
        disable_country_lookup: opts.disable_country_lookup,
        persistent_storage: opts.persistent_storage.as_ref().map(|s| {
            Arc::new(StatsigPersistentStorageOverrideAdapter::new(
                s.extract(py).unwrap_or_default(),
            )) as Arc<dyn PersistentStorage>
        }),
        config_compression_mode: opts
            .config_compression_mode
            .as_ref()
            .map(|mode| ConfigCompressionMode::from(mode.as_str())),
        proxy_config: opts.proxy_config.and_then(|py_val| {
            match py_val.extract::<ProxyConfigPy>(py) {
                Ok(cfg) => Some(ProxyConfig {
                    proxy_host: cfg.proxy_host,
                    proxy_port: cfg.proxy_port,
                    proxy_auth: cfg.proxy_auth,
                    proxy_protocol: cfg.proxy_protocol,
                    ca_cert_path: cfg.ca_cert_path,
                }),
                Err(_) => {
                    log_w!(TAG, "Failed to convert proxy config");
                    None
                }
            }
        }),
        spec_adapters_config: opts.spec_adapter_configs.and_then(|configs| {
            match configs.extract::<Vec<SpecAdapterConfigPy>>(py) {
                Ok(configs) => Some(configs.into_iter().map(|config| config.into()).collect()),
                Err(_) => None,
            }
        }),
        output_logger_provider: opts.output_logger_provider.as_ref().map(|provider| {
            Arc::new(
                provider
                    .extract::<OutputLoggerProviderBasePy>(py)
                    .unwrap_or_default(),
            ) as Arc<dyn OutputLogProvider>
        }),
        console_capture_options: None,
        use_third_party_ua_parser: opts.use_third_party_ua_parser,
        disable_disk_access: opts.disable_disk_access,
        experimental_flags: opts.experimental_flags,
    }
}

type ExtractObsClientResult = (
    Option<Weak<dyn ObservabilityClient>>,
    Option<Arc<dyn ObservabilityClient>>,
);

fn extract_observability_client(
    py: Python,
    ob_client: &Option<Py<ObservabilityClientBasePy>>,
) -> ExtractObsClientResult {
    let extracted = match ob_client {
        Some(ob_client) => ob_client.extract::<ObservabilityClientBasePy>(py),
        None => return (None, None),
    };

    let ob_client_strong: Option<Arc<dyn ObservabilityClient>>;
    let ob_client_weak: Option<Weak<dyn ObservabilityClient>>;

    match extracted {
        Ok(ob_client) => {
            let ob_client_arc: Arc<dyn ObservabilityClient> = Arc::new(ob_client);
            ob_client_weak = Some(Arc::downgrade(&ob_client_arc));
            ob_client_strong = Some(ob_client_arc);
        }
        Err(_) => return (None, None),
    }

    (ob_client_weak, ob_client_strong)
}

#[cfg(test)]
#[path = "statsig_options_py/tests.rs"]
mod tests;
