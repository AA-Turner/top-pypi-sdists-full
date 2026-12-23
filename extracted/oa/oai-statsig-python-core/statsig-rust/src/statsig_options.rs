use serde::ser::SerializeStruct;
use serde::{Serialize, Serializer};

use crate::console_capture::console_capture_options::ConsoleCaptureOptions;
use crate::data_store_interface::{DataStoreKeyVersion, DataStoreTrait};
use crate::evaluation::dynamic_value::DynamicValue;
use crate::event_logging::event_logger;
use crate::event_logging_adapter::EventLoggingAdapter;
use crate::id_lists_adapter::IdListsAdapter;
use crate::networking::proxy_config::ProxyConfig;
use crate::output_logger::{LogLevel, OutputLogProvider};
use crate::persistent_storage::persistent_storage_trait::PersistentStorage;
use crate::{
    ConfigCompressionMode, ObservabilityClient, OverrideAdapter, SpecAdapterConfig, SpecsAdapter,
    log_d, log_w, serialize_if_not_none,
};
use std::collections::{HashMap, HashSet};
use std::fmt;
use std::sync::{Arc, Weak};

pub const DEFAULT_INIT_TIMEOUT_MS: u64 = 3000;
pub const DEFAULT_SDK_RUNTIME_THREAD_COUNT: usize = 5;
pub const SDK_RUNTIME_THREAD_COUNT_ENV_VAR: &str = "STATSIG_SDK_RUNTIME_THREAD_COUNT";
const MIN_SYNC_INTERVAL: u32 = 1000;
const TEST_ENV_FLAG: &str = "STATSIG_RUNNING_TESTS";

/// A callback invoked once on each worker thread created by the Statsig-owned Tokio runtime.
pub type RuntimeThreadStartCallback = Arc<dyn Fn() + Send + Sync>;

/// Limits per specs response. An invalid value restores both defaults.
#[derive(Clone, Copy, Debug, Default, Serialize)]
pub struct DynamicValuesOptions {
    /// Concurrent downloads, from 1 to 16. Defaults to 8.
    pub download_concurrency: Option<usize>,
    /// Eager hydration timeout, from 1 to 60_000 ms. Defaults to 30_000 ms.
    /// An earlier initialization deadline still applies.
    pub hydration_timeout_ms: Option<u64>,
}

#[derive(Clone, Default)]
pub struct StatsigOptions {
    pub data_store: Option<Arc<dyn DataStoreTrait>>, // External DataStore
    pub data_store_key_schema_version: Option<DataStoreKeyVersion>,

    pub disable_all_logging: Option<bool>,
    /// Suppress Statsig-side diagnostics and SDK exception uploads for this instance.
    /// Defaults to false. Local ObservabilityClient callbacks and output logging stay active.
    /// Configure before creating the SDK or an adapter; recreate it to change this setting.
    pub disable_remote_telemetry: Option<bool>,
    pub disable_country_lookup: Option<bool>,
    pub disable_network: Option<bool>, // Disable all out-going network including get configs, log_events...
    /// Explicit `true` pools built-in HTTP event uploads and eligible config polls with
    /// custom CA or proxy settings by Tokio runtime and transport configuration.
    /// `false` disables reuse for uploads and ordinary polls. Unset preserves legacy
    /// URL-based reuse. Recreate the instance to change this setting.
    pub log_event_connection_reuse: Option<bool>,
    /// Prefer HTTP/2 for shared HTTP requests while permitting HTTP/1.1. Disabled by default.
    /// Set true to opt in; otherwise retain the existing transport, including HTTPS ALPN negotiation.
    pub prefer_http2: Option<bool>,

    /// Defers ID-list bodies until evaluation, except names in `id_lists_to_load_on_init`.
    /// Cold evaluations wait up to 120 ms for local list loads. Set
    /// STATSIG_LAZY_ID_LIST_LOAD_TIMEOUT_MS before SDK construction to override
    /// this budget with 1..=4294967295 milliseconds; missing/invalid values use 120.
    /// The environment variable does not enable lazy loading or affect remote membership.
    pub lazy_load_id_lists: Option<bool>,
    /// Exact ID-list names to load during initialization when lazy loading is enabled.
    /// Unset/empty preserves fully lazy loading. Eager mode still loads every list.
    /// Names absent from the manifest are retried on later polls; remote lists remain remote.
    /// Selected lists use normal initialization deadlines, retries and background refresh.
    /// Read at construction by the built-in HTTP adapter; recreate the SDK to change it.
    pub id_lists_to_load_on_init: Option<Vec<String>>,
    /// Maximum simultaneous private ID-list index builds during eager initialization.
    /// Accepts 1 through 32. Unset and out-of-range values use one (sequential).
    pub id_list_init_build_concurrency: Option<i32>,
    /// ID lists use Elias–Fano by default and request snapshots from a
    /// compatible `download_id_list_file_api`. Set to false for raw downloads and hash storage.
    pub enable_id_list_elias_fano: Option<bool>,
    /// Opt in to ID-list telemetry when the remote metrics gate is enabled.
    pub enable_id_list_access_metrics: Option<bool>,
    pub enable_dcs_deltas: Option<bool>,
    /// Opts this instance into per-config lazy loading. Only the exact wire policy
    /// `loadMode: "lazy"` on a dynamic config is eligible. Unset/false keeps eager
    /// loading and overrides any remote lazy policy. Read at construction; recreate
    /// the SDK with false to roll back. No environment variable enables this option.
    /// Only remote-backed configs explicitly marked lazy are deferred. Hydrated
    /// inline/mmap artifacts remain ready; verified cached values are reused on demand.
    pub enable_lazy_load_dc_to_lazy_load: Option<bool>,
    pub environment: Option<String>,
    pub config_compression_mode: Option<ConfigCompressionMode>,

    pub event_logging_adapter: Option<Arc<dyn EventLoggingAdapter>>,

    #[deprecated]
    pub event_logging_flush_interval_ms: Option<u32>,
    pub event_logging_max_pending_batch_queue_size: Option<u32>,
    pub event_logging_max_queue_size: Option<u32>,

    /// Opts state reads into one CDN fallback after the primary budget: two attempts for
    /// foreground specs/manifests, four for background specs, and three for ID-list files.
    /// Body-read failures in specs get at most two attempts. Retries wait 200/400/800 ms
    /// plus 0..100 ms jitter. Background fallback occurs on failed refreshes 5, 10, 15,
    /// independently for specs, manifests, and files. Terminal errors never fall back.
    /// Primary success resets the streak; fallback success does not. Terminal errors never
    /// fall back. File fallback uses only the captured trusted HTTPS CDN and rejects redirects.
    pub fallback_to_statsig_api: Option<bool>,
    /// Total primary attempts for each built-in HTTP specs, ID-list manifest, or file/range read.
    /// Values 1..=4294967295 override all primary budgets; 1 disables primary retries.
    /// Unset or out-of-range values retain defaults: foreground specs/manifests 2,
    /// background specs 4 (body-read failures at most 2), files 2.
    /// Retries wait exponentially from 200 ms plus 0..100 ms jitter. Success, terminal errors,
    /// shutdown, or the existing initialization deadline may stop earlier. Fallback remains
    /// one eligible attempt; hydration and event-write retry budgets are unchanged.
    pub state_read_primary_attempts: Option<i64>,
    pub global_custom_fields: Option<HashMap<String, DynamicValue>>,

    pub id_lists_adapter: Option<Arc<dyn IdListsAdapter>>,
    pub id_lists_sync_interval_ms: Option<u32>,
    pub id_lists_url: Option<String>,
    /// Eager and lazy workers share immutable bases here. Each fetches its own manifest and deltas.
    /// Unset keeps process-private ID lists. A custom `id_lists_adapter` takes precedence.
    pub shared_id_lists_dir: Option<String>,
    /// Preferred base URL for individual ID-list files; preserves the manifest's path and query.
    /// Set `fallback_to_statsig_api` to true to allow retryable failures to use the original URL
    /// when it belongs to the trusted HTTPS OpenAI CDN origin.
    pub download_id_list_file_api: Option<String>,

    /// Total initialization deadline, including config specs, ID lists, retries, backoff,
    /// hydration, and fallback. Unset leaves initialization without a total deadline. Explicit zero
    /// preserves immediate-timeout behavior; it does not mean unlimited initialization.
    pub init_timeout_ms: Option<u64>,
    pub log_event_url: Option<String>,
    pub observability_client: Option<Weak<dyn ObservabilityClient>>,
    pub output_log_level: Option<LogLevel>,
    pub output_logger_provider: Option<Arc<dyn OutputLogProvider>>,
    pub override_adapter: Option<Arc<dyn OverrideAdapter>>,
    pub persistent_storage: Option<Arc<dyn PersistentStorage>>,
    pub service_name: Option<String>,
    pub sdk_instance_id: Option<String>,
    pub sdk_runtime_thread_count: Option<usize>,
    /// Configuring this callback opts out of reusing a caller's current Tokio runtime because
    /// Tokio thread-start hooks can only be installed while building a runtime. The callback must
    /// be configured on the instance that first creates the process-global Statsig runtime; an
    /// existing runtime cannot be retrofitted with it.
    pub runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,

    pub spec_adapters_config: Option<Vec<SpecAdapterConfig>>, // Specs to customized spec adapter, order matters, reflecting priority of trying
    pub specs_adapter: Option<Arc<dyn SpecsAdapter>>,
    pub specs_sync_interval_ms: Option<u32>,
    pub specs_url: Option<String>,
    /// Trusted origin used to resolve relative blob-backed dynamic config value paths.
    /// Defaults to the URL used to download config specs.
    pub remote_config_value_source_url: Option<String>,
    /// Limits for eager remote-value hydration. Recreate the SDK to change them.
    pub dynamic_values: Option<DynamicValuesOptions>,
    /// Keeps session update metadata in parsed specs for callers that build
    /// live overlays from one pinned SDK snapshot.
    #[doc(hidden)]
    pub preserve_dcs_session_update_mode: Option<bool>,

    pub wait_for_country_lookup_init: Option<bool>,
    pub wait_for_user_agent_init: Option<bool>,

    pub proxy_config: Option<ProxyConfig>,

    pub console_capture_options: Option<ConsoleCaptureOptions>,

    pub use_third_party_ua_parser: Option<bool>,
    pub disable_disk_access: Option<bool>,

    pub experimental_flags: Option<HashSet<String>>,
}

/// Internal configuration for the lightweight snapshot-evaluation constructor.
///
/// This stays separate from StatsigOptions so specialized behavior does not change the public,
/// exhaustively constructible SDK options struct.
#[derive(Clone, Default)]
pub(crate) struct SnapshotEvaluationSessionInitOptions {
    pub(crate) preserve_dcs_session_update_mode: bool,
    pub(crate) precompute_gcir_evaluation_plan: bool,
    pub(crate) config_only_mode: bool,
    pub(crate) interned_mmap_sdk_key: Option<String>,
}

impl StatsigOptions {
    /// Local disable wins over every remotely supplied dynamic-config policy.
    pub fn lazy_dynamic_configs_enabled(&self) -> bool {
        self.enable_lazy_load_dc_to_lazy_load == Some(true)
    }

    pub(crate) fn variable_width_id_lists(&self) -> bool {
        self.experimental_flags
            .as_ref()
            .is_some_and(|flags| flags.contains("variable_width_id_lists"))
    }

    pub(crate) fn state_read_429_retry_enabled(&self) -> bool {
        self.experimental_flags
            .as_ref()
            .is_some_and(|flags| flags.contains("state_read_429_retry"))
    }

    /// Suppress this client's SDK diagnostic output, including console and SDK exception
    /// reporting. Default is false. Configure before constructing any adapter with these
    /// options. Caller logging is not intercepted, but exported SDK logging helpers invoked
    /// inside callbacks inherit suppression; see the output-safety guide before broader adoption.
    /// This named API also prevents adoption from silently succeeding on an older SDK.
    #[must_use]
    pub fn suppress_diagnostic_output(mut self, enabled: bool) -> Self {
        crate::output_policy::OutputPolicy::configure(&mut self, enabled);
        self
    }

    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    // The builder method for more complex initialization
    #[must_use]
    pub fn builder() -> StatsigOptionsBuilder {
        StatsigOptionsBuilder::default()
    }

    pub(crate) fn get_sdk_instance_id<'a>(&'a self, sdk_key: &'a str) -> &'a str {
        self.sdk_instance_id.as_deref().unwrap_or(sdk_key)
    }

    pub(crate) fn active_observability_client(&self) -> Option<Arc<dyn ObservabilityClient>> {
        let client = self.observability_client.as_ref()?;
        if crate::output_policy::OutputPolicy::from_options(Some(self)).is_silent() {
            return None;
        }
        client.upgrade()
    }
}

#[derive(Default)]
pub struct StatsigOptionsBuilder {
    inner: StatsigOptions,
}

impl StatsigOptionsBuilder {
    /// See [`StatsigOptions::suppress_diagnostic_output`].
    #[must_use]
    pub fn suppress_diagnostic_output(mut self, enabled: bool) -> Self {
        self.inner = self.inner.suppress_diagnostic_output(enabled);
        self
    }

    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    // Specs

    #[must_use]
    pub fn enable_lazy_load_dc_to_lazy_load(mut self, enabled: Option<bool>) -> Self {
        self.inner.enable_lazy_load_dc_to_lazy_load = enabled;
        self
    }

    #[must_use]
    pub fn specs_url(mut self, specs_url: Option<String>) -> Self {
        self.inner.specs_url = specs_url;
        self
    }

    #[must_use]
    pub fn dynamic_values(mut self, options: Option<DynamicValuesOptions>) -> Self {
        self.inner.dynamic_values = options;
        self
    }

    #[must_use]
    pub fn remote_config_value_source_url(
        mut self,
        remote_config_value_source_url: Option<String>,
    ) -> Self {
        self.inner.remote_config_value_source_url = remote_config_value_source_url;
        self
    }

    #[doc(hidden)]
    #[must_use]
    pub fn preserve_dcs_session_update_mode(
        mut self,
        preserve_dcs_session_update_mode: Option<bool>,
    ) -> Self {
        self.inner.preserve_dcs_session_update_mode = preserve_dcs_session_update_mode;
        self
    }

    #[must_use]
    pub fn specs_adapter(mut self, specs_adapter: Option<Arc<dyn SpecsAdapter>>) -> Self {
        self.inner.specs_adapter = specs_adapter;
        self
    }

    #[must_use]
    pub fn specs_sync_interval_ms(mut self, specs_sync_interval_ms: Option<u32>) -> Self {
        self.inner.specs_sync_interval_ms = specs_sync_interval_ms;
        self
    }

    #[must_use]
    pub fn spec_adapters_config(
        mut self,
        spec_adapters_config: Option<Vec<SpecAdapterConfig>>,
    ) -> Self {
        self.inner.spec_adapters_config = spec_adapters_config;
        self
    }

    // Event Logging

    #[must_use]
    pub fn log_event_url(mut self, log_event_url: Option<String>) -> Self {
        self.inner.log_event_url = log_event_url;
        self
    }

    #[must_use]
    pub fn disable_all_logging(mut self, disable_all_logging: Option<bool>) -> Self {
        self.inner.disable_all_logging = disable_all_logging;
        self
    }

    /// See [`StatsigOptions::disable_remote_telemetry`].
    #[must_use]
    pub fn disable_remote_telemetry(mut self, disabled: Option<bool>) -> Self {
        self.inner.disable_remote_telemetry = disabled;
        self
    }

    #[must_use]
    pub fn event_logging_adapter(
        mut self,
        event_logging_adapter: Option<Arc<dyn EventLoggingAdapter>>,
    ) -> Self {
        self.inner.event_logging_adapter = event_logging_adapter;
        self
    }

    #[must_use]
    #[deprecated(
        note = "This field is deprecated in favor of smart log event. It is no longer consumed and can be removed safely."
    )]
    #[allow(deprecated)]
    pub fn event_logging_flush_interval_ms(
        mut self,
        event_logging_flush_interval_ms: Option<u32>,
    ) -> Self {
        self.inner.event_logging_flush_interval_ms = event_logging_flush_interval_ms;
        self
    }

    #[must_use]
    pub fn event_logging_max_queue_size(
        mut self,
        event_logging_max_queue_size: Option<u32>,
    ) -> Self {
        self.inner.event_logging_max_queue_size = event_logging_max_queue_size;
        self
    }

    #[must_use]
    pub fn event_logging_max_pending_batch_queue_size(
        mut self,
        event_logging_max_pending_batch_queue_size: Option<u32>,
    ) -> Self {
        self.inner.event_logging_max_pending_batch_queue_size =
            event_logging_max_pending_batch_queue_size;
        self
    }

    // ID Lists

    #[must_use]
    pub fn lazy_load_id_lists(mut self, lazy_load_id_lists: Option<bool>) -> Self {
        self.inner.lazy_load_id_lists = lazy_load_id_lists;
        self
    }

    #[must_use]
    pub fn id_lists_to_load_on_init(mut self, names: Option<Vec<String>>) -> Self {
        self.inner.id_lists_to_load_on_init = names;
        self
    }

    #[must_use]
    pub fn id_list_init_build_concurrency(mut self, concurrency: Option<i32>) -> Self {
        self.inner.id_list_init_build_concurrency = concurrency;
        self
    }

    #[must_use]
    pub fn enable_id_list_elias_fano(mut self, enable_id_list_elias_fano: Option<bool>) -> Self {
        self.inner.enable_id_list_elias_fano = enable_id_list_elias_fano;
        self
    }
    #[must_use]
    pub fn enable_id_list_access_metrics(
        mut self,
        enable_id_list_access_metrics: Option<bool>,
    ) -> Self {
        self.inner.enable_id_list_access_metrics = enable_id_list_access_metrics;
        self
    }

    #[must_use]
    pub fn enable_dcs_deltas(mut self, enable_dcs_deltas: Option<bool>) -> Self {
        self.inner.enable_dcs_deltas = enable_dcs_deltas;
        self
    }

    #[must_use]
    pub fn id_lists_url(mut self, id_lists_url: Option<String>) -> Self {
        self.inner.id_lists_url = id_lists_url;
        self
    }

    #[must_use]
    pub fn shared_id_lists_dir(mut self, shared_id_lists_dir: Option<String>) -> Self {
        self.inner.shared_id_lists_dir = shared_id_lists_dir;
        self
    }

    #[must_use]
    pub fn id_lists_adapter(mut self, id_lists_adapter: Option<Arc<dyn IdListsAdapter>>) -> Self {
        self.inner.id_lists_adapter = id_lists_adapter;
        self
    }

    #[must_use]
    pub fn id_lists_sync_interval_ms(mut self, id_lists_sync_interval_ms: Option<u32>) -> Self {
        self.inner.id_lists_sync_interval_ms = id_lists_sync_interval_ms;
        self
    }

    #[must_use]
    pub fn download_id_list_file_api(mut self, download_id_list_file_api: Option<String>) -> Self {
        self.inner.download_id_list_file_api = download_id_list_file_api;
        self
    }

    // Other

    #[must_use]
    pub fn proxy_config(mut self, proxy_config: Option<ProxyConfig>) -> Self {
        self.inner.proxy_config = proxy_config;
        self
    }

    #[must_use]
    pub fn environment(mut self, environment: Option<String>) -> Self {
        self.inner.environment = environment;
        self
    }

    #[must_use]
    #[deprecated(
        note = "This field is deprecated and will be removed in a future release. It is no longer consumed and can be removed safely."
    )]
    pub fn config_compression_mode(
        mut self,
        config_compression_mode: Option<ConfigCompressionMode>,
    ) -> Self {
        self.inner.config_compression_mode = config_compression_mode;
        self
    }

    #[must_use]
    pub fn output_log_level(mut self, output_log_level: Option<u32>) -> Self {
        if let Some(level) = output_log_level {
            self.inner.output_log_level = Some(LogLevel::from(level));
        }
        self
    }

    #[must_use]
    pub fn output_logger_provider(
        mut self,
        output_logger_provider: Option<Arc<dyn OutputLogProvider>>,
    ) -> Self {
        self.inner.output_logger_provider = output_logger_provider;
        self
    }

    #[must_use]
    pub fn wait_for_country_lookup_init(
        mut self,
        wait_for_country_lookup_init: Option<bool>,
    ) -> Self {
        self.inner.wait_for_country_lookup_init = wait_for_country_lookup_init;
        self
    }

    #[must_use]
    pub fn wait_for_user_agent_init(mut self, wait_for_user_agent_init: Option<bool>) -> Self {
        self.inner.wait_for_user_agent_init = wait_for_user_agent_init;
        self
    }

    #[must_use]
    pub fn disable_country_lookup(mut self, disable_country_lookup: Option<bool>) -> Self {
        self.inner.disable_country_lookup = disable_country_lookup;
        self
    }

    #[must_use]
    pub fn service_name(mut self, service_name: Option<String>) -> Self {
        self.inner.service_name = service_name;
        self
    }

    #[must_use]
    pub fn sdk_instance_id(mut self, sdk_instance_id: Option<String>) -> Self {
        self.inner.sdk_instance_id = sdk_instance_id;
        self
    }

    #[must_use]
    pub fn sdk_runtime_thread_count(mut self, sdk_runtime_thread_count: Option<usize>) -> Self {
        self.inner.sdk_runtime_thread_count = sdk_runtime_thread_count;
        self
    }

    #[must_use]
    /// Sets a callback that runs once on each Statsig-owned Tokio worker thread.
    ///
    /// See [`StatsigOptions::runtime_thread_start_callback`] for the runtime-ownership implications.
    pub fn runtime_thread_start_callback(
        mut self,
        runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
    ) -> Self {
        self.inner.runtime_thread_start_callback = runtime_thread_start_callback;
        self
    }

    #[must_use]
    pub fn fallback_to_statsig_api(mut self, fallback_to_statsig_api: Option<bool>) -> Self {
        self.inner.fallback_to_statsig_api = fallback_to_statsig_api;
        self
    }

    #[must_use]
    /// See [`StatsigOptions::state_read_primary_attempts`].
    pub fn state_read_primary_attempts(mut self, attempts: Option<i64>) -> Self {
        self.inner.state_read_primary_attempts = attempts;
        self
    }

    #[must_use]
    pub fn global_custom_fields(
        mut self,
        global_custom_fields: Option<HashMap<String, DynamicValue>>,
    ) -> Self {
        self.inner.global_custom_fields = global_custom_fields;
        self
    }

    pub fn disable_network(mut self, disable_network: Option<bool>) -> Self {
        self.inner.disable_network = disable_network;
        self
    }

    #[must_use]
    pub fn log_event_connection_reuse(mut self, log_event_connection_reuse: Option<bool>) -> Self {
        self.inner.log_event_connection_reuse = log_event_connection_reuse;
        self
    }

    #[must_use]
    pub fn prefer_http2(mut self, prefer_http2: Option<bool>) -> Self {
        self.inner.prefer_http2 = prefer_http2;
        self
    }

    #[must_use]
    pub fn use_third_party_ua_parser(mut self, use_third_party_ua_parser: Option<bool>) -> Self {
        self.inner.use_third_party_ua_parser = use_third_party_ua_parser;
        self
    }

    #[must_use]
    pub fn init_timeout_ms(mut self, init_timeout_ms: Option<u64>) -> Self {
        self.inner.init_timeout_ms = init_timeout_ms;
        self
    }

    #[must_use]
    pub fn experimental_flags(mut self, experimental_flags: Option<HashSet<String>>) -> Self {
        self.inner.experimental_flags = experimental_flags;
        self
    }

    #[must_use]
    pub fn build(self) -> StatsigOptions {
        self.inner
    }

    // interface related options

    #[must_use]
    pub fn persistent_storage(
        mut self,
        persistent_storage: Option<Arc<dyn PersistentStorage>>,
    ) -> Self {
        self.inner.persistent_storage = persistent_storage;
        self
    }

    #[must_use]
    pub fn observability_client(mut self, client: Option<Weak<dyn ObservabilityClient>>) -> Self {
        self.inner.observability_client = client;
        self
    }

    #[must_use]
    pub fn data_store(mut self, data_store: Option<Arc<dyn DataStoreTrait>>) -> Self {
        self.inner.data_store = data_store;
        self
    }
}

impl Serialize for StatsigOptions {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let mut state = serializer.serialize_struct("StatsigOptions", 27)?;
        serialize_if_not_none!(
            state,
            "enable_lazy_load_dc_to_lazy_load",
            &self.enable_lazy_load_dc_to_lazy_load
        );
        serialize_if_not_none!(state, "spec_url", &self.specs_url);
        serialize_if_not_none!(
            state,
            "remote_config_value_source_url",
            &self.remote_config_value_source_url
        );
        serialize_if_not_none!(
            state,
            "preserve_dcs_session_update_mode",
            &self.preserve_dcs_session_update_mode
        );
        serialize_if_not_none!(
            state,
            "spec_adapter",
            &get_display_name(&self.specs_adapter)
        );
        serialize_if_not_none!(state, "spec_adapter_configs", &self.spec_adapters_config);
        serialize_if_not_none!(
            state,
            "specs_sync_interval_ms",
            &self.specs_sync_interval_ms
        );
        serialize_if_not_none!(state, "dynamic_values", &self.dynamic_values);
        serialize_if_not_none!(state, "init_timeout_ms", &self.init_timeout_ms);
        serialize_if_not_none!(
            state,
            "state_read_primary_attempts",
            &self.state_read_primary_attempts
        );

        serialize_if_not_none!(state, "data_store", &get_if_set(&self.data_store));

        serialize_if_not_none!(state, "log_event_url", &self.log_event_url);
        serialize_if_not_none!(state, "disable_all_logging", &self.disable_all_logging);
        serialize_if_not_none!(
            state,
            "disable_remote_telemetry",
            &self.disable_remote_telemetry
        );
        serialize_if_not_none!(state, "disable_network", &self.disable_network);

        serialize_if_not_none!(state, "id_lists_url", &self.id_lists_url);
        serialize_if_not_none!(state, "shared_id_lists_dir", &self.shared_id_lists_dir);
        serialize_if_not_none!(
            state,
            "download_id_list_file_api",
            &self.download_id_list_file_api
        );
        serialize_if_not_none!(
            state,
            "id_list_init_build_concurrency",
            &self.id_list_init_build_concurrency
        );
        serialize_if_not_none!(state, "lazy_load_id_lists", &self.lazy_load_id_lists);
        serialize_if_not_none!(
            state,
            "id_lists_to_load_on_init",
            &self.id_lists_to_load_on_init
        );
        serialize_if_not_none!(
            state,
            "enable_id_list_elias_fano",
            &self.enable_id_list_elias_fano
        );
        serialize_if_not_none!(
            state,
            "enable_id_list_access_metrics",
            &self.enable_id_list_access_metrics
        );
        serialize_if_not_none!(state, "enable_dcs_deltas", &self.enable_dcs_deltas);
        serialize_if_not_none!(
            state,
            "wait_for_user_agent_init",
            &self.wait_for_user_agent_init
        );
        serialize_if_not_none!(
            state,
            "wait_for_country_lookup_init",
            &self.wait_for_country_lookup_init
        );
        serialize_if_not_none!(
            state,
            "id_lists_sync_interval",
            &self.id_lists_sync_interval_ms
        );
        serialize_if_not_none!(state, "environment", &self.environment);
        serialize_if_not_none!(
            state,
            "id_list_adapter",
            &get_display_name(&self.id_lists_adapter)
        );
        serialize_if_not_none!(
            state,
            "fallback_to_statsig_api",
            &self.fallback_to_statsig_api
        );
        serialize_if_not_none!(
            state,
            "override_adapter",
            &get_if_set(&self.override_adapter)
        );
        serialize_if_not_none!(state, "service_name", &self.service_name);
        serialize_if_not_none!(state, "sdk_instance_id", &get_if_set(&self.sdk_instance_id));
        serialize_if_not_none!(
            state,
            "sdk_runtime_thread_count",
            &self.sdk_runtime_thread_count
        );
        serialize_if_not_none!(
            state,
            "runtime_thread_start_callback",
            &get_if_set(&self.runtime_thread_start_callback)
        );
        serialize_if_not_none!(state, "global_custom_fields", &self.global_custom_fields);
        serialize_if_not_none!(state, "experimental_flags", &self.experimental_flags);
        serialize_if_not_none!(state, "prefer_http2", &self.prefer_http2);

        state.end()
    }
}

fn get_if_set<T>(s: &Option<T>) -> Option<&str> {
    s.as_ref().map(|_| "set")
}

fn get_display_name<T: fmt::Debug>(s: &Option<T>) -> Option<String> {
    s.as_ref().map(|st| format!("{st:?}"))
}

//-------------------------------Validator---------------------------------

const TAG: &str = "StatsigOptionValidator";
impl StatsigOptions {
    pub fn validate_and_fix(self: Arc<Self>) -> Arc<Self> {
        let _output_scope = crate::output_policy::OutputPolicy::from_options(Some(&self)).enter();
        if std::env::var(TEST_ENV_FLAG).is_ok() {
            log_d!(
                TAG,
                "Skipping StatsigOptions validation in testing environment"
            );
            return self;
        }

        let mut opts_clone: Arc<StatsigOptions> = self.clone();
        let mut_ref = Arc::make_mut(&mut opts_clone);

        if is_sync_interval_invalid(&self.specs_sync_interval_ms) {
            log_w!(
                TAG,
                "Invalid 'specs_sync_interval_ms', value must be greater than {}, received {:?}",
                MIN_SYNC_INTERVAL,
                &self.specs_sync_interval_ms
            );
            mut_ref.specs_sync_interval_ms = None;
        }

        if is_sync_interval_invalid(&self.id_lists_sync_interval_ms) {
            log_w!(
                TAG,
                "Invalid 'id_lists_sync_interval_ms', value must be greater than {}, received {:?}",
                MIN_SYNC_INTERVAL,
                &self.id_lists_sync_interval_ms
            );
            mut_ref.id_lists_sync_interval_ms = None;
        }

        if bounds_check_logging_batch_size(&self.event_logging_max_queue_size) {
            log_w!(
                TAG,
                "Invalid 'event_logging_max_queue_size', value cannot be lower than {} or greater than {}, received {:?}",
                event_logger::MIN_BATCH_SIZE,
                event_logger::MAX_BATCH_SIZE,
                &self.event_logging_max_queue_size
            );
            mut_ref.event_logging_max_queue_size = None;
        }

        if bounds_check_loggging_pending_queue_size(
            &self.event_logging_max_pending_batch_queue_size,
        ) {
            log_w!(
                TAG,
                "Invalid 'event_logging_max_pending_batch_queue_size', value cannot be lower than {}, received {:?}",
                event_logger::MIN_PENDING_BATCH_COUNT,
                &self.event_logging_max_pending_batch_queue_size
            );
            mut_ref.event_logging_max_pending_batch_queue_size = None;
        }

        if should_fix_null_url(&self.specs_url) {
            log_d!(TAG, "Setting specs_url to be default url");
            mut_ref.specs_url = None;
        }

        if should_fix_null_url(&self.remote_config_value_source_url) {
            log_d!(TAG, "Setting remote_config_value_source_url to default");
            mut_ref.remote_config_value_source_url = None;
        }

        if should_fix_null_url(&self.id_lists_url) {
            log_d!(TAG, "Setting id_lists_url to be default url");
            mut_ref.id_lists_url = None;
        }

        if should_fix_null_url(&self.download_id_list_file_api) {
            log_d!(TAG, "Setting download_id_list_file_api to be default url");
            mut_ref.download_id_list_file_api = None;
        }

        if should_fix_null_url(&self.log_event_url) {
            log_d!(TAG, "Setting log_event_url to be default url");
            mut_ref.log_event_url = None;
        }

        opts_clone
    }
}

fn is_sync_interval_invalid(interval_ms: &Option<u32>) -> bool {
    if let Some(interval) = interval_ms {
        return *interval < MIN_SYNC_INTERVAL;
    }
    false
}

fn should_fix_null_url(maybe_url: &Option<String>) -> bool {
    if let Some(url) = maybe_url {
        return url.is_empty() || url.eq_ignore_ascii_case("null");
    }

    false
}

fn bounds_check_logging_batch_size(batch_size: &Option<u32>) -> bool {
    if let Some(batch_size) = batch_size {
        return *batch_size < event_logger::MIN_BATCH_SIZE
            || *batch_size > event_logger::MAX_BATCH_SIZE;
    }
    false
}

fn bounds_check_loggging_pending_queue_size(queue_size: &Option<u32>) -> bool {
    if let Some(queue_size) = queue_size {
        return *queue_size < event_logger::MIN_PENDING_BATCH_COUNT;
    }
    false
}
