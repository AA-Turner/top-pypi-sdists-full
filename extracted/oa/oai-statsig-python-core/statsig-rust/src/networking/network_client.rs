use super::read_throttle::{self, ReadCooldowns, ReadKind};
use super::retry::{INITIALIZATION_DEADLINE, RetryDecision, RetryExecutor, RetryPolicy};
use tokio::sync::Notify;

use super::http_types::NetworkRequest;
use super::http2::http2_enabled;
use super::network_error::NetworkError;
#[cfg(not(feature = "custom_network_provider"))]
use super::providers::get_network_provider;
use super::providers::{NetworkProviderHandle, ProviderScope, get_network_provider_with_scope};
use super::{
    HttpMethod, NetworkProvider, RequestArgs, Response, get_source_service_and_request_path,
    should_log_network_request_latency,
};
use crate::logging_utils::sanitize_secret_key;
use crate::networking::proxy_config::ProxyConfig;
use crate::observability::ErrorBoundaryEvent;
use crate::observability::observability_client_adapter::{MetricType, ObservabilityEvent};
use crate::observability::ops_stats::{OPS_STATS, OpsStatsForInstance};
use crate::sdk_diagnostics::marker::{ActionType, KeyType, Marker, StepType};
use crate::statsig_metadata::StatsigMetadata;
use crate::utils::get_loggable_sdk_key;
use crate::{StatsigErr, StatsigOptions, log_d, log_i, log_w};
use std::collections::HashMap;
use std::sync::Arc;
#[cfg(any(test, not(feature = "custom_network_provider")))]
use std::sync::Weak;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Instant;

const NON_RETRY_CODES: [u16; 6] = [
    400, // Bad Request
    403, // Forbidden
    413, // Payload Too Large
    405, // Method Not Allowed
    429, // Too Many Requests
    501, // Not Implemented
];
const SHUTDOWN_ERROR: &str = "Request was aborted because the client is shutting down";

const NETWORK_REQUEST_LATENCY_METRIC: &str = "network_request.latency";
const REQUEST_PATH_TAG: &str = "request_path";
const STATUS_CODE_TAG: &str = "status_code";
const IS_SUCCESS_TAG: &str = "is_success";
const SDK_KEY_TAG: &str = "sdk_key";
const SOURCE_SERVICE_TAG: &str = "source_service";
const ID_LIST_FILE_ID_TAG: &str = "id_list_file_id";
const DELTAS_USED_TAG: &str = "deltas_used";

const TAG: &str = stringify!(NetworkClient);

enum RequestTransport {
    Provider(NetworkProviderHandle),
    #[cfg(not(feature = "custom_network_provider"))]
    PooledConfigSync(Weak<dyn NetworkProvider>),
    #[cfg(not(feature = "custom_network_provider"))]
    PooledEventUpload,
    #[cfg(not(feature = "custom_network_provider"))]
    FreshEventUpload(Weak<super::providers::net_provider_reqwest::NetworkProviderReqwest>),
}

impl RequestTransport {
    fn provider(&self) -> Option<Arc<dyn NetworkProvider>> {
        match self {
            Self::Provider(provider) => provider.upgrade(),
            #[cfg(not(feature = "custom_network_provider"))]
            Self::PooledConfigSync(provider) => provider.upgrade(),
            #[cfg(not(feature = "custom_network_provider"))]
            _ => None,
        }
    }

    fn does_not_follow_redirects(&self) -> bool {
        self.provider()
            .is_some_and(|p| p.does_not_follow_redirects())
    }

    async fn send(&self, request: NetworkRequest<'_>) -> Option<(Response, bool, bool)> {
        let provider = match self {
            Self::Provider(provider) => provider.upgrade()?,
            #[cfg(not(feature = "custom_network_provider"))]
            Self::PooledConfigSync(provider)
                if !super::providers::net_provider_reqwest::should_pool_config_sync(request) =>
            {
                provider.upgrade()?
            }
            #[cfg(not(feature = "custom_network_provider"))]
            Self::PooledConfigSync(_) | Self::PooledEventUpload => {
                return Some(
                    super::providers::get_pooled_transport()
                        .send(request)
                        .await
                        .into_parts(),
                );
            }
            #[cfg(not(feature = "custom_network_provider"))]
            Self::FreshEventUpload(provider) => {
                return Some(
                    provider
                        .upgrade()?
                        .send_fresh_event_upload(request)
                        .await
                        .into_parts(),
                );
            }
        };

        let NetworkRequest {
            method,
            args,
            prefer_http2,
            max_response_bytes,
            disable_redirects,
        } = request;
        Some(if prefer_http2 {
            provider
                .send_http2_preferred(method, args, max_response_bytes, disable_redirects)
                .await
                .into_parts()
        } else {
            match (max_response_bytes, disable_redirects) {
                (Some(max_response_bytes), _) => provider
                    .send_with_response_limit(method, args, max_response_bytes)
                    .await
                    .into_parts(),
                (None, true) => (
                    provider.send_without_redirects(method, args).await,
                    false,
                    false,
                ),
                (None, false) => (provider.send(method, args).await, false, false),
            }
        })
    }
}

pub struct NetworkClient {
    pub(super) read_cooldowns: Option<Box<ReadCooldowns>>,
    output_policy: crate::output_policy::OutputPolicy,
    headers: HashMap<String, String>,
    is_shutdown: Arc<AtomicBool>,
    shutdown_notify: Notify,
    ops_stats: Arc<OpsStatsForInstance>,
    transport: RequestTransport,
    disable_network: bool,
    proxy_config: Option<ProxyConfig>,
    ca_cert_pem: Option<Vec<u8>>,
    silent_on_network_failure: bool,
    disable_file_streaming: bool,
    log_event_connection_reuse: bool,
    loggable_sdk_key: String,
    http2_enabled: bool,
}

impl NetworkClient {
    pub(crate) fn supports_response_headers_without_redirects(&self) -> bool {
        self.transport
            .provider()
            .is_some_and(|p| p.supports_response_headers_without_redirects())
    }

    #[cfg(test)]
    pub(crate) fn set_network_provider_for_test(&mut self, provider: Weak<dyn NetworkProvider>) {
        self.transport = RequestTransport::Provider(NetworkProviderHandle::Shared(provider));
    }

    #[must_use]
    pub fn new(
        sdk_key: &str,
        headers: Option<HashMap<String, String>>,
        options: Option<&StatsigOptions>,
    ) -> Self {
        Self::new_with_provider_scope(sdk_key, headers, options, ProviderScope::Shared)
    }

    /// Select provider ownership without exposing an SDK option or choosing a
    /// concrete provider here. Isolated built-in providers have independent pools.
    pub(crate) fn new_with_provider_scope(
        sdk_key: &str,
        headers: Option<HashMap<String, String>>,
        options: Option<&StatsigOptions>,
        scope: ProviderScope,
    ) -> Self {
        Self::new_with_transport(sdk_key, headers, options, || {
            #[cfg(not(feature = "custom_network_provider"))]
            if scope == ProviderScope::Shared
                && options.is_some_and(|opts| opts.log_event_connection_reuse == Some(true))
            {
                return RequestTransport::PooledConfigSync(get_network_provider());
            }
            RequestTransport::Provider(get_network_provider_with_scope(scope))
        })
    }

    pub(crate) fn with_sdk_headers(sdk_key: &str, options: &StatsigOptions) -> Self {
        let headers =
            StatsigMetadata::get_constant_request_headers(sdk_key, options.service_name.as_deref());
        Self::new(sdk_key, Some(headers), Some(options))
    }

    pub(crate) fn new_for_event_upload(
        sdk_key: &str,
        headers: Option<HashMap<String, String>>,
        options: Option<&StatsigOptions>,
    ) -> Self {
        #[cfg(not(feature = "custom_network_provider"))]
        if let Some(reuse) = options.and_then(|options| options.log_event_connection_reuse) {
            return Self::new_with_transport(sdk_key, headers, options, || {
                if reuse {
                    RequestTransport::PooledEventUpload
                } else {
                    RequestTransport::FreshEventUpload(
                        super::providers::get_reqwest_network_provider(),
                    )
                }
            });
        }

        Self::new(sdk_key, headers, options)
    }

    fn new_with_transport(
        sdk_key: &str,
        headers: Option<HashMap<String, String>>,
        options: Option<&StatsigOptions>,
        create_transport: impl FnOnce() -> RequestTransport,
    ) -> Self {
        let output_policy = crate::output_policy::OutputPolicy::from_options(options);
        let _output_scope = output_policy.enter();
        let transport = create_transport();
        let (disable_network, proxy_config, ca_cert_pem, log_event_connection_reuse) = options
            .map(|opts| {
                let ca_cert_pem = opts
                    .proxy_config
                    .as_ref()
                    .and_then(|cfg| cfg.ca_cert_path.as_ref())
                    .and_then(|path| {
                        if path.is_empty() {
                            return None;
                        }
                        match std::fs::read(path) {
                            Ok(bytes) => Some(bytes),
                            Err(e) => {
                                log_w!(
                                    TAG,
                                    "Failed to read proxy_config.ca_cert_path '{}': {}",
                                    path,
                                    e
                                );
                                None
                            }
                        }
                    });
                (
                    opts.disable_network.unwrap_or(false),
                    opts.proxy_config.clone(),
                    ca_cert_pem,
                    opts.log_event_connection_reuse.unwrap_or(true),
                )
            })
            .unwrap_or((false, None, None, true));

        let sdk_instance_id = options
            .map(|opts| opts.get_sdk_instance_id(sdk_key))
            .unwrap_or(sdk_key);

        NetworkClient {
            read_cooldowns: options
                .is_some_and(StatsigOptions::state_read_429_retry_enabled)
                .then(Box::default),
            output_policy,
            headers: headers.unwrap_or_default(),
            is_shutdown: Arc::new(AtomicBool::new(false)),
            shutdown_notify: Notify::new(),
            transport,
            ops_stats: OPS_STATS.get_for_instance_with_options(sdk_instance_id, options),
            disable_network,
            proxy_config,
            ca_cert_pem,
            silent_on_network_failure: false,
            disable_file_streaming: options
                .map(|opts| opts.disable_disk_access.unwrap_or(false))
                .unwrap_or(false),
            log_event_connection_reuse,
            loggable_sdk_key: get_loggable_sdk_key(sdk_key),
            http2_enabled: http2_enabled(options),
        }
    }

    pub(crate) fn shutdown_flag(&self) -> &Arc<AtomicBool> {
        &self.is_shutdown
    }

    pub(crate) fn shutdown_notified(&self) -> tokio::sync::futures::Notified<'_> {
        self.shutdown_notify.notified()
    }

    pub fn shutdown(&self) {
        self.is_shutdown.store(true, Ordering::SeqCst);
        self.shutdown_notify.notify_waiters();
    }

    pub async fn get(&self, request_args: RequestArgs) -> Result<Response, NetworkError> {
        self.make_request(HttpMethod::GET, request_args, None, false)
            .await
    }

    #[cfg(test)]
    pub(crate) async fn get_without_redirects(
        &self,
        request_args: RequestArgs,
    ) -> Result<Response, NetworkError> {
        self.make_request(HttpMethod::GET, request_args, None, true)
            .await
    }

    #[cfg(test)]
    pub(crate) async fn get_with_response_limit(
        &self,
        request_args: RequestArgs,
        max_response_bytes: u64,
    ) -> Result<Response, NetworkError> {
        self.make_request(
            HttpMethod::GET,
            request_args,
            Some(max_response_bytes),
            false,
        )
        .await
    }

    pub async fn post(
        &self,
        mut request_args: RequestArgs,
        body: Option<Vec<u8>>,
    ) -> Result<Response, NetworkError> {
        request_args.body = body;
        self.make_request(HttpMethod::POST, request_args, None, false)
            .await
    }

    pub(crate) fn read_retry_decision(
        &self,
        error: &StatsigErr,
        body_attempts: u32,
    ) -> RetryDecision {
        match error {
            StatsigErr::NetworkError(error) => self.network_retry_decision(error, body_attempts),
            StatsigErr::SerializationError(_) => RetryDecision::RetryUpTo(body_attempts),
            _ => RetryDecision::Stop,
        }
    }

    pub(crate) fn network_retry_decision(
        &self,
        error: &NetworkError,
        body_attempts: u32,
    ) -> RetryDecision {
        match error {
            // The send returns RequestFailed for a 429 only after recording its cooldown.
            NetworkError::RequestFailed(_, Some(429), _)
                if self.read_cooldowns.is_some()
                    && read_throttle::SINGLE_THROTTLE_ATTEMPT
                        .try_with(|_| ())
                        .is_err() =>
            {
                RetryDecision::RetryAfterCooldown
            }
            NetworkError::RequestFailed(_, status, _)
            | NetworkError::RetriesExhausted(_, status, ..) => match status {
                Some(code) if *code == 401 || NON_RETRY_CODES.contains(code) => RetryDecision::Stop,
                Some(200..=299) => RetryDecision::RetryUpTo(body_attempts),
                _ => RetryDecision::RetryUpTo(u32::MAX),
            },
            _ => RetryDecision::Stop,
        }
    }

    pub(crate) fn retry_executor(&self, policy: RetryPolicy) -> RetryExecutor<'_> {
        RetryExecutor {
            policy,
            deadline: INITIALIZATION_DEADLINE.try_with(|deadline| *deadline).ok(),
            shutdown: &self.is_shutdown,
            shutdown_notify: &self.shutdown_notify,
        }
    }

    pub(crate) fn log_fallback(&self, group: &'static str, allowed: bool) {
        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            if allowed {
                "state_read.fallback_attempt"
            } else {
                "state_read.fallback_suppressed"
            }
            .into(),
            1.0,
            Some(HashMap::from([("endpoint_group".into(), group.into())])),
        ));
    }

    async fn make_request(
        &self,
        method: HttpMethod,
        mut request_args: RequestArgs,
        max_response_bytes: Option<u64>,
        disable_redirects: bool,
    ) -> Result<Response, NetworkError> {
        self.prepare_request_args(&mut request_args);
        let mut executor = self.retry_executor(RetryPolicy {
            attempts: request_args.retries.saturating_add(1),
            jitter: false,
        });
        if let Some(shutdown) = request_args.is_shutdown.as_ref() {
            executor.shutdown = shutdown;
        }
        executor
            .run(
                |_, index| {
                    self.send_request_once(
                        method.clone(),
                        &request_args,
                        max_response_bytes,
                        disable_redirects,
                        None,
                        index,
                        request_args.retries,
                    )
                },
                |error| match error {
                    NetworkError::RetriesExhausted(..) => RetryDecision::RetryUpTo(u32::MAX),
                    _ => RetryDecision::Stop,
                },
                |_| false,
                || NetworkError::ShutdownError(request_args.url.clone()),
            )
            .await
    }

    pub(crate) async fn request_once(
        &self,
        method: HttpMethod,
        mut request_args: RequestArgs,
        max_response_bytes: Option<u64>,
        disable_redirects: bool,
        kind: ReadKind,
        attempt: u32,
    ) -> Result<Response, NetworkError> {
        let retries = request_args.retries;
        request_args.retries = 0;
        self.prepare_request_args(&mut request_args);
        let send = self.send_request_once(
            method,
            &request_args,
            max_response_bytes,
            disable_redirects,
            Some(kind),
            attempt,
            retries,
        );
        self.send_read(kind, &request_args, attempt, send).await
    }

    fn prepare_request_args(&self, request_args: &mut RequestArgs) {
        if self.disable_network {
            return;
        }
        request_args.populate_headers(self.headers.clone());

        request_args
            .disable_file_streaming
            .get_or_insert(self.disable_file_streaming);

        if request_args.ca_cert_pem.is_none() {
            request_args.ca_cert_pem = self.ca_cert_pem.clone();
        }

        if self.log_event_connection_reuse && !request_args.log_event_connection_reuse {
            request_args.log_event_connection_reuse = true;
        }

        // passing down proxy config through request args
        if let Some(proxy_config) = &self.proxy_config {
            request_args.proxy_config = Some(proxy_config.clone());
        }
    }

    // Keep the caller's retry budget for logging when state reads set provider retries to zero.
    #[allow(clippy::too_many_arguments)]
    async fn send_request_once(
        &self,
        method: HttpMethod,
        request_args: &RequestArgs,
        max_response_bytes: Option<u64>,
        disable_redirects: bool,
        read_kind: Option<ReadKind>,
        attempt: u32,
        retries: u32,
    ) -> Result<Response, NetworkError> {
        // An error response on either path could contain a reversible user ID.
        let membership = read_kind == Some(ReadKind::Membership);
        let redact_response_diagnostics = membership
            || (read_kind == Some(ReadKind::File)
                && request_args.id_list_file_id.as_deref().is_some_and(|id| {
                    id.starts_with(crate::id_lists_adapter::file_format::FILE_PREFIX)
                }));
        let disable_redirects = disable_redirects || redact_response_diagnostics;
        let state_read = read_kind.is_some() && !membership;
        self.output_policy
            .scope(async {
                let is_shutdown = request_args
                    .is_shutdown
                    .as_ref()
                    .unwrap_or(&self.is_shutdown);

                if self.disable_network {
                    log_d!(TAG, "Network is disabled, not making requests");
                    return Err(NetworkError::DisableNetworkOn(request_args.url.clone()));
                }

                let diagnostics_key = request_args
                    .diagnostics_key
                    .filter(|_| !self.ops_stats.remote_telemetry_disabled());
                if let Some(key) = diagnostics_key {
                    self.ops_stats.add_marker(
                        Marker::new(key, ActionType::Start, Some(StepType::NetworkRequest))
                            .with_attempt(attempt)
                            .with_url(request_args.url.clone()),
                        None,
                    );
                }
                // Retries, initialization deadlines and adapter shutdown can drop the
                // transport future before the detailed response marker is available.
                let pending_id_list = diagnostics_key
                    .filter(|key| matches!(key, KeyType::GetIDList | KeyType::GetIDListSources));
                let pending_marker = scopeguard::guard(pending_id_list, |pending| {
                    if let Some(key) = pending {
                        self.ops_stats.add_marker(
                            Marker::new(key, ActionType::End, Some(StepType::NetworkRequest))
                                .with_attempt(attempt)
                                .with_url(request_args.url.clone())
                                .with_is_success(false),
                            None,
                        );
                    }
                });
                if is_shutdown.load(Ordering::SeqCst) {
                    log_i!(TAG, "{}", SHUTDOWN_ERROR);
                    return Err(NetworkError::ShutdownError(request_args.url.clone()));
                }

                let request_start = Instant::now();
                let (mut response, response_size_limit_exceeded, response_limit_unsupported) = self
                    .transport
                    .send(NetworkRequest {
                        method: &method,
                        args: request_args,
                        prefer_http2: self.http2_enabled,
                        max_response_bytes,
                        disable_redirects,
                    })
                    .await
                    .ok_or_else(|| {
                        NetworkError::RequestFailed(
                            request_args.url.clone(),
                            None,
                            "Failed to get a NetworkProvider instance".to_string(),
                        )
                    })?;

                let status = response.status_code;
                let error_message = if redact_response_diagnostics {
                    // Status and the fixed route are sufficient for errors, logs and telemetry.
                    String::new()
                } else {
                    response.error.clone().unwrap_or_else(|| {
                        get_error_message_for_status(status, response.data.as_mut())
                    })
                };

                let public_headers = response
                    .data
                    .as_ref()
                    .filter(|_| !redact_response_diagnostics);
                let content_type =
                    public_headers.and_then(|data| data.get_header_ref("content-type"));

                log_d!(
                    TAG,
                    "Response url({}) status({:?}) content-type({:?})",
                    &request_args.url,
                    response.status_code,
                    content_type
                );

                // Keep existing unlimited request semantics unchanged. Limited blob
                // requests need body-read failures to enter retry handling instead
                // of accepting an empty successful response.
                let within_limit = !response_size_limit_exceeded && !response_limit_unsupported;
                // Only the dedicated delta endpoint uses 410 for an expired cursor.
                let recovery_status = read_kind == Some(ReadKind::SpecsRecovery)
                    && within_limit
                    && response.error.is_none()
                    && (status == Some(204)
                        || (request_args.deltas_enabled && status == Some(410)));
                let success = within_limit
                    && (200..300).contains(&status.unwrap_or(0))
                    && (!(state_read || max_response_bytes.is_some())
                        || recovery_status
                        || (response.error.is_none() && response.data.is_some()));
                if !response_limit_unsupported {
                    let duration_ms = request_start.elapsed().as_millis() as f64;
                    self.log_network_request_latency_to_ob(
                        request_args,
                        status,
                        success,
                        duration_ms,
                    );
                }

                if let Some(key) = diagnostics_key {
                    let sdk_region_str =
                        public_headers.and_then(|data| data.get_header_ref("x-statsig-region"));
                    let mut end_marker =
                        Marker::new(key, ActionType::End, Some(StepType::NetworkRequest))
                            .with_attempt(attempt)
                            .with_url(request_args.url.clone())
                            .with_is_success(success)
                            .with_content_type(content_type.cloned())
                            .with_sdk_region(sdk_region_str.cloned());

                    if let Some(status_code) = status {
                        end_marker = end_marker.with_status_code(status_code);
                    }

                    if !error_message.is_empty() {
                        end_marker = end_marker.with_error(HashMap::from([
                            ("name".into(), "NetworkError".into()),
                            ("message".into(), error_message.clone()),
                            (
                                "code".into(),
                                status.map_or_else(|| "None".into(), |code| code.to_string()),
                            ),
                        ]));
                    }

                    self.ops_stats.add_marker(end_marker, None);
                }

                scopeguard::ScopeGuard::into_inner(pending_marker);
                // Keep the HTTP status in diagnostics, but don't report cursor expiry as an SDK error.
                if success || recovery_status {
                    return Ok(response);
                }

                if !response_limit_unsupported
                    && read_throttle::verified_throttle(&response, || {
                        disable_redirects || self.transport.does_not_follow_redirects()
                    })
                {
                    return Err(NetworkError::RequestFailed(
                        request_args.url.clone(),
                        status,
                        error_message,
                    ));
                }

                // A non-2xx response can have an error body larger than the expected blob.
                // Keep the body bound, but preserve status-based retry behavior for those responses.
                let limited_response_failure_is_terminal = response_limit_unsupported
                    || (response_size_limit_exceeded
                        && status.is_none_or(|status| (200..300).contains(&status)));

                if limited_response_failure_is_terminal
                    || NON_RETRY_CODES.contains(&status.unwrap_or(0))
                    || (state_read && status == Some(401))
                {
                    let error = NetworkError::RequestNotRetryable(
                        request_args.url.clone(),
                        status,
                        error_message,
                    );
                    self.log_warning(&error, request_args);
                    return Err(error);
                }

                let error = NetworkError::RetriesExhausted(
                    request_args.url.clone(),
                    status,
                    attempt.saturating_add(1),
                    error_message,
                );
                if attempt >= retries {
                    self.log_warning(&error, request_args);
                } else {
                    log_i!(
                        TAG,
                        "Network request failed with status code {} (attempt {}/{}), will retry",
                        status.map_or_else(|| "unknown".to_string(), |s| s.to_string()),
                        attempt.saturating_add(1),
                        retries.saturating_add(1)
                    );
                }
                Err(error)
            })
            .await
    }

    pub fn mute_network_error_log(mut self) -> Self {
        self.silent_on_network_failure = true;
        self
    }

    // Logging helpers
    fn log_warning(&self, error: &NetworkError, args: &RequestArgs) {
        let exception = error.name();

        log_w!(TAG, "{}", error);
        if !self.silent_on_network_failure {
            let dedupe_key = (!self.ops_stats.remote_telemetry_disabled())
                .then(|| format!("{:?}", args.diagnostics_key));
            self.ops_stats.log_error(ErrorBoundaryEvent {
                tag: TAG.to_string(),
                exception: exception.to_string(),
                bypass_dedupe: false,
                info: sanitize_secret_key(&serde_json::to_string(error).unwrap_or_default()),
                dedupe_key,
                extra: Some(get_network_error_extra_tags(error, args)),
            });
        }
    }

    // ------------------------------------------------------------
    // Observability Logging Helpers (OB only) - START
    // ------------------------------------------------------------
    fn log_network_request_latency_to_ob(
        &self,
        request_args: &RequestArgs,
        status: Option<u16>,
        success: bool,
        duration_ms: f64,
    ) {
        let url = request_args.url.as_str();
        if !should_log_network_request_latency(url) {
            return;
        }

        let status_code = status
            .map(|code| code.to_string())
            .unwrap_or_else(|| "none".to_string());
        let tags = get_network_request_latency_tags(
            request_args,
            status_code,
            success,
            self.loggable_sdk_key.clone(),
        );

        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            NETWORK_REQUEST_LATENCY_METRIC.to_string(),
            duration_ms,
            Some(tags),
        ));
    }
}

fn get_network_error_extra_tags(
    error: &NetworkError,
    request_args: &RequestArgs,
) -> HashMap<String, String> {
    let (_, request_path) = get_source_service_and_request_path(&request_args.url);
    HashMap::from([
        (REQUEST_PATH_TAG.to_string(), request_path),
        (
            STATUS_CODE_TAG.to_string(),
            error
                .status_code()
                .map(|code| code.to_string())
                .unwrap_or_else(|| "none".to_string()),
        ),
    ])
}

fn get_network_request_latency_tags(
    request_args: &RequestArgs,
    status_code: String,
    success: bool,
    loggable_sdk_key: String,
) -> HashMap<String, String> {
    let (source_service, request_path) = get_source_service_and_request_path(&request_args.url);
    let mut tags = HashMap::from([
        (REQUEST_PATH_TAG.to_string(), request_path),
        (STATUS_CODE_TAG.to_string(), status_code),
        (IS_SUCCESS_TAG.to_string(), success.to_string()),
        (SDK_KEY_TAG.to_string(), loggable_sdk_key),
        (SOURCE_SERVICE_TAG.to_string(), source_service),
        (
            DELTAS_USED_TAG.to_string(),
            request_args.deltas_enabled.to_string(),
        ),
    ]);
    if let Some(id_list_file_id) = request_args
        .id_list_file_id
        .as_ref()
        .filter(|id| !id.is_empty())
    {
        tags.insert(ID_LIST_FILE_ID_TAG.to_string(), id_list_file_id.clone());
    }

    tags
}

#[cfg(test)]
fn get_request_path(url: &str) -> String {
    crate::networking::get_source_service_and_request_path(url).1
}

// ------------------------------------------------------------
// Observability Logging Helpers (OB only) - END
// ------------------------------------------------------------

fn get_error_message_for_status(
    status: Option<u16>,
    data: Option<&mut super::ResponseData>,
) -> String {
    if (200..300).contains(&status.unwrap_or(0)) {
        return String::new();
    }

    let mut message = String::new();
    if let Some(data) = data {
        let lossy_str = data.read_to_string().unwrap_or_default();
        if lossy_str.is_ascii() {
            message = lossy_str;
        }
    }

    let status_value = match status {
        Some(code) => code,
        None => return format!("HTTP Error None: {message}"),
    };

    let generic_message = match status_value {
        400 => "Bad Request",
        401 => "Unauthorized",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        406 => "Not Acceptable",
        408 => "Request Timeout",
        500 => "Internal Server Error",
        502 => "Bad Gateway",
        503 => "Service Unavailable",
        504 => "Gateway Timeout",
        0 => "Unknown Error",
        _ => return format!("HTTP Error {status_value}: {message}"),
    };

    if message.is_empty() {
        return generic_message.to_string();
    }

    format!("{generic_message}: {message}")
}

#[cfg(test)]
#[path = "__tests__/network_client_latency_tests.rs"]
mod latency_tests;

#[cfg(test)]
#[path = "__tests__/network_client_http2_tests.rs"]
mod http2_tests;

#[cfg(test)]
#[path = "__tests__/network_client_request_body_tests.rs"]
mod request_body_tests;

#[cfg(test)]
mod tests {
    use super::latency_tests::take_network_latencies;
    use super::{
        DELTAS_USED_TAG, ID_LIST_FILE_ID_TAG, NetworkClient, REQUEST_PATH_TAG, STATUS_CODE_TAG,
        get_network_error_extra_tags, get_network_request_latency_tags, get_request_path,
    };
    use crate::StatsigOptions;
    use crate::networking::{
        HttpMethod, NetworkError, NetworkProvider, RequestArgs, Response, ResponseData,
        ResponseLimitOutcome, get_source_service_and_request_path,
        should_log_network_request_latency,
    };
    use crate::observability::ops_stats::OpsStatsForInstance;
    use async_trait::async_trait;
    use std::sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    };

    struct RetryableBodyReadFailureProvider {
        attempts: AtomicUsize,
    }

    struct UnsupportedSuccessProvider {
        limited_calls: AtomicUsize,
    }

    #[async_trait]
    impl NetworkProvider for UnsupportedSuccessProvider {
        async fn send(&self, _method: &HttpMethod, _args: &RequestArgs) -> Response {
            panic!("unsupported limited requests must not fall back to send")
        }

        async fn send_with_response_limit(
            &self,
            _method: &HttpMethod,
            _args: &RequestArgs,
            _max_response_bytes: u64,
        ) -> ResponseLimitOutcome {
            self.limited_calls.fetch_add(1, Ordering::SeqCst);
            ResponseLimitOutcome::Unsupported(Response {
                status_code: Some(200),
                data: Some(ResponseData::from_bytes(b"looks-successful".to_vec())),
                error: None,
            })
        }
    }

    impl RetryableBodyReadFailureProvider {
        fn next_response(&self) -> Response {
            if self.attempts.fetch_add(1, Ordering::SeqCst) == 0 {
                return Response {
                    status_code: Some(200),
                    data: None,
                    error: Some("body read interrupted".to_string()),
                };
            }

            Response {
                status_code: Some(200),
                data: Some(ResponseData::from_bytes(b"ok".to_vec())),
                error: None,
            }
        }
    }

    #[async_trait]
    impl NetworkProvider for RetryableBodyReadFailureProvider {
        async fn send(&self, _method: &HttpMethod, _args: &RequestArgs) -> Response {
            self.next_response()
        }

        async fn send_with_response_limit(
            &self,
            _method: &HttpMethod,
            _args: &RequestArgs,
            _max_response_bytes: u64,
        ) -> ResponseLimitOutcome {
            ResponseLimitOutcome::Response(self.next_response())
        }
    }

    #[tokio::test]
    async fn retries_success_status_response_with_body_read_error() {
        let provider = Arc::new(RetryableBodyReadFailureProvider {
            attempts: AtomicUsize::new(0),
        });
        let network_provider: Arc<dyn NetworkProvider> = provider.clone();
        let mut client = NetworkClient::new("secret-test", None, None);
        client.set_network_provider_for_test(Arc::downgrade(&network_provider));
        client.ops_stats = Arc::new(OpsStatsForInstance::new());
        let mut metrics = client.ops_stats.subscribe_for_test();

        let response = client
            .get_with_response_limit(
                RequestArgs {
                    url: "https://statsigcdn.openai.com/v1/dynamic_config_value/retry".to_string(),
                    retries: 1,
                    ..RequestArgs::new()
                },
                1024,
            )
            .await
            .unwrap();

        assert!(response.data.is_some());
        assert_eq!(provider.attempts.load(Ordering::SeqCst), 2);
        let latencies = take_network_latencies(&mut metrics);
        assert_eq!(latencies.len(), 2);
        for (event, success) in latencies.iter().zip(["false", "true"]) {
            let tags = event.tags.as_ref().unwrap();
            assert_eq!(tags[STATUS_CODE_TAG], "200");
            assert_eq!(tags[super::IS_SUCCESS_TAG], success);
        }
    }

    #[tokio::test]
    async fn unsupported_response_limit_outcome_is_terminal_even_with_status_200() {
        let provider = Arc::new(UnsupportedSuccessProvider {
            limited_calls: AtomicUsize::new(0),
        });
        let network_provider: Arc<dyn NetworkProvider> = provider.clone();
        let mut client = NetworkClient::new("secret-test", None, None);
        client.set_network_provider_for_test(Arc::downgrade(&network_provider));

        let result = client
            .get_with_response_limit(
                RequestArgs {
                    url: "https://example.com/remote-value".to_string(),
                    retries: 2,
                    ..RequestArgs::new()
                },
                1024,
            )
            .await;

        assert!(matches!(
            result,
            Err(NetworkError::RequestNotRetryable(_, Some(200), _))
        ));
        assert_eq!(provider.limited_calls.load(Ordering::SeqCst), 1);
    }

    #[test]
    fn test_log_event_connection_reuse_defaults_to_true() {
        assert!(NetworkClient::new("secret-test", None, None).log_event_connection_reuse);
        assert!(
            NetworkClient::new("secret-test", None, Some(&StatsigOptions::default()))
                .log_event_connection_reuse
        );

        let options = StatsigOptions {
            log_event_connection_reuse: Some(false),
            ..StatsigOptions::default()
        };
        assert!(
            !NetworkClient::new("secret-test", None, Some(&options)).log_event_connection_reuse
        );
    }

    #[test]
    fn test_get_request_path_with_sample_urls() {
        for hash in ["a".repeat(64), "b".repeat(64)] {
            assert_eq!(
                get_request_path(&format!(
                    "https://statsigcdn.openai.com/v1/dynamic_config_value/{hash}?token=private#fragment"
                )),
                "/v1/dynamic_config_value"
            );
        }
        assert_eq!(
            get_request_path(
                "https://statsigcdn.openai.com/v1/download_id_list_file/3wHgh0FhoQH0p"
            ),
            "/v1/download_id_list_file"
        );
        assert_eq!(
            get_request_path(
                "https://statsigcdn.openai.com/v1/download_id_list_file/Q9mXcz7L1P43tRb8kV2dHyw%2FM6nJf0Ae5uTqsrC4Gp9KZ?foo=bar"
            ),
            "/v1/download_id_list_file"
        );
        assert_eq!(
            get_request_path("https://api.oaistatsig.com/v1/get_id_lists/secret-abcdef"),
            "/v1/get_id_lists"
        );
        assert_eq!(
            get_request_path(
                "https://statsigcdn.openai.com/v2/download_config_specs/secret-123456"
            ),
            "/v2/download_config_specs"
        );
        assert_eq!(
            get_request_path("https://api.oaistatsig.com/v1/log_event"),
            "/v1/log_event"
        );
    }

    #[test]
    fn test_should_log_network_request_latency_for_supported_endpoints() {
        assert!(should_log_network_request_latency(
            "http://statsig-forward-proxy/v1/dynamic_config_value/blob-sha"
        ));
        assert!(!should_log_network_request_latency(
            "https://statsigcdn.openai.com/v1/dynamic_config_values/blob-sha"
        ));
        assert!(!should_log_network_request_latency(
            "https://statsigcdn.openai.com/unknown?path=/v1/dynamic_config_value/blob-sha"
        ));
        assert!(should_log_network_request_latency(
            "https://api.oaistatsig.com/v1/log_event"
        ));
        assert!(!should_log_network_request_latency(
            "https://api.oaistatsig.com/v1/sdk_exception"
        ));
        assert!(should_log_network_request_latency(
            "https://api.oaistatsig.com/v1/get_id_lists/secret-abcdef"
        ));
        assert!(should_log_network_request_latency(
            "https://statsigcdn.openai.com/v2/download_config_specs/secret-123456"
        ));
        assert!(should_log_network_request_latency(
            "https://statsigcdn.openai.com/v1/download_id_list_file/3wHgh0FhoQH0p"
        ));
    }

    #[test]
    fn test_get_source_service_and_request_path() {
        let (source_service, request_path) = get_source_service_and_request_path(
            "http://127.0.0.1:12345/mock-uuid/v2/download_config_specs/secret-key.json?x=1",
        );
        assert_eq!(source_service, "http://127.0.0.1:12345/mock-uuid");
        assert_eq!(request_path, "/v2/download_config_specs");

        for endpoint in ["dynamic_config_value", "download_config_specs"] {
            let (source_service, request_path) = get_source_service_and_request_path(&format!(
                "https://user:password@statsig-forward-proxy/proxy/v1/{endpoint}/blob-sha?token=private#fragment"
            ));
            assert_eq!(source_service, "https://statsig-forward-proxy/proxy");
            assert_eq!(request_path, format!("/v1/{endpoint}"));
        }
    }

    #[test]
    fn test_network_latency_tags_include_id_list_file_id_only_when_present() {
        let mut request_args = RequestArgs {
            url: "https://statsigcdn.openai.com/v1/download_id_list_file/file-123".to_string(),
            id_list_file_id: Some("file-123".to_string()),
            ..RequestArgs::new()
        };

        let tags = get_network_request_latency_tags(
            &request_args,
            "200".to_string(),
            true,
            "client-key-123".to_string(),
        );
        assert_eq!(tags.get(ID_LIST_FILE_ID_TAG), Some(&"file-123".to_string()));
        assert_eq!(tags.get(DELTAS_USED_TAG), Some(&"false".to_string()));
        assert_eq!(
            tags.get(REQUEST_PATH_TAG),
            Some(&"/v1/download_id_list_file".to_string())
        );

        request_args.id_list_file_id = Some(String::new());
        request_args.deltas_enabled = true;
        let tags_without_id = get_network_request_latency_tags(
            &request_args,
            "200".to_string(),
            true,
            "client-key-123".to_string(),
        );
        assert!(!tags_without_id.contains_key(ID_LIST_FILE_ID_TAG));
        assert_eq!(
            tags_without_id.get(DELTAS_USED_TAG),
            Some(&"true".to_string())
        );
    }

    #[test]
    fn test_network_error_extra_tags_include_request_path_and_status_code() {
        let request_args = RequestArgs {
            url: "https://prodregistryv2.org/v1/log_event".to_string(),
            ..RequestArgs::new()
        };
        let error = NetworkError::RequestNotRetryable(
            request_args.url.clone(),
            Some(429),
            "Too Many Requests".to_string(),
        );

        let tags = get_network_error_extra_tags(&error, &request_args);

        assert_eq!(
            tags.get(REQUEST_PATH_TAG),
            Some(&"/v1/log_event".to_string())
        );
        assert_eq!(tags.get(STATUS_CODE_TAG), Some(&"429".to_string()));
    }
}

#[cfg(test)]
#[path = "__tests__/network_client_error_redaction_tests.rs"]
mod error_redaction_tests;
