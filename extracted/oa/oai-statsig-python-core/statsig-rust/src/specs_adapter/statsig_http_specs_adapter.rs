use super::config_spec_background_sync_metrics::{
    ConfigSyncMetrics, ConfigSyncResponseType, log_config_sync_full_fallback_count,
    log_config_sync_overall_latency,
};
use super::remote_config_value_hydrator::RemoteConfigValueHydrator;
#[cfg(test)]
use super::response_format::{SpecsResponseFormat, get_specs_response_format};
use crate::data_store_interface::ENABLE_DCS_ZSTD_DATASTORE_FLAG;
use crate::networking::retry::{PrimaryOutcome, RefreshFailureTracker, RetryPolicy};
use crate::networking::{
    ACCEPT_NO_UPDATE_204, DEFAULT_CDN_SPECS_URL, NetworkClient, NetworkError, RequestArgs,
    ResponseData, api_from_url, config_specs_url,
};
use crate::networking::{HttpMethod, ReadKind};
use crate::observability::ops_stats::{OPS_STATS, OpsStatsForInstance};
use crate::observability::sdk_errors_observer::ErrorBoundaryEvent;
use crate::sdk_diagnostics::diagnostics::ContextType;
use crate::sdk_diagnostics::marker::{ActionType, KeyType, Marker, StepType};
use crate::spec_store::SpecStore;
use crate::specs_adapter::{SpecsAdapter, SpecsUpdate, SpecsUpdateHydration, SpecsUpdateListener};
use crate::statsig_err::StatsigErr;
use crate::statsig_metadata::StatsigMetadata;
use crate::{
    SpecsSource, StatsigOptions, StatsigRuntime, log_d, log_e, log_error_to_statsig_and_console,
};
use async_trait::async_trait;
use chrono::Utc;
use parking_lot::RwLock;
use percent_encoding::percent_encode;
use std::collections::HashMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;
use tokio::sync::Notify;
use tokio::time::sleep;

use super::SpecsInfo;

pub struct NetworkResponse {
    pub data: ResponseData,
    pub loggable_api: String,
    pub requested_deltas: bool,
    pub request_url: String,
}

#[derive(Clone, Copy, PartialEq)]
pub(crate) enum SpecsBody {
    Required,
    Optional,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum SpecsRequestKind {
    Poll(u32),
    Full,
    DeltaOnly,
}

pub const DEFAULT_SYNC_INTERVAL_MS: u32 = 10_000;
const DEFAULT_INIT_REQUEST_TIMEOUT_MS: u64 = 5_000;

#[cfg(all(test, feature = "with_grpc"))]
#[path = "grpc_delta_http.rs"]
mod grpc_delta_http;

#[cfg(test)]
#[path = "__tests__/state_read_retry_tests.rs"]
mod state_read_retry_tests;

#[cfg(all(test, not(feature = "custom_network_provider")))]
#[path = "__tests__/standard_dcs_negotiation_tests.rs"]
mod standard_dcs_negotiation_tests;

#[cfg(test)]
#[path = "__tests__/response_metrics_reuse_tests.rs"]
mod response_metrics_reuse_tests;

#[cfg(test)]
#[path = "__tests__/no_update_204_tests.rs"]
mod no_update_204_tests;

const FOREGROUND_RETRY_POLICY: RetryPolicy = RetryPolicy {
    attempts: 2,
    jitter: true,
};
const BACKGROUND_RETRY_POLICY: RetryPolicy = RetryPolicy {
    attempts: 4,
    ..FOREGROUND_RETRY_POLICY
};

const TAG: &str = stringify!(StatsigHttpSpecsAdapter);
const INITIAL_DELTA_CURSOR_STATE: &str = "initial";
const INCREMENTAL_DELTA_CURSOR_STATE: &str = "incremental";
const DCS_ZSTD_ACCEPT_ENCODING: &str = "statsig-zstd, statsig-br, gzip, deflate, br";

#[derive(Clone)]
enum HttpSpecsListener {
    External(Arc<dyn SpecsUpdateListener>),
    Store(Arc<SpecStore>),
}

impl HttpSpecsListener {
    fn as_listener(&self) -> &dyn SpecsUpdateListener {
        match self {
            Self::External(listener) => listener.as_ref(),
            Self::Store(store) => store.as_ref(),
        }
    }
}

pub struct StatsigHttpSpecsAdapter {
    output_policy: crate::output_policy::OutputPolicy,
    foreground_retry_policy: RetryPolicy,
    background_retry_policy: RetryPolicy,
    listener: RwLock<Option<HttpSpecsListener>>,
    network: Arc<NetworkClient>,
    remote_config_value_hydrator: Arc<RemoteConfigValueHydrator>,
    specs_url: String,
    remote_config_value_source_url: Option<String>,
    fallback_url: Option<String>,
    init_timeout_ms: u64,
    sync_interval_duration: Duration,
    ops_stats: Arc<OpsStatsForInstance>,
    shutdown_notify: Arc<Notify>,
    allow_dcs_deltas: bool,
    accept_no_update_204: bool,
    // Without a zstd-capable datastore, negotiated zstd must be cached as Brotli.
    allow_zstd_passthrough: bool,
    allow_standard_dcs_zstd: bool,
    // Explicit URLs (including all fallback routes) and origins that returned 406 need both hints.
    requires_legacy_proto_hints: AtomicBool,
    use_deltas_next_request: AtomicBool,
    background_sync_failure_count: RefreshFailureTracker,
}

fn is_process_success(result: &Result<(), StatsigErr>) -> bool {
    result.is_ok()
}

// An unavailable delta can also return 204. SFP confirms an unchanged poll
// with x-cache-hit and the revision it actually served.
fn confirms_no_update(data: &ResponseData, requested: &SpecsInfo) -> bool {
    let Some(cursor) = requested.lcut else {
        return false;
    };
    data.header_values("x-cache-hit").eq(["true"])
        && data
            .header_values("x-since-time")
            .map(str::parse::<u64>)
            .eq([Ok(cursor)])
        && requested.checksum.as_ref().is_none_or(|checksum| {
            data.header_values("x-checksum")
                .all(|value| value == checksum)
        })
}

impl StatsigHttpSpecsAdapter {
    pub(crate) fn initialize_spec_store(&self, store: Arc<SpecStore>) {
        self.set_listener(HttpSpecsListener::Store(store));
    }

    fn set_listener(&self, listener: HttpSpecsListener) {
        let _output_scope = self.output_policy.enter();
        match self.listener.try_write_for(Duration::from_secs(5)) {
            Some(mut lock) => *lock = Some(listener),
            None => log_e!(TAG, "Failed to acquire write lock on listener"),
        }
    }

    fn retry_policy(&self, trigger: SpecsSyncTrigger) -> RetryPolicy {
        if trigger == SpecsSyncTrigger::Background {
            self.background_retry_policy
        } else {
            self.foreground_retry_policy
        }
    }

    #[must_use]
    pub fn new(
        sdk_key: &str,
        options: Option<&StatsigOptions>,
        override_url: Option<String>,
    ) -> Self {
        let output_policy = crate::output_policy::OutputPolicy::from_options(options);
        let _output_scope = output_policy.enter();
        let default_options = StatsigOptions::default();
        let options_ref = options.unwrap_or(&default_options);
        let retry_override =
            RetryPolicy::state_read_override(options_ref.state_read_primary_attempts);

        let init_timeout_ms = options_ref
            .init_timeout_ms
            .unwrap_or(DEFAULT_INIT_REQUEST_TIMEOUT_MS);

        let explicit_url = override_url.or_else(|| options_ref.specs_url.clone());
        let requires_legacy_proto_hints = AtomicBool::new(explicit_url.is_some());
        let specs_url = explicit_url.unwrap_or_else(|| DEFAULT_CDN_SPECS_URL.to_owned());

        // only fallback when the spec_url is not the default CDN specs URL
        let fallback_url = if options_ref.fallback_to_statsig_api.unwrap_or(false)
            && specs_url != DEFAULT_CDN_SPECS_URL
        {
            Some(DEFAULT_CDN_SPECS_URL.to_string())
        } else {
            None
        };

        let headers = StatsigMetadata::get_constant_request_headers(
            sdk_key,
            options_ref.service_name.as_deref(),
        );
        let enable_dcs_deltas = options_ref.enable_dcs_deltas.unwrap_or(false);
        let allow_zstd_passthrough = options_ref.data_store.is_none()
            || options_ref
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains(ENABLE_DCS_ZSTD_DATASTORE_FLAG));

        let sdk_instance_id = options_ref.get_sdk_instance_id(sdk_key);
        let ops_stats = OPS_STATS.get_for_instance_with_options(sdk_instance_id, Some(options_ref));
        let network = Arc::new(NetworkClient::new(
            sdk_key,
            Some(headers),
            Some(options_ref),
        ));

        Self {
            output_policy,
            foreground_retry_policy: retry_override.unwrap_or(FOREGROUND_RETRY_POLICY),
            background_retry_policy: retry_override.unwrap_or(BACKGROUND_RETRY_POLICY),
            listener: RwLock::new(None),
            network: network.clone(),
            remote_config_value_hydrator: Arc::new(
                RemoteConfigValueHydrator::new_with_ops_stats(network, ops_stats.clone())
                    .with_options(options_ref),
            ),
            specs_url,
            remote_config_value_source_url: options_ref.remote_config_value_source_url.clone(),
            fallback_url,
            init_timeout_ms,
            sync_interval_duration: Duration::from_millis(u64::from(
                options_ref
                    .specs_sync_interval_ms
                    .unwrap_or(DEFAULT_SYNC_INTERVAL_MS),
            )),
            ops_stats,
            shutdown_notify: Arc::new(Notify::new()),
            allow_dcs_deltas: enable_dcs_deltas,
            accept_no_update_204: matches!(
                std::env::var("STATSIG_ACCEPT_NO_UPDATE_204").as_deref(),
                Ok("true" | "1")
            ),
            allow_zstd_passthrough,
            allow_standard_dcs_zstd: options_ref
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("enable_dcs_standard_zstd")),
            requires_legacy_proto_hints,
            use_deltas_next_request: AtomicBool::new(enable_dcs_deltas),
            background_sync_failure_count: RefreshFailureTracker::default(),
        }
    }

    pub fn force_shutdown(&self) {
        let _output_scope = self.output_policy.enter();
        self.network.shutdown();
        self.shutdown_notify.notify_one();
    }

    pub async fn fetch_specs_from_network(
        &self,
        current_specs_info: SpecsInfo,
        trigger: SpecsSyncTrigger,
    ) -> Result<NetworkResponse, NetworkError> {
        self.fetch_specs(current_specs_info, trigger, SpecsBody::Required)
            .await
    }

    pub(crate) async fn fetch_specs(
        &self,
        current_specs_info: SpecsInfo,
        trigger: SpecsSyncTrigger,
        body: SpecsBody,
    ) -> Result<NetworkResponse, NetworkError> {
        self.output_policy
            .scope(async {
                self.network
                    .retry_executor(self.retry_policy(trigger))
                    .run(
                        |_, index| {
                            let current_specs_info = &current_specs_info;
                            async move {
                                self.fetch_specs_once(
                                    current_specs_info,
                                    trigger,
                                    body,
                                    true,
                                    false,
                                    index,
                                )
                                .await
                                .map_err(|(error, _)| error)
                            }
                        },
                        |error| {
                            self.network.network_retry_decision(
                                error,
                                self.foreground_retry_policy.attempts,
                            )
                        },
                        |_| false,
                        || NetworkError::ShutdownError(self.specs_url.clone()),
                    )
                    .await
            })
            .await
    }

    async fn fetch_specs_once(
        &self,
        current_specs_info: &SpecsInfo,
        trigger: SpecsSyncTrigger,
        body: SpecsBody,
        supports_proto: bool,
        fallback: bool,
        index: u32,
    ) -> Result<NetworkResponse, (NetworkError, bool)> {
        let mut request_args = self
            .build_request_args(
                current_specs_info,
                trigger,
                supports_proto,
                SpecsRequestKind::Poll(index),
            )
            .expect("ordinary polling can always fall back to a full request");
        let standard_proto = supports_proto && self.allow_standard_dcs_zstd;
        if fallback {
            self.network.log_fallback("config_specs", true);
            request_args.url = config_specs_url(self.fallback_url.as_deref().unwrap());
        }
        let url = request_args.url.clone();
        let requested_deltas = request_args.deltas_enabled;
        let negotiated = body == SpecsBody::Optional && self.negotiate_no_update(&mut request_args);
        let response = self
            .network
            .request_once(
                HttpMethod::GET,
                request_args,
                None,
                false,
                ReadKind::Specs,
                index,
            )
            .await
            .map_err(|error| {
                // Remember a full request's 406 even on the last attempt. Explicit URLs
                // already require the hints, so this only changes the default CDN policy.
                if standard_proto && !requested_deltas && error.status_code() == Some(406) {
                    self.requires_legacy_proto_hints
                        .store(true, Ordering::Relaxed);
                }
                (error, requested_deltas)
            })?;
        let invalid_response = |reason: &str| {
            (
                NetworkError::RequestFailed(url.clone(), response.status_code, reason.into()),
                requested_deltas,
            )
        };
        let mut data = response
            .data
            .ok_or_else(|| invalid_response("No data in response"))?;
        let unchanged = self.accept_no_update_204 && response.status_code == Some(204);
        if unchanged && (!negotiated || !confirms_no_update(&data, current_specs_info)) {
            return Err(invalid_response("Unconfirmed 204 config response"));
        }
        data.confirmed_no_update = unchanged;
        if standard_proto && !unchanged {
            crate::specs_response::proto_compression::classify_dcs_response(
                &mut data,
                self.allow_zstd_passthrough,
            )
            .map_err(|error| invalid_response(&error.to_string()))?;
        }
        Ok(NetworkResponse {
            data,
            loggable_api: api_from_url(&url),
            requested_deltas,
            request_url: url,
        })
    }

    fn negotiate_no_update(&self, args: &mut RequestArgs) -> bool {
        if !self.accept_no_update_204 {
            return false;
        }
        let Some(params) = args
            .query_params
            .as_mut()
            .filter(|params| params.contains_key("sinceTime"))
        else {
            return false;
        };
        params.insert(ACCEPT_NO_UPDATE_204.to_string(), "true".to_string());
        true
    }

    /// Fetches JSON specs and resolves any blob-backed dynamic config values
    /// before returning the response to a caller that consumes text bytes
    /// directly. A statsig-br response cannot be returned through the FFI
    /// string/local-file contracts.
    pub async fn fetch_hydrated_specs_from_network(
        &self,
        current_specs_info: SpecsInfo,
        trigger: SpecsSyncTrigger,
    ) -> Result<NetworkResponse, StatsigErr> {
        self.fetch_hydrated_specs(current_specs_info, trigger, SpecsBody::Required)
            .await
    }

    pub(crate) async fn fetch_hydrated_specs(
        &self,
        current_specs_info: SpecsInfo,
        trigger: SpecsSyncTrigger,
        body: SpecsBody,
    ) -> Result<NetworkResponse, StatsigErr> {
        self.output_policy
            .scope(async {
                self.network
                    .retry_executor(self.retry_policy(trigger))
                    .run(
                        |_, index| {
                            let current_specs_info = &current_specs_info;
                            async move {
                                let mut response = self
                                    .fetch_specs_once(
                                        current_specs_info,
                                        trigger,
                                        body,
                                        false,
                                        false,
                                        index,
                                    )
                                    .await
                                    .map_err(|(error, _)| StatsigErr::NetworkError(error))?;
                                if !response.data.confirmed_no_update {
                                    self.hydrate_network_response(&mut response, trigger)
                                        .await?;
                                }
                                Ok(response)
                            }
                        },
                        |error| {
                            self.network
                                .read_retry_decision(error, self.foreground_retry_policy.attempts)
                        },
                        |_| false,
                        || {
                            StatsigErr::NetworkError(NetworkError::ShutdownError(
                                self.specs_url.clone(),
                            ))
                        },
                    )
                    .await
            })
            .await
    }

    #[cfg(test)]
    fn get_request_args(
        &self,
        current_specs_info: &SpecsInfo,
        trigger: SpecsSyncTrigger,
        supports_proto: bool,
    ) -> RequestArgs {
        self.build_request_args(
            current_specs_info,
            trigger,
            supports_proto,
            SpecsRequestKind::Poll(0),
        )
        .unwrap()
    }

    fn build_request_args(
        &self,
        current_specs_info: &SpecsInfo,
        trigger: SpecsSyncTrigger,
        supports_proto: bool,
        kind: SpecsRequestKind,
    ) -> Option<RequestArgs> {
        // Recheck at request time: a concurrent sync may have installed a partial snapshot.
        let listener = self.listener.try_read();
        let listener = listener.as_deref().and_then(Option::as_ref);
        let needs_full = listener.is_some_and(|l| l.as_listener().needs_blob_hydration_repair());
        if needs_full && kind == SpecsRequestKind::DeltaOnly {
            return None;
        }
        let current_specs_info = if needs_full {
            &SpecsInfo::empty()
        } else {
            current_specs_info
        };
        let mut params = HashMap::new();

        if let Some(lcut) = current_specs_info.lcut {
            if lcut > 0 {
                params.insert("sinceTime".to_string(), lcut.to_string());
            }
        }

        let is_init_request = trigger == SpecsSyncTrigger::Initial;

        let timeout_ms = if is_init_request && self.init_timeout_ms > 0 {
            self.init_timeout_ms
        } else {
            0
        };

        if let Some(cs) = &current_specs_info.checksum {
            let checksum = if matches!(kind, SpecsRequestKind::Poll(_)) {
                percent_encode(cs.as_bytes(), percent_encoding::NON_ALPHANUMERIC).to_string()
            } else {
                // The recovery transport encodes query values once.
                cs.clone()
            };
            params.insert("checksum".to_string(), checksum);
        }

        let use_deltas_next_req = kind != SpecsRequestKind::Full
            && !needs_full
            && self.use_deltas_next_request.load(Ordering::SeqCst);
        if use_deltas_next_req {
            if matches!(kind, SpecsRequestKind::Poll(_)) {
                params.insert("accept_deltas".to_string(), "true".to_string());
            }
            if let (true, Some(HttpSpecsListener::Store(store))) = (supports_proto, listener) {
                if let Some(digest) = store.experiment_to_layer_sha256(current_specs_info) {
                    params.insert(
                        "experiment_to_layer_sha256".to_string(),
                        crate::hashing::lowercase_hex(&digest),
                    );
                }
            }
        }
        let retries = self.retry_policy(trigger).attempts - 1;
        let headers = if supports_proto {
            let mut headers = HashMap::new();
            let accept_encoding = if self.allow_standard_dcs_zstd {
                headers.insert(
                    "accept".to_string(),
                    "application/x-protobuf, application/octet-stream;q=0.9, application/json;q=0.8".to_string(),
                );
                format!("zstd, {DCS_ZSTD_ACCEPT_ENCODING}")
            } else if self.allow_zstd_passthrough {
                DCS_ZSTD_ACCEPT_ENCODING.to_string()
            } else {
                "statsig-br, gzip, deflate, br".to_string()
            };
            headers.insert("accept-encoding".to_string(), accept_encoding);
            // A legacy origin can reject requests without hints. Try omitting
            // them only once, and only when the policy allows a retry.
            let omit_legacy_hints = self.allow_standard_dcs_zstd
                && kind == SpecsRequestKind::Poll(0)
                && retries > 0
                && !use_deltas_next_req
                && !self.requires_legacy_proto_hints.load(Ordering::Relaxed);
            if !omit_legacy_hints {
                params.insert("supports_proto".to_string(), "true".to_string());
                headers.insert("statsig-supports-proto".to_string(), "true".to_string());
            }
            Some(headers)
        } else {
            None
        };

        Some(RequestArgs {
            url: config_specs_url(self.specs_url.as_str()),
            retries,
            query_params: Some(params),
            deltas_enabled: kind == SpecsRequestKind::DeltaOnly || use_deltas_next_req,
            accept_gzip_response: true,
            diagnostics_key: Some(KeyType::DownloadConfigSpecs),
            timeout_ms,
            headers,
            ..RequestArgs::new()
        })
    }

    pub async fn run_background_sync(self: Arc<Self>) {
        self.output_policy
            .scope(async {
                let specs_info = match self
                    .listener
                    .try_read_for(std::time::Duration::from_secs(5))
                {
                    Some(lock) => match lock.as_ref() {
                        Some(listener) => listener.as_listener().get_current_specs_info(),
                        None => SpecsInfo::empty(),
                    },
                    None => SpecsInfo::error(),
                };

                if !self.ops_stats.remote_telemetry_disabled() {
                    self.ops_stats
                        .set_diagnostics_context(ContextType::ConfigSync);
                }
                if let Err(e) = self
                    .manually_sync_specs(specs_info, SpecsSyncTrigger::Background)
                    .await
                {
                    if let StatsigErr::NetworkError(NetworkError::DisableNetworkOn(_)) = e {
                        return;
                    }
                    log_e!(TAG, "Background specs sync failed: {}", e);
                }
                if !self.ops_stats.remote_telemetry_disabled() {
                    self.ops_stats.enqueue_diagnostics_event(
                        Some(KeyType::DownloadConfigSpecs),
                        Some(ContextType::ConfigSync),
                    );
                }
            })
            .await
    }

    async fn manually_sync_specs(
        &self,
        current_specs_info: SpecsInfo,
        trigger: SpecsSyncTrigger,
    ) -> Result<(), StatsigErr> {
        let mut body = SpecsBody::Required;
        if let Some(lock) = self
            .listener
            .try_read_for(std::time::Duration::from_secs(5))
        {
            let listener = lock
                .as_ref()
                .ok_or_else(|| StatsigErr::UnstartedAdapter("Listener not set".to_string()))?;
            if self.accept_no_update_204 && listener.as_listener().supports_bodyless_no_update() {
                body = SpecsBody::Optional;
            }
        }

        let sync_start_ms = Utc::now().timestamp_millis() as u64;
        let delta_cursor_state = if current_specs_info.lcut.unwrap_or(0) > 0 {
            INCREMENTAL_DELTA_CURSOR_STATE
        } else {
            INITIAL_DELTA_CURSOR_STATE
        };
        let metrics = parking_lot::Mutex::new(None);
        let result = self
            .network
            .retry_executor(self.retry_policy(trigger))
            .run(
                |fallback, index| {
                    let metrics = &metrics;
                    let current_specs_info = &current_specs_info;
                    async move {
                        let response = self
                            .fetch_specs_once(
                                current_specs_info,
                                trigger,
                                body,
                                true,
                                fallback,
                                index,
                            )
                            .await;
                        let source_url = if fallback {
                            self.fallback_url.as_ref().unwrap()
                        } else {
                            &self.specs_url
                        };
                        let attempt_metrics = match &response {
                            Ok(response) => ConfigSyncMetrics::from_response_headers(
                                &response.data,
                                &response.loggable_api,
                                response.requested_deltas,
                            ),
                            Err((_, requested_deltas)) => {
                                ConfigSyncMetrics::from_network_error(source_url, *requested_deltas)
                            }
                        };
                        let requested_deltas = response.as_ref().is_ok_and(|r| r.requested_deltas);
                        *metrics.lock() = Some(attempt_metrics);
                        let result = self
                            .process_spec_data_with_metrics(
                                trigger,
                                response.map_err(|(error, _)| error),
                                Some(metrics),
                            )
                            .await;
                        match result {
                            // A bad delta spends the next remaining attempt on a full primary response.
                            Err(StatsigErr::ChecksumFailure(message)) if requested_deltas => {
                                Err(StatsigErr::NetworkError(NetworkError::RequestFailed(
                                    source_url.clone(),
                                    None,
                                    message,
                                )))
                            }
                            result => result,
                        }
                    }
                },
                |error| {
                    self.network
                        .read_retry_decision(error, self.foreground_retry_policy.attempts)
                },
                |outcome| {
                    let eligible = self
                        .background_sync_failure_count
                        .record(outcome, trigger == SpecsSyncTrigger::Background);
                    if outcome == PrimaryOutcome::Exhausted
                        && self.fallback_url.is_some()
                        && !eligible
                    {
                        self.network.log_fallback("config_specs", false);
                    }
                    eligible && self.fallback_url.is_some()
                },
                || StatsigErr::NetworkError(NetworkError::ShutdownError(self.specs_url.clone())),
            )
            .await;
        let Some(metrics) = metrics.into_inner() else {
            return result;
        };

        let process_success = is_process_success(&result);
        log_config_sync_overall_latency(
            &self.ops_stats,
            sync_start_ms,
            metrics.source_api.as_str(),
            metrics.response_format.as_str(),
            metrics.network_success,
            process_success,
            result
                .as_ref()
                .err()
                .map_or_else(String::new, |e| e.to_string()),
            metrics.deltas_used,
            metrics.response_type.as_str(),
        );
        log_config_sync_full_fallback_count(
            &self.ops_stats,
            metrics.source_api.as_str(),
            metrics.deltas_used,
            metrics.response_type.as_str(),
            metrics.delta_fallback_reason,
            metrics.delta_fallback_source,
            delta_cursor_state,
        );

        result
    }

    #[cfg(test)]
    async fn process_spec_data(
        &self,
        trigger: SpecsSyncTrigger,
        response: Result<NetworkResponse, NetworkError>,
    ) -> Result<(), StatsigErr> {
        self.process_spec_data_with_metrics(trigger, response, None)
            .await
    }

    async fn process_spec_data_with_metrics(
        &self,
        trigger: SpecsSyncTrigger,
        response: Result<NetworkResponse, NetworkError>,
        metrics: Option<&parking_lot::Mutex<Option<ConfigSyncMetrics>>>,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                let resp = response.map_err(StatsigErr::NetworkError)?;
                let requested_deltas = resp.requested_deltas;
                let hydration = SpecsUpdateHydration::new(
                    self.remote_config_value_hydrator.clone(),
                    self.hydration_source_url(&resp.request_url).to_string(),
                )
                .with_sync_trigger(trigger);

                let mut update = SpecsUpdate {
                    has_updates: resp.data.confirmed_no_update.then_some(false),
                    data: resp.data,
                    source: SpecsSource::Network,
                    received_at: Utc::now().timestamp_millis() as u64,
                    source_api: Some(resp.loggable_api),
                };

                if !self.ops_stats.remote_telemetry_disabled() {
                    self.ops_stats.add_marker(
                        Marker::new(
                            KeyType::DownloadConfigSpecs,
                            ActionType::Start,
                            Some(StepType::Process),
                        ),
                        None,
                    );
                }

                let listener = match self
                    .listener
                    .try_read_for(std::time::Duration::from_secs(5))
                {
                    Some(lock) => match lock.as_ref() {
                        Some(listener)
                            if update.data.confirmed_no_update
                                && !listener.as_listener().supports_bodyless_no_update() =>
                        {
                            Err(StatsigErr::InvalidOperation(
                                "Specs listener changed during bodyless poll".into(),
                            ))
                        }
                        Some(listener) => Ok(listener.clone()),
                        None => Err(StatsigErr::UnstartedAdapter("Listener not set".to_string())),
                    },
                    None => {
                        let err = StatsigErr::LockFailure(
                            "Failed to acquire read lock on listener".to_string(),
                        );
                        log_error_to_statsig_and_console!(&self.ops_stats, TAG, err.clone());
                        Err(err)
                    }
                };
                let body_metrics = metrics
                    .filter(|_| ConfigSyncResponseType::from_headers(&update.data).is_none());
                let result = match (listener, body_metrics) {
                    (Ok(HttpSpecsListener::Store(store)), Some(metrics))
                        if !crate::specs_response::proto_compression::is_protobuf_response(
                            &update.data,
                        ) =>
                    {
                        let has_updates = Arc::new(AtomicBool::new(true));
                        if let Some(metrics) = metrics.lock().as_mut() {
                            metrics.response_type =
                                ConfigSyncResponseType::JsonBody(has_updates.clone());
                        }
                        store
                            .set_values_with_json_hydration_metrics(update, hydration, &has_updates)
                            .await
                    }
                    (listener, metrics) => {
                        if let Some(metrics) = metrics {
                            let response_type =
                                ConfigSyncResponseType::from_response_data(&mut update.data);
                            if let Some(metrics) = metrics.lock().as_mut() {
                                metrics.response_type = response_type;
                            }
                        }
                        match listener {
                            Ok(listener) => {
                                listener
                                    .as_listener()
                                    .did_receive_specs_update_async(update, Some(hydration))
                                    .await
                            }
                            Err(error) => Err(error),
                        }
                    }
                };

                if matches!(&result, Err(StatsigErr::ChecksumFailure(_))) {
                    let was_deltas_used =
                        self.use_deltas_next_request.swap(false, Ordering::SeqCst);
                    if was_deltas_used {
                        log_d!(TAG, "Disabling delta requests after checksum failure");
                    }
                } else if result.is_ok() && !requested_deltas && self.allow_dcs_deltas {
                    let was_deltas_used = self.use_deltas_next_request.swap(true, Ordering::SeqCst);
                    if !was_deltas_used {
                        log_d!(
                            TAG,
                            "Re-enabling delta requests after successful non-delta specs update"
                        );
                    }
                }

                if !self.ops_stats.remote_telemetry_disabled() {
                    self.ops_stats.add_marker(
                        Marker::new(
                            KeyType::DownloadConfigSpecs,
                            ActionType::End,
                            Some(StepType::Process),
                        )
                        .with_is_success(result.is_ok()),
                        None,
                    );
                }

                result
            })
            .await
    }

    pub(crate) async fn hydrate_network_response(
        &self,
        response: &mut NetworkResponse,
        trigger: SpecsSyncTrigger,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                self.remote_config_value_hydrator
                    .hydrate_response_with_trigger(
                        &mut response.data,
                        self.hydration_source_url(&response.request_url),
                        Some(trigger),
                    )
                    .await
            })
            .await
    }

    fn hydration_source_url<'a>(&'a self, request_url: &'a str) -> &'a str {
        self.remote_config_value_source_url
            .as_deref()
            .unwrap_or(request_url)
    }

    pub(crate) async fn hydrate_response_data(
        &self,
        data: &mut ResponseData,
        source_url: &str,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                self.remote_config_value_hydrator
                    .hydrate_response(data, source_url)
                    .await
            })
            .await
    }

    pub(crate) fn remote_config_value_hydrator(&self) -> &RemoteConfigValueHydrator {
        self.remote_config_value_hydrator.as_ref()
    }

    pub(crate) fn ops_stats(&self) -> &OpsStatsForInstance {
        self.ops_stats.as_ref()
    }
}

#[async_trait]
impl SpecsAdapter for StatsigHttpSpecsAdapter {
    async fn start(
        self: Arc<Self>,
        _statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                let specs_info = match self
                    .listener
                    .try_read_for(std::time::Duration::from_secs(5))
                {
                    Some(lock) => match lock.as_ref() {
                        Some(listener) => listener.as_listener().get_current_specs_info(),
                        None => SpecsInfo::empty(),
                    },
                    None => SpecsInfo::error(),
                };
                self.manually_sync_specs(specs_info, SpecsSyncTrigger::Initial)
                    .await
            })
            .await
    }

    fn initialize(&self, listener: Arc<dyn SpecsUpdateListener>) {
        self.set_listener(HttpSpecsListener::External(listener));
    }

    async fn schedule_background_sync(
        self: Arc<Self>,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        let weak_self = Arc::downgrade(&self);
        let interval_duration = self.sync_interval_duration;
        let shutdown_notify = self.shutdown_notify.clone();

        statsig_runtime.spawn("http_specs_bg_sync", move |rt_shutdown_notify| async move {
            loop {
                tokio::select! {
                    () = sleep(interval_duration) => {}
                    () = rt_shutdown_notify.notified() => {
                        log_d!(TAG, "Runtime shutdown. Shutting down specs background sync");
                        break;
                    },
                    () = shutdown_notify.notified() => {
                        log_d!(TAG, "Shutting down specs background sync");
                        break;
                    }
                }

                let Some(adapter) = weak_self.upgrade() else {
                    log_e!(
                        TAG,
                        "Strong reference to StatsigHttpSpecsAdapter lost. Stopping background sync"
                    );
                    break;
                };
                adapter.run_background_sync().await;
            }
        })?;

        Ok(())
    }

    async fn shutdown(
        &self,
        _timeout: Duration,
        _statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                self.network.shutdown();
                self.shutdown_notify.notify_one();
                Ok(())
            })
            .await
    }

    fn retries_failed_start(&self) -> bool {
        true
    }

    fn get_type_name(&self) -> String {
        stringify!(StatsigHttpSpecsAdapter).to_string()
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SpecsSyncTrigger {
    Initial,
    Background,
    Manual,
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        StatsigOptions,
        data_store_interface::{DataStoreResponse, DataStoreTrait, RequestPath},
        networking::ResponseData,
        specs_adapter::SpecsUpdate,
        specs_response::statsig_config_specs as pb,
    };
    use async_trait::async_trait;
    use prost::Message;
    use std::collections::{HashMap, HashSet};
    use std::sync::atomic::AtomicUsize;

    struct NoopDataStore;

    #[async_trait]
    impl DataStoreTrait for NoopDataStore {
        async fn initialize(&self) -> Result<(), StatsigErr> {
            Ok(())
        }

        async fn shutdown(&self) -> Result<(), StatsigErr> {
            Ok(())
        }

        async fn get(&self, _key: &str) -> Result<DataStoreResponse, StatsigErr> {
            unreachable!("request-header tests never read the data store")
        }

        async fn set(
            &self,
            _key: &str,
            _value: &str,
            _time: Option<u64>,
        ) -> Result<(), StatsigErr> {
            unreachable!("request-header tests never write the data store")
        }

        async fn support_polling_updates_for(&self, _path: RequestPath) -> bool {
            false
        }
    }

    struct ChecksumFailingListener;

    impl SpecsUpdateListener for ChecksumFailingListener {
        fn did_receive_specs_update(&self, _update: SpecsUpdate) -> Result<(), StatsigErr> {
            Err(StatsigErr::ChecksumFailure(
                "simulated checksum failure".to_string(),
            ))
        }

        fn get_current_specs_info(&self) -> SpecsInfo {
            SpecsInfo::empty()
        }
    }

    struct ChecksumFailingThenSuccessListener {
        calls: AtomicUsize,
    }

    impl SpecsUpdateListener for ChecksumFailingThenSuccessListener {
        fn did_receive_specs_update(&self, _update: SpecsUpdate) -> Result<(), StatsigErr> {
            let curr = self.calls.fetch_add(1, Ordering::SeqCst);
            if curr == 0 {
                Err(StatsigErr::ChecksumFailure(
                    "simulated checksum failure".to_string(),
                ))
            } else {
                Ok(())
            }
        }

        fn get_current_specs_info(&self) -> SpecsInfo {
            SpecsInfo::empty()
        }
    }

    struct RecordingNoUpdateListener {
        calls: AtomicUsize,
    }

    impl SpecsUpdateListener for RecordingNoUpdateListener {
        fn did_receive_specs_update(&self, mut update: SpecsUpdate) -> Result<(), StatsigErr> {
            assert_eq!(
                update.data.read_to_string().unwrap(),
                r#"{"has_updates":false}"#
            );
            self.calls.fetch_add(1, Ordering::SeqCst);
            Ok(())
        }

        fn get_current_specs_info(&self) -> SpecsInfo {
            SpecsInfo::empty()
        }
    }

    struct RecordingProtobufDeltaListener {
        calls: AtomicUsize,
        expected_data: Vec<u8>,
    }

    impl SpecsUpdateListener for RecordingProtobufDeltaListener {
        fn did_receive_specs_update(&self, mut update: SpecsUpdate) -> Result<(), StatsigErr> {
            assert_eq!(
                update
                    .data
                    .get_header_ref("content-encoding")
                    .map(String::as_str),
                Some("statsig-zstd")
            );
            assert_eq!(
                update
                    .data
                    .get_header_ref("x-deltas-used")
                    .map(String::as_str),
                Some("true")
            );
            assert_eq!(update.data.read_to_bytes().unwrap(), self.expected_data);
            self.calls.fetch_add(1, Ordering::SeqCst);
            Ok(())
        }

        fn get_current_specs_info(&self) -> SpecsInfo {
            SpecsInfo::empty()
        }
    }

    #[test]
    fn test_text_byte_fetches_do_not_negotiate_protobuf() {
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            None,
            Some("https://example.com/v2/download_config_specs".to_string()),
        );
        let specs_info = SpecsInfo::empty();

        let protobuf_request =
            adapter.get_request_args(&specs_info, SpecsSyncTrigger::Manual, true);
        assert_eq!(
            protobuf_request
                .query_params
                .as_ref()
                .and_then(|params| params.get("supports_proto"))
                .map(String::as_str),
            Some("true")
        );
        assert_eq!(
            protobuf_request
                .headers
                .as_ref()
                .and_then(|headers| headers.get("statsig-supports-proto"))
                .map(String::as_str),
            Some("true")
        );

        let text_request = adapter.get_request_args(&specs_info, SpecsSyncTrigger::Manual, false);
        assert!(
            text_request
                .query_params
                .as_ref()
                .is_none_or(|params| !params.contains_key("supports_proto"))
        );
        assert!(text_request.headers.is_none());
    }

    #[test]
    fn test_zstd_advertisement_stays_off_for_legacy_datastore_backed_instances() {
        let options = StatsigOptions {
            data_store: Some(Arc::new(NoopDataStore)),
            enable_dcs_deltas: Some(true),
            ..StatsigOptions::default()
        };
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            Some(&options),
            Some("https://example.com/v2/download_config_specs".to_string()),
        );

        let initial_request =
            adapter.get_request_args(&SpecsInfo::empty(), SpecsSyncTrigger::Manual, true);
        assert_eq!(
            initial_request
                .headers
                .as_ref()
                .and_then(|headers| headers.get("accept-encoding"))
                .map(String::as_str),
            Some("statsig-br, gzip, deflate, br")
        );

        let mut incremental_specs_info = SpecsInfo::empty();
        incremental_specs_info.lcut = Some(1);
        let incremental_request =
            adapter.get_request_args(&incremental_specs_info, SpecsSyncTrigger::Manual, true);
        assert_eq!(
            incremental_request
                .headers
                .as_ref()
                .and_then(|headers| headers.get("accept-encoding"))
                .map(String::as_str),
            Some("statsig-br, gzip, deflate, br")
        );
    }

    #[test]
    fn test_zstd_advertisement_can_be_enabled_for_datastore_backed_instances() {
        let options = StatsigOptions {
            data_store: Some(Arc::new(NoopDataStore)),
            experimental_flags: Some(HashSet::from([ENABLE_DCS_ZSTD_DATASTORE_FLAG.to_string()])),
            ..StatsigOptions::default()
        };
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            Some(&options),
            Some("https://example.com/v2/download_config_specs".to_string()),
        );

        let request = adapter.get_request_args(&SpecsInfo::empty(), SpecsSyncTrigger::Manual, true);
        assert_eq!(
            request
                .headers
                .as_ref()
                .and_then(|headers| headers.get("accept-encoding"))
                .map(String::as_str),
            Some(DCS_ZSTD_ACCEPT_ENCODING)
        );
    }

    #[tokio::test]
    async fn test_default_listener_preserves_legacy_no_update_under_protobuf_headers() {
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            None,
            Some("https://example.com/v2/download_config_specs".to_string()),
        );
        let listener = Arc::new(RecordingNoUpdateListener {
            calls: AtomicUsize::new(0),
        });
        adapter.initialize(listener.clone());

        let result = adapter
            .process_spec_data(
                SpecsSyncTrigger::Initial,
                Ok(NetworkResponse {
                    data: ResponseData::from_bytes_with_headers(
                        br#"{"has_updates":false}"#.to_vec(),
                        Some(HashMap::from([
                            (
                                "content-type".to_string(),
                                "application/octet-stream".to_string(),
                            ),
                            ("content-encoding".to_string(), "statsig-br".to_string()),
                        ])),
                    ),
                    loggable_api: "test-api".to_string(),
                    requested_deltas: false,
                    request_url: "https://example.com/v2/download_config_specs/key.json"
                        .to_string(),
                }),
            )
            .await;

        assert!(result.is_ok());
        assert_eq!(listener.calls.load(Ordering::SeqCst), 1);
    }

    #[tokio::test]
    async fn test_default_listener_receives_marker_false_statsig_zstd_delta() {
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            None,
            Some("https://example.com/v2/download_config_specs".to_string()),
        );
        let envelopes = [
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
                ..Default::default()
            },
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::TopLevel as i32,
                data: Some(
                    pb::SpecsTopLevel {
                        has_updates: true,
                        time: 2,
                        rest: br#"{"experiment_to_layer":{}}"#.to_vec(),
                        may_have_remote_config_metadata: Some(false),
                        ..Default::default()
                    }
                    .encode_to_vec(),
                ),
                ..Default::default()
            },
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::Checksums as i32,
                data: Some(pb::RulesetsChecksums::default().encode_to_vec()),
                ..Default::default()
            },
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::Done as i32,
                ..Default::default()
            },
        ];
        let mut encoded = Vec::new();
        for envelope in envelopes {
            envelope.encode_length_delimited(&mut encoded).unwrap();
        }
        let compressed = zstd::stream::encode_all(encoded.as_slice(), 3).unwrap();
        let listener = Arc::new(RecordingProtobufDeltaListener {
            calls: AtomicUsize::new(0),
            expected_data: compressed.clone(),
        });
        adapter.initialize(listener.clone());

        let result = adapter
            .process_spec_data(
                SpecsSyncTrigger::Initial,
                Ok(NetworkResponse {
                    data: ResponseData::from_bytes_with_headers(
                        compressed,
                        Some(HashMap::from([
                            (
                                "content-type".to_string(),
                                "application/octet-stream".to_string(),
                            ),
                            ("content-encoding".to_string(), "statsig-zstd".to_string()),
                            ("x-deltas-used".to_string(), "true".to_string()),
                        ])),
                    ),
                    loggable_api: "test-api".to_string(),
                    requested_deltas: true,
                    request_url: "https://example.com/v2/download_config_specs/key.json"
                        .to_string(),
                }),
            )
            .await;

        assert!(
            result.is_ok(),
            "statsig-zstd delta was rejected: {result:?}"
        );
        assert_eq!(listener.calls.load(Ordering::SeqCst), 1);
    }

    #[tokio::test]
    async fn test_disable_accept_deltas_after_checksum_failure() {
        for silent in [false, true] {
            let options = StatsigOptions {
                enable_dcs_deltas: Some(true),
                ..StatsigOptions::default()
            }
            .suppress_diagnostic_output(silent);
            let adapter = StatsigHttpSpecsAdapter::new(
                "secret-key",
                Some(&options),
                Some("https://example.com/v2/download_config_specs".to_string()),
            );
            let specs_info = SpecsInfo::empty();

            let request_before =
                adapter.get_request_args(&specs_info, SpecsSyncTrigger::Manual, true);
            assert_eq!(
                request_before
                    .query_params
                    .as_ref()
                    .and_then(|p| p.get("accept_deltas"))
                    .map(String::as_str),
                Some("true")
            );
            assert_eq!(
                request_before
                    .headers
                    .as_ref()
                    .and_then(|headers| headers.get("accept-encoding"))
                    .map(String::as_str),
                Some(DCS_ZSTD_ACCEPT_ENCODING)
            );

            let mut incremental_specs_info = SpecsInfo::empty();
            incremental_specs_info.lcut = Some(1);
            let incremental_request =
                adapter.get_request_args(&incremental_specs_info, SpecsSyncTrigger::Manual, true);
            assert_eq!(
                incremental_request
                    .headers
                    .as_ref()
                    .and_then(|headers| headers.get("accept-encoding"))
                    .map(String::as_str),
                Some(DCS_ZSTD_ACCEPT_ENCODING)
            );

            adapter.initialize(Arc::new(ChecksumFailingListener));
            let result = adapter
                .process_spec_data(
                    SpecsSyncTrigger::Initial,
                    Ok(NetworkResponse {
                        data: ResponseData::from_bytes(b"{}".to_vec()),
                        loggable_api: "test-api".to_string(),
                        requested_deltas: true,
                        request_url: "https://example.com/v2/download_config_specs/key.json"
                            .to_string(),
                    }),
                )
                .await;

            assert!(matches!(result, Err(StatsigErr::ChecksumFailure(_))));

            let request_after =
                adapter.get_request_args(&incremental_specs_info, SpecsSyncTrigger::Manual, true);
            assert!(
                request_after
                    .query_params
                    .as_ref()
                    .is_none_or(|p| !p.contains_key("accept_deltas"))
            );
            assert_eq!(
                request_after
                    .headers
                    .as_ref()
                    .and_then(|headers| headers.get("accept-encoding"))
                    .map(String::as_str),
                Some(DCS_ZSTD_ACCEPT_ENCODING)
            );
        }
    }

    #[tokio::test]
    async fn test_reenable_accept_deltas_after_successful_non_delta_update() {
        for silent in [false, true] {
            let options = StatsigOptions {
                enable_dcs_deltas: Some(true),
                ..StatsigOptions::default()
            }
            .suppress_diagnostic_output(silent);
            let adapter = StatsigHttpSpecsAdapter::new(
                "secret-key",
                Some(&options),
                Some("https://example.com/v2/download_config_specs".to_string()),
            );
            let specs_info = SpecsInfo::empty();

            adapter.initialize(Arc::new(ChecksumFailingThenSuccessListener {
                calls: AtomicUsize::new(0),
            }));

            let first_result = adapter
                .process_spec_data(
                    SpecsSyncTrigger::Initial,
                    Ok(NetworkResponse {
                        data: ResponseData::from_bytes(b"{}".to_vec()),
                        loggable_api: "test-api".to_string(),
                        requested_deltas: true,
                        request_url: "https://example.com/v2/download_config_specs/key.json"
                            .to_string(),
                    }),
                )
                .await;

            assert!(matches!(first_result, Err(StatsigErr::ChecksumFailure(_))));

            let request_after_failure =
                adapter.get_request_args(&specs_info, SpecsSyncTrigger::Manual, true);
            assert!(
                request_after_failure
                    .query_params
                    .as_ref()
                    .is_none_or(|p| !p.contains_key("accept_deltas"))
            );

            let second_result = adapter
                .process_spec_data(
                    SpecsSyncTrigger::Initial,
                    Ok(NetworkResponse {
                        data: ResponseData::from_bytes(b"{}".to_vec()),
                        loggable_api: "test-api".to_string(),
                        requested_deltas: false,
                        request_url: "https://example.com/v2/download_config_specs/key.json"
                            .to_string(),
                    }),
                )
                .await;

            assert!(second_result.is_ok());

            let request_after_success =
                adapter.get_request_args(&specs_info, SpecsSyncTrigger::Manual, true);
            assert_eq!(
                request_after_success
                    .query_params
                    .as_ref()
                    .and_then(|p| p.get("accept_deltas"))
                    .map(String::as_str),
                Some("true")
            );
        }
    }

    #[test]
    fn test_checksum_failure_is_not_process_success() {
        let result = Err(StatsigErr::ChecksumFailure(
            "simulated checksum failure".to_string(),
        ));

        assert!(!is_process_success(&result));
        assert!(is_process_success(&Ok(())));
    }

    #[test]
    fn test_fallback_uses_openai_cdn_for_non_default_specs_url() {
        let options = StatsigOptions {
            fallback_to_statsig_api: Some(true),
            ..StatsigOptions::default()
        };
        let adapter = StatsigHttpSpecsAdapter::new(
            "secret-key",
            Some(&options),
            Some("https://example.com/v2/download_config_specs".to_string()),
        );

        assert_eq!(adapter.fallback_url.as_deref(), Some(DEFAULT_CDN_SPECS_URL));
    }

    #[test]
    fn test_get_response_format_json() {
        let mut headers = HashMap::new();
        headers.insert("content-type".to_string(), "application/json".to_string());
        let data = ResponseData::from_bytes_with_headers(vec![], Some(headers));
        assert!(matches!(
            get_specs_response_format(&data),
            SpecsResponseFormat::Json
        ));
    }

    #[test]
    fn test_get_response_format_plain_text() {
        let mut headers = HashMap::new();
        headers.insert(
            "content-type".to_string(),
            "text/plain; charset=utf-8".to_string(),
        );
        let data = ResponseData::from_bytes_with_headers(vec![], Some(headers));
        assert!(matches!(
            get_specs_response_format(&data),
            SpecsResponseFormat::PlainText
        ));
    }

    #[test]
    fn test_get_response_format_protobuf() {
        let mut headers = HashMap::new();
        headers.insert(
            "content-type".to_string(),
            "application/octet-stream".to_string(),
        );
        headers.insert("content-encoding".to_string(), "statsig-br".to_string());
        let data = ResponseData::from_bytes_with_headers(vec![], Some(headers));
        assert!(matches!(
            get_specs_response_format(&data),
            SpecsResponseFormat::Protobuf
        ));
    }

    #[test]
    fn test_get_response_format_unknown_without_content_type() {
        let data = ResponseData::from_bytes(vec![]);
        assert!(matches!(
            get_specs_response_format(&data),
            SpecsResponseFormat::Unknown
        ));
    }
}
