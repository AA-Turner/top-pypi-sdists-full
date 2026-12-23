use crate::specs_response::parse_options::SpecsResponseParseOptions;
use std::collections::HashMap;
use std::sync::{Arc, OnceLock, atomic::AtomicBool};
use std::time::{Duration, Instant};

use dashmap::DashMap;
use tokio::time::timeout;

use crate::StatsigErr;
use crate::interned_values::interned_store::MmapProjectId;
use crate::networking::{NetworkClient, ResponseData};
use crate::observability::ops_stats::OpsStatsForInstance;
use crate::specs_adapter::SpecsSyncTrigger;
use crate::specs_adapter::response_format::{
    SpecsResponseFormat, get_specs_response_format, is_legacy_json_no_update_under_protobuf_headers,
};
use crate::specs_response::proto_specs::VerifiedRemoteConfigValues;
use crate::specs_response::spec_types::{SpecsResponseFull, UnavailableValues};

#[cfg(feature = "remote_config_batch_sha256")]
mod batch_sha256;
mod download;
mod errors;
pub(crate) mod init_failures;
mod json;
mod metadata;
#[cfg(all(
    feature = "remote_config_openssl",
    target_os = "linux",
    target_arch = "x86_64"
))]
mod openssl_sha256;
mod partial;
pub(crate) use partial::{
    IncompleteBlobConfigs, PartialBlobRefresh, PendingBlobProofs, limit_pending_proofs,
};
mod protobuf;
mod telemetry;
mod verified_values;

use download::{
    GLOBAL_RESPONSE_HYDRATION_BUDGET, MAX_ACTIVE_RESPONSE_RESERVATION_BYTES,
    ResponseHydrationBudget, SharedDownload, SharedDownloadKey,
};
use errors::HydrationTimeoutStep;
use telemetry::{HydrationOutcome, HydrationResult};

pub(crate) use download::DOWNLOAD_CONCURRENCY;
pub(crate) use errors::HydrationFailureReason;
pub(crate) use errors::unsupported_entity_error;
pub(crate) use json::HydratedJsonStoreUpdate;
pub(crate) use protobuf::{
    ProtobufHydrationSession, ResolvedSpecValues, declares_unsupported_remote_metadata,
    protobuf_spec_has_remote_metadata as protobuf_spec_bytes_have_remote_metadata,
    protobuf_top_level_has_hydrated_sidecar_provenance,
    remote_metadata_marker_without_metadata_error, rewrite_decoded_dynamic_config_envelope,
    rewrite_top_level_envelope, rewrite_top_level_envelope_with_remote_metadata,
};
pub(crate) use telemetry::HydrationPhase;
pub(crate) use verified_values::{
    MmapRemoteValueProof, PublishedValueIndex, VerifiedRemoteValue, VerifiedRemoteValues,
};

const TAG: &str = "RemoteConfigValueHydrator";
const HYDRATION_TIMEOUT: Duration = Duration::from_secs(30);
// Finish failed cold-start downloads before the caller's initialization timer
// so the remaining snapshot can still be parsed and published.
const COLD_START_PUBLICATION_RESERVE: Duration = Duration::from_millis(100);

fn cold_start_hydration_deadline(started_at: Instant, timeout: Duration) -> tokio::time::Instant {
    let session_deadline = tokio::time::Instant::from_std(started_at + timeout);
    crate::networking::retry::INITIALIZATION_DEADLINE
        .try_with(|deadline| {
            let budget = deadline.saturating_duration_since(started_at.into());
            session_deadline.min(*deadline - COLD_START_PUBLICATION_RESERVE.min(budget / 4))
        })
        .unwrap_or(session_deadline)
}

pub(crate) struct PartialHydration {
    pub(crate) unavailable: UnavailableValues,
    pub(crate) failed_blobs: HashMap<String, HydrationFailureReason>,
    pub(crate) overlay: Option<Box<crate::spec_store::FullBlobOverlay>>,
}

impl PartialHydration {
    pub(crate) fn from_failures(
        unavailable: UnavailableValues,
        failed_blobs: HashMap<String, HydrationFailureReason>,
        needs_sidecar_retry: bool,
    ) -> Option<Self> {
        (needs_sidecar_retry || !failed_blobs.is_empty()).then_some(Self {
            unavailable,
            failed_blobs,
            overlay: None,
        })
    }
}

/// A writer can prepare its local index before starting the hydration deadline.
/// This is only a hint. Hydration still validates every reference.
pub(crate) fn full_response_may_have_remote_values(
    data: &mut ResponseData,
) -> Result<bool, StatsigErr> {
    if crate::specs_response::proto_compression::is_protobuf_response(data) {
        protobuf::full_response_has_remote_marker(data)
    } else {
        json::response_may_contain_remote_metadata(data)
    }
}

/// Shared settings for hydrating a store update. Source URL and project scope
/// are required; telemetry tagging and additional output are opt-in.
#[derive(Clone, Copy)]
pub(crate) struct StoreHydrationOptions<'a> {
    pub(crate) source_url: &'a str,
    pub(crate) json_snapshot: Option<&'a Arc<SpecsResponseFull>>,
    pub(crate) published_values: Option<&'a PublishedValueIndex<'a>>,
    pub(crate) pending_proofs: PendingBlobProofs<'a>,
    pub(crate) mmap_project_id: MmapProjectId,
    pub(crate) sync_trigger: Option<SpecsSyncTrigger>,
    pub(crate) parse_options: SpecsResponseParseOptions,
    pub(crate) capture_data_store_bytes: bool,
    pub(crate) allow_partial_full_response: bool,
}

impl<'a> StoreHydrationOptions<'a> {
    pub(crate) fn with_lazy_dynamic_configs(mut self, enabled: bool) -> Self {
        self.parse_options = self.parse_options.with_lazy_dynamic_configs(enabled);
        self
    }

    pub(crate) fn new(source_url: &'a str, mmap_project_id: MmapProjectId) -> Self {
        Self {
            source_url,
            json_snapshot: None,
            published_values: None,
            pending_proofs: PendingBlobProofs::default(),
            mmap_project_id,
            sync_trigger: None,
            parse_options: SpecsResponseParseOptions::default(),
            capture_data_store_bytes: false,
            allow_partial_full_response: false,
        }
    }

    pub(crate) fn with_sync_trigger(mut self, sync_trigger: Option<SpecsSyncTrigger>) -> Self {
        self.sync_trigger = sync_trigger;
        self
    }

    pub(crate) fn with_parse_options(mut self, options: SpecsResponseParseOptions) -> Self {
        self.parse_options = options;
        self
    }

    pub(crate) fn with_data_store_capture(mut self, capture: bool) -> Self {
        self.capture_data_store_bytes = capture;
        self
    }

    pub(crate) fn with_partial_full_response(mut self, enabled: bool) -> Self {
        self.allow_partial_full_response = enabled;
        self
    }
}

/// Hydrates blob-backed dynamic config values in a DCS response before the
/// response is parsed or published.
pub(crate) struct RemoteConfigValueHydrator {
    network: Arc<NetworkClient>,
    ops_stats: Arc<OpsStatsForInstance>,
    in_flight: OnceLock<DashMap<SharedDownloadKey, Arc<SharedDownload>>>,
    response_budget: Arc<ResponseHydrationBudget>,
    hydration_timeout: Duration,
    download_concurrency: usize,
    #[cfg(feature = "remote_config_batch_sha256")]
    hash_batch: Option<batch_sha256::HashBatch>,
    parallel_verification: bool,
    defer_lazy_dynamic_configs: bool,
    // Enabled by the opt-in lazy resolver; ordinary eager hydration keeps its
    // existing retry timing. This controls HTTP retries, not config cooldowns.
    retry_jitter: bool,
}

impl RemoteConfigValueHydrator {
    pub(crate) fn with_retry_jitter(mut self) -> Self {
        self.retry_jitter = true;
        self
    }

    pub(crate) fn configure_verification(&mut self, options: &crate::StatsigOptions) {
        let flags = options.experimental_flags.as_ref();
        self.parallel_verification =
            flags.is_some_and(|flags| flags.contains("parallel_remote_value_verification"));
        #[cfg(feature = "remote_config_batch_sha256")]
        {
            self.hash_batch = flags
                .is_some_and(|flags| flags.contains("remote_config_batch_sha256"))
                .then(batch_sha256::HashBatch::new);
        }
    }

    pub(crate) fn with_options(mut self, options: &crate::StatsigOptions) -> Self {
        self.configure_verification(options);
        self.defer_lazy_dynamic_configs = options.lazy_dynamic_configs_enabled();
        if let Some(values) = options.dynamic_values {
            let concurrency = values.download_concurrency.unwrap_or(DOWNLOAD_CONCURRENCY);
            let timeout = values
                .hydration_timeout_ms
                .map(Duration::from_millis)
                .unwrap_or(HYDRATION_TIMEOUT);
            if (1..=download::MAX_DOWNLOAD_CONCURRENCY).contains(&concurrency)
                && !timeout.is_zero()
                && timeout <= Duration::from_secs(60)
            {
                self.download_concurrency = concurrency;
                self.hydration_timeout = timeout;
            } else {
                crate::log_w!(
                    TAG,
                    "Invalid dynamic_values options. Using default hydration limits."
                );
            }
        }
        self
    }

    pub(crate) fn new_with_ops_stats(
        network: Arc<NetworkClient>,
        ops_stats: Arc<OpsStatsForInstance>,
    ) -> Self {
        Self {
            network,
            ops_stats,
            in_flight: OnceLock::new(),
            hydration_timeout: HYDRATION_TIMEOUT,
            download_concurrency: DOWNLOAD_CONCURRENCY,
            #[cfg(feature = "remote_config_batch_sha256")]
            hash_batch: None,
            parallel_verification: false,
            defer_lazy_dynamic_configs: false,
            retry_jitter: false,
            response_budget: Arc::clone(GLOBAL_RESPONSE_HYDRATION_BUDGET.get_or_init(|| {
                Arc::new(ResponseHydrationBudget::new(
                    MAX_ACTIVE_RESPONSE_RESERVATION_BYTES / 2,
                ))
            })),
        }
    }

    #[cfg(test)]
    pub(crate) fn begin_protobuf_hydration<'a>(
        &'a self,
        source_url: &'a str,
    ) -> ProtobufHydrationSession<'a> {
        self.begin_protobuf_hydration_with_trigger(source_url, None)
    }

    pub(crate) fn begin_protobuf_hydration_with_trigger<'a>(
        &'a self,
        source_url: &'a str,
        sync_trigger: Option<SpecsSyncTrigger>,
    ) -> ProtobufHydrationSession<'a> {
        protobuf::begin_session(self, source_url, sync_trigger)
    }

    /// Build a candidate JSON snapshot using provenance from the same immutable
    /// store base. The store must reject publication if that base has changed.
    /// `None` means hydration was not needed; the caller should parse normally.
    pub(crate) async fn prepare_json_store_update(
        &self,
        data: &mut ResponseData,
        options: StoreHydrationOptions<'_>,
        current_verified_values: &VerifiedRemoteConfigValues,
        response_has_updates: Option<&AtomicBool>,
    ) -> Result<Option<HydratedJsonStoreUpdate>, StatsigErr> {
        let started_at = Instant::now();
        let mut hydration_result = HydrationResult::new_with_trigger(self, options.sync_trigger);
        let result = json::hydrate_response_for_store(
            self,
            data,
            options,
            current_verified_values,
            response_has_updates,
            &mut hydration_result,
        )
        .await;
        hydration_result.finish(result.as_ref().map(|_| ()));
        match &result {
            Ok(Some(update)) => hydration_result.log_hydration_outcome(
                started_at,
                if update
                    .partial_hydration
                    .as_ref()
                    .is_some_and(|repair| !repair.failed_blobs.is_empty())
                {
                    HydrationOutcome::Degraded
                } else {
                    HydrationOutcome::Success
                },
            ),
            Ok(None) => {}
            Err(_) => hydration_result.log_hydration_outcome(started_at, HydrationOutcome::Failure),
        }
        result
    }

    /// Rewrites any remote-backed values in data to their verified JSON
    /// values. Callers must preserve DCS response headers so protobuf payloads
    /// can be detected, and source_url must be the trusted DCS origin used
    /// to resolve relative remote-value paths.
    pub(crate) async fn hydrate_response(
        &self,
        data: &mut ResponseData,
        source_url: &str,
    ) -> Result<(), StatsigErr> {
        self.hydrate_response_with_trigger(data, source_url, None)
            .await
    }

    pub(crate) async fn hydrate_response_with_trigger(
        &self,
        data: &mut ResponseData,
        source_url: &str,
        sync_trigger: Option<SpecsSyncTrigger>,
    ) -> Result<(), StatsigErr> {
        // Some legacy DCS responses keep statsig-br headers around a JSON
        // no-update body. Preserve those bytes instead of probing protobuf.
        if is_legacy_json_no_update_under_protobuf_headers(data)? {
            return Ok(());
        }

        let started_at = Instant::now();
        let mut hydration_result = HydrationResult::new_with_trigger(self, sync_trigger);
        let result = timeout(
            self.hydration_timeout,
            self.hydrate_response_within_timeout(data, source_url, &mut hydration_result),
        )
        .await
        .map_err(|_| self.total_timeout_error(started_at, HydrationTimeoutStep::Response))
        .and_then(|result| result);

        hydration_result.finish(result.as_ref().map(|_| ()));

        match result {
            Ok(false) => Ok(()),
            Ok(true) => {
                hydration_result.log_hydration_outcome(started_at, HydrationOutcome::Success);
                Ok(())
            }
            Err(error) => {
                hydration_result.log_hydration_outcome(started_at, HydrationOutcome::Failure);
                Err(error)
            }
        }
    }

    async fn hydrate_response_within_timeout(
        &self,
        data: &mut ResponseData,
        source_url: &str,
        hydration_result: &mut HydrationResult<'_>,
    ) -> Result<bool, StatsigErr> {
        if get_specs_response_format(data) == SpecsResponseFormat::Protobuf {
            protobuf::hydrate_response(self, data, source_url, hydration_result).await
        } else {
            json::hydrate_response(self, data, source_url, hydration_result).await
        }
    }
}

#[cfg(test)]
use json::{RawJsonObject, apply_json_hydration, response_may_contain_remote_metadata};
#[cfg(test)]
use protobuf::{
    append_length_delimited_field, decode_protobuf_envelope, encode_delimited_message,
    parse_protobuf_envelopes, parse_raw_protobuf_fields, protobuf_spec_has_remote_metadata,
    serialize_protobuf_envelopes,
};

#[cfg(test)]
#[path = "../__tests__/remote_config_value_hydrator_tests.rs"]
mod tests;

#[cfg(test)]
#[path = "__tests__/mmap_writer_hydration_order_tests.rs"]
mod mmap_writer_hydration_order_tests;

#[cfg(test)]
#[path = "__tests__/body_lifetime_tests.rs"]
mod body_lifetime_tests;
