pub(super) use crate::hashing::lowercase_hex;
use crate::networking::retry::RetryPolicy;
use crate::networking::{HttpMethod, NetworkError, ReadKind};
use std::collections::HashMap;
use std::io::Read;
use std::sync::{
    Arc, OnceLock,
    atomic::{AtomicUsize, Ordering},
};
use std::time::Instant;

use dashmap::DashMap;
use futures::{StreamExt, TryStreamExt, stream};
use parking_lot::Mutex;
use serde_json::value::RawValue;
use sha2::{Digest, Sha256};
use tokio::sync::{OnceCell, OwnedSemaphorePermit, Semaphore, SemaphorePermit, TryAcquireError};

use crate::StatsigErr;
use crate::networking::{RequestArgs, ResponseData};

use super::RemoteConfigValueHydrator;
use super::errors::{HydrationFailureReason, HydrationTimeoutStep, hydration_error};
use super::metadata::{
    MAX_REMOTE_VALUE_BYTES, RemoteCompression, RemoteConfigValueMetadata, RemoteContentType,
    RemoteValueReference, Sha256Digest,
};
use super::telemetry::HydrationPhase;

pub(super) const MAX_IN_FLIGHT_HYDRATION_BYTES: usize = 64 * 1024 * 1024;
// Split response reservations into admission and expansion pools so small
// streaming responses do not each consume an entire concurrency window.
pub(super) const MAX_ACTIVE_RESPONSE_RESERVATION_BYTES: usize = MAX_IN_FLIGHT_HYDRATION_BYTES * 2;
pub(crate) const DOWNLOAD_CONCURRENCY: usize = 8;
const PARALLEL_VERIFICATION_MIN_BYTES: usize = 128 * 1024;
static GLOBAL_VERIFICATION_SLOTS: Semaphore = Semaphore::const_new(2);
type DownloadPermits = (SemaphorePermit<'static>, SemaphorePermit<'static>);

const DOWNLOAD_RETRIES: u32 = 2;
const DOWNLOAD_TIMEOUT_MS: u64 = 3_000;

pub(super) const MAX_DOWNLOAD_CONCURRENCY: usize = 2 * DOWNLOAD_CONCURRENCY;
static GLOBAL_DOWNLOAD_SLOTS: Semaphore = Semaphore::const_new(MAX_DOWNLOAD_CONCURRENCY);
static GLOBAL_DOWNLOAD_BYTES: Semaphore = Semaphore::const_new(MAX_IN_FLIGHT_HYDRATION_BYTES);
pub(super) static GLOBAL_RESPONSE_HYDRATION_BUDGET: OnceLock<Arc<ResponseHydrationBudget>> =
    OnceLock::new();

#[derive(Clone, Debug, Eq, Hash, PartialEq)]
pub(super) struct SharedDownloadKey {
    download_url: String,
    sha256: Sha256Digest,
    byte_length: u64,
    content_type: RemoteContentType,
    compression: RemoteCompression,
}

impl SharedDownloadKey {
    fn from_reference(reference: &RemoteValueReference) -> Self {
        Self {
            download_url: reference.download_url.as_str().to_string(),
            sha256: reference.metadata.sha256.clone(),
            byte_length: reference.metadata.byte_length,
            content_type: reference.metadata.content_type,
            compression: reference.metadata.compression,
        }
    }
}

/// Original, immutable wire bytes that passed all verification checks, including the
/// complete RawValue parse. Never construct this from a reserialized sidecar.
#[derive(Clone, Debug)]
pub(super) struct VerifiedBody(Arc<Vec<u8>>);

impl VerifiedBody {
    pub(super) fn bytes(&self) -> &Arc<Vec<u8>> {
        &self.0
    }

    // Verify the whole batch before admitting any seeds. Moving the original
    // Arcs into the iterator preserves atomicity without buffering a second map.
    pub(super) fn verify_seeds(
        values: HashMap<String, Arc<Vec<u8>>>,
        references: &HashMap<String, RemoteValueReference>,
        failures: &HashMap<String, HydrationFailureReason>,
    ) -> Option<impl Iterator<Item = (String, Self)> + use<>> {
        if values.is_empty() {
            return None;
        }
        for (sha, bytes) in &values {
            if failures.contains_key(sha) {
                return None;
            }
            let meta = &references.get(sha)?.metadata;
            verify_body(bytes, meta, meta.content_type.as_str()).ok()?;
        }
        Some(values.into_iter().map(|(sha, bytes)| (sha, Self(bytes))))
    }

    #[cfg(test)]
    pub(super) fn for_test(bytes: &[u8], metadata: &RemoteConfigValueMetadata) -> Self {
        verify_body(bytes, metadata, "application/json").unwrap();
        Self(Arc::new(bytes.to_vec()))
    }
}

// Wire-only hydration still consumes the original bytes.
impl From<VerifiedBody> for Arc<Vec<u8>> {
    fn from(body: VerifiedBody) -> Self {
        body.0
    }
}

#[derive(Default)]
pub(super) struct SharedDownload {
    result: OnceCell<Result<VerifiedBody, StatsigErr>>,
    pub(super) waiters: AtomicUsize,
}

struct SharedDownloadWaiter<'hydrator> {
    hydrator: &'hydrator RemoteConfigValueHydrator,
    key: SharedDownloadKey,
    download: Arc<SharedDownload>,
}

impl Drop for SharedDownloadWaiter<'_> {
    fn drop(&mut self) {
        if self.download.waiters.fetch_sub(1, Ordering::AcqRel) == 1 {
            self.hydrator
                .in_flight_downloads()
                .remove_if(&self.key, |_, active| {
                    Arc::ptr_eq(active, &self.download)
                        && active.waiters.load(Ordering::Acquire) == 0
                });
        }
    }
}

pub(super) struct ResponseHydrationBudget {
    pub(super) bytes: Arc<Semaphore>,
    pub(super) expansion: Arc<Semaphore>,
    pub(super) capacity: usize,
}

impl ResponseHydrationBudget {
    pub(super) fn new(capacity: usize) -> Self {
        Self {
            bytes: Arc::new(Semaphore::new(capacity)),
            expansion: Arc::new(Semaphore::new(capacity)),
            capacity,
        }
    }

    fn reservation_size(&self, bytes: u64) -> Result<u32, StatsigErr> {
        let requested = u32::try_from(bytes.min(self.capacity as u64).max(1))
            .ok()
            .filter(|requested| {
                *requested as usize <= MAX_IN_FLIGHT_HYDRATION_BYTES
                    && *requested as usize <= self.capacity
            })
            .ok_or_else(|| {
                hydration_error(
                    HydrationFailureReason::TotalBytesExceeded,
                    "remote value response exceeded the process hydration byte budget",
                )
            })?;
        Ok(requested)
    }

    pub(super) async fn reserve(&self, bytes: u64) -> Result<OwnedSemaphorePermit, StatsigErr> {
        self.reserve_from(&self.bytes, bytes).await
    }

    pub(super) async fn reserve_expansion(
        &self,
        bytes: u64,
    ) -> Result<OwnedSemaphorePermit, StatsigErr> {
        self.reserve_from(&self.expansion, bytes).await
    }

    async fn reserve_from(
        &self,
        pool: &Arc<Semaphore>,
        bytes: u64,
    ) -> Result<OwnedSemaphorePermit, StatsigErr> {
        let requested = self.reservation_size(bytes)?;
        Arc::clone(pool)
            .acquire_many_owned(requested)
            .await
            .map_err(|_| {
                hydration_error(
                    HydrationFailureReason::DownloadFailed,
                    "remote value response byte budget is unavailable",
                )
            })
    }

    pub(super) fn try_reserve(
        &self,
        bytes: u64,
    ) -> Result<Option<OwnedSemaphorePermit>, StatsigErr> {
        self.try_reserve_from(&self.bytes, bytes)
    }

    pub(super) fn try_reserve_expansion(
        &self,
        bytes: u64,
    ) -> Result<Option<OwnedSemaphorePermit>, StatsigErr> {
        self.try_reserve_from(&self.expansion, bytes)
    }

    fn try_reserve_from(
        &self,
        pool: &Arc<Semaphore>,
        bytes: u64,
    ) -> Result<Option<OwnedSemaphorePermit>, StatsigErr> {
        let requested = self.reservation_size(bytes)?;
        match Arc::clone(pool).try_acquire_many_owned(requested) {
            Ok(permit) => Ok(Some(permit)),
            Err(TryAcquireError::NoPermits) => Ok(None),
            Err(TryAcquireError::Closed) => Err(hydration_error(
                HydrationFailureReason::DownloadFailed,
                "remote value response byte budget is unavailable",
            )),
        }
    }
}

impl RemoteConfigValueHydrator {
    pub(super) fn in_flight_downloads(&self) -> &DashMap<SharedDownloadKey, Arc<SharedDownload>> {
        self.in_flight.get_or_init(DashMap::new)
    }

    pub(super) async fn reserve_response_bytes(
        &self,
        bytes: u64,
    ) -> Result<OwnedSemaphorePermit, StatsigErr> {
        let started_at = Instant::now();
        let result = self.response_budget.reserve(bytes).await;
        self.log_phase_latency(started_at.elapsed(), HydrationPhase::ResponsePermit);
        result
    }

    pub(super) fn try_reserve_response_bytes(
        &self,
        bytes: u64,
    ) -> Result<Option<OwnedSemaphorePermit>, StatsigErr> {
        self.response_budget.try_reserve(bytes)
    }

    pub(super) async fn reserve_response_expansion_bytes(
        &self,
        bytes: u64,
    ) -> Result<OwnedSemaphorePermit, StatsigErr> {
        let started_at = Instant::now();
        let result = self.response_budget.reserve_expansion(bytes).await;
        self.log_phase_latency(
            started_at.elapsed(),
            HydrationPhase::ResponseExpansionPermit,
        );
        result
    }

    pub(super) fn try_reserve_response_expansion_bytes(
        &self,
        bytes: u64,
    ) -> Result<Option<OwnedSemaphorePermit>, StatsigErr> {
        self.response_budget.try_reserve_expansion(bytes)
    }

    pub(super) async fn download_all<T: From<VerifiedBody>>(
        &self,
        references: impl IntoIterator<Item = RemoteValueReference>,
    ) -> Result<HashMap<String, T>, StatsigErr> {
        let started_at = Instant::now();
        let result = stream::iter(references.into_iter().map(|reference| async move {
            let sha256 = reference.metadata.sha256.to_string();
            let value = self.download_one(&reference, None).await?;
            Ok::<_, StatsigErr>((sha256, T::from(value)))
        }))
        .buffer_unordered(self.download_concurrency)
        .try_collect::<HashMap<_, _>>()
        .await;
        self.log_phase_latency(started_at.elapsed(), HydrationPhase::DownloadWait);
        result
    }

    pub(super) async fn download_all_allowing_fallback(
        &self,
        references: impl IntoIterator<Item = RemoteValueReference>,
        partial_results_deadline: Option<tokio::time::Instant>,
    ) -> Result<
        (
            HashMap<String, VerifiedBody>,
            HashMap<String, HydrationFailureReason>,
        ),
        StatsigErr,
    > {
        let Some(deadline) = partial_results_deadline else {
            return self
                .download_all(references)
                .await
                .map(|bodies| (bodies, HashMap::new()));
        };

        let started_at = Instant::now();
        let mut downloads = stream::iter(references.into_iter().map(|reference| async move {
            let sha256 = reference.metadata.sha256.to_string();
            let result =
                tokio::time::timeout_at(deadline, self.download_one(&reference, Some(deadline)))
                    .await
                    .unwrap_or_else(|_| {
                        Err(self
                            .total_timeout_error(started_at, HydrationTimeoutStep::DownloadWait))
                    });
            (sha256, result)
        }))
        .buffer_unordered(self.download_concurrency);
        let mut bodies = HashMap::new();
        let mut failures = HashMap::new();
        while let Some((sha256, result)) = downloads.next().await {
            match result {
                Ok(body) => {
                    bodies.insert(sha256, body);
                }
                Err(error) => {
                    let reason = HydrationFailureReason::recoverable(&error).ok_or(error)?;
                    failures.insert(sha256, reason);
                }
            }
        }
        self.log_phase_latency(started_at.elapsed(), HydrationPhase::DownloadWait);
        Ok((bodies, failures))
    }

    pub(super) async fn download_one(
        &self,
        reference: &RemoteValueReference,
        deadline: Option<tokio::time::Instant>,
    ) -> Result<VerifiedBody, StatsigErr> {
        let key = SharedDownloadKey::from_reference(reference);
        let download = {
            let active = self
                .in_flight_downloads()
                .entry(key.clone())
                .or_insert_with(|| Arc::new(SharedDownload::default()));
            let download = Arc::clone(active.value());
            download.waiters.fetch_add(1, Ordering::AcqRel);
            download
        };
        let _waiter = SharedDownloadWaiter {
            hydrator: self,
            key,
            download: Arc::clone(&download),
        };

        download
            .result
            .get_or_try_init(|| async {
                // A caller deadline must not become the shared result for a later waiter.
                match self.download_one_uncached(reference, deadline).await {
                    Err(e)
                        if HydrationFailureReason::from_error(&e)
                            == Some(HydrationFailureReason::TotalTimeout) =>
                    {
                        Err(e)
                    }
                    shared => Ok(shared),
                }
            })
            .await?
            .clone()
    }

    async fn download_one_uncached(
        &self,
        reference: &RemoteValueReference,
        deadline: Option<tokio::time::Instant>,
    ) -> Result<VerifiedBody, StatsigErr> {
        let requested_bytes = u32::try_from(reference.metadata.byte_length)
            .ok()
            .filter(|bytes| *bytes as usize <= MAX_REMOTE_VALUE_BYTES)
            .ok_or_else(|| {
                hydration_error(
                    HydrationFailureReason::TotalBytesExceeded,
                    &format!(
                        "remote value {} exceeded the process hydration byte budget",
                        reference.metadata.sha256
                    ),
                )
            })?;
        let queued_at = Instant::now();
        // One FIFO queue. Two permits per ordinary download preserve the global
        // limit of eight. Only larger windows opt into one permit per download.
        let permits = if self.download_concurrency > DOWNLOAD_CONCURRENCY {
            1
        } else {
            2
        };
        let slot = GLOBAL_DOWNLOAD_SLOTS.acquire_many(permits).await;
        self.log_phase_latency(queued_at.elapsed(), HydrationPhase::DownloadSlotPermit);
        let download_slot = slot.map_err(|_| {
            hydration_error(
                HydrationFailureReason::DownloadFailed,
                "remote value download concurrency is unavailable",
            )
        })?;
        let started_at = Instant::now();
        let bytes_permit = GLOBAL_DOWNLOAD_BYTES.acquire_many(requested_bytes).await;
        self.log_phase_latency(started_at.elapsed(), HydrationPhase::DownloadBytesPermit);
        let download_bytes = bytes_permit.map_err(|_| {
            hydration_error(
                HydrationFailureReason::DownloadFailed,
                "remote value download byte budget is unavailable",
            )
        })?;
        // Keep admission local across retries unless a blocking worker may need
        // to retain it after the caller times out.
        let permits = (download_slot, download_bytes);
        let worker_permits = if self.parallel_verification
            && requested_bytes as usize >= PARALLEL_VERIFICATION_MIN_BYTES
        {
            Some(Arc::new(permits))
        } else {
            None
        };
        let worker_permits = worker_permits.as_ref();
        let retry = self.network.retry_executor(RetryPolicy {
            attempts: DOWNLOAD_RETRIES + 1,
            jitter: self.retry_jitter,
        });
        retry
            .run(
                |_, index| async move {
                    if deadline.is_some_and(|cutoff| tokio::time::Instant::now() >= cutoff) {
                        return Err(self.total_timeout_error(
                            queued_at,
                            HydrationTimeoutStep::DownloadPrecheck,
                        ));
                    }
                    let response = self
                        .network
                        .request_once(
                            HttpMethod::GET,
                            RequestArgs {
                                url: reference.download_url.to_string(),
                                timeout_ms: DOWNLOAD_TIMEOUT_MS,
                                retries: DOWNLOAD_RETRIES,
                                ..RequestArgs::new()
                            },
                            Some(reference.metadata.byte_length),
                            false,
                            ReadKind::Value,
                            index,
                        )
                        .await
                        .map_err(StatsigErr::NetworkError)?;
                    let mut response_data = response.data.ok_or_else(|| {
                        StatsigErr::NetworkError(NetworkError::RequestFailed(
                            reference.download_url.to_string(),
                            response.status_code,
                            "Missing remote value body".into(),
                        ))
                    })?;
                    let content_type = response_data
                        .get_header_ref("content-type")
                        .cloned()
                        .ok_or_else(|| {
                            hydration_error(
                                HydrationFailureReason::MissingResponseContentType,
                                &format!(
                                    "remote value {} response omitted Content-Type",
                                    reference.metadata.sha256
                                ),
                            )
                        })?;
                    let started_at = Instant::now();
                    let result = async {
                        let bytes = read_body_with_limit(&mut response_data, &reference.metadata)?;
                        drop(response_data);
                        check_response(&bytes, &reference.metadata, &content_type)?;
                        let bytes = Arc::new(bytes);
                        #[cfg(feature = "remote_config_batch_sha256")]
                        let batch_digest = match &self.hash_batch {
                            Some(batch) => batch.try_batch(&bytes).await,
                            None => None,
                        };
                        #[cfg(not(feature = "remote_config_batch_sha256"))]
                        let batch_digest = None;

                        // Let ready downloads form a batch before limiting CPU work to two workers.
                        let verify = move |metadata: &RemoteConfigValueMetadata| {
                            check_digest_and_json(&bytes, metadata, batch_digest)?;
                            Ok(VerifiedBody(bytes))
                        };
                        if let Some(permits) = worker_permits {
                            let metadata = reference.metadata.clone();
                            return verify_in_worker(permits, move || verify(&metadata)).await;
                        }
                        verify(&reference.metadata)
                    }
                    .await;
                    self.log_phase_latency(started_at.elapsed(), HydrationPhase::Verify);
                    result
                },
                |error| {
                    self.network
                        .read_retry_decision(error, retry.policy.attempts)
                },
                |_| false,
                || {
                    if retry
                        .deadline
                        .is_some_and(|cutoff| tokio::time::Instant::now() >= cutoff)
                    {
                        return self
                            .total_timeout_error(queued_at, HydrationTimeoutStep::DownloadWait);
                    }
                    StatsigErr::NetworkError(NetworkError::ShutdownError(
                        reference.download_url.to_string(),
                    ))
                },
            )
            .await
            .map_err(|error| {
                if matches!(error, StatsigErr::NetworkError(_)) {
                    hydration_error(HydrationFailureReason::DownloadFailed, &error.to_string())
                } else if matches!(error, StatsigErr::SerializationError(_)) {
                    hydration_error(HydrationFailureReason::BodyReadFailed, &error.to_string())
                } else {
                    error
                }
            })
    }
}

fn body_sha256(bytes: &[u8]) -> [u8; 32] {
    #[cfg(all(
        feature = "remote_config_openssl",
        target_os = "linux",
        target_arch = "x86_64"
    ))]
    if super::openssl_sha256::cpu_supported() {
        return super::openssl_sha256::digest(bytes);
    }
    Sha256::digest(bytes).into()
}

async fn verify_in_worker(
    permits: &Arc<DownloadPermits>,
    verify: impl FnOnce() -> Result<VerifiedBody, StatsigErr> + Send + 'static,
) -> Result<VerifiedBody, StatsigErr> {
    // Bound queued as well as running work across all SDK instances.
    let slot = GLOBAL_VERIFICATION_SLOTS
        .acquire()
        .await
        .expect("verification semaphore is never closed");
    // Tokio can retain a cancelled task in a busy runtime's blocking queue.
    // Keep the body and all permits with the caller until a worker starts.
    // Release download admission before waking the next verification waiter.
    let admission = (Arc::clone(permits), slot);
    let pending = Arc::new(Mutex::new(Some((admission, verify))));
    let queued = Arc::downgrade(&pending);
    let worker = tokio::task::spawn_blocking(move || {
        let (_admission, verify) = queued.upgrade()?.lock().take()?;
        Some(verify())
    });
    worker.await.ok().flatten().ok_or_else(|| {
        hydration_error(
            HydrationFailureReason::DownloadFailed,
            "remote value verification worker failed",
        )
    })?
}

pub(super) fn verify_body(
    bytes: &[u8],
    metadata: &RemoteConfigValueMetadata,
    response_content_type: &str,
) -> Result<(), StatsigErr> {
    check_response(bytes, metadata, response_content_type)?;
    check_digest_and_json(bytes, metadata, None)
}

fn check_response(
    bytes: &[u8],
    metadata: &RemoteConfigValueMetadata,
    response_content_type: &str,
) -> Result<(), StatsigErr> {
    if bytes.len() as u64 != metadata.byte_length {
        return Err(hydration_error(
            HydrationFailureReason::ByteLengthMismatch,
            &format!(
                "remote value {} expected {} bytes but received {}",
                metadata.sha256,
                metadata.byte_length,
                bytes.len()
            ),
        ));
    }
    let normalized = response_content_type
        .split(';')
        .next()
        .unwrap_or_default()
        .trim();
    if normalized != metadata.content_type.as_str() {
        return Err(hydration_error(
            HydrationFailureReason::ResponseContentTypeMismatch,
            &format!(
                "remote value {} expected content type {} but received {}",
                metadata.sha256,
                metadata.content_type.as_str(),
                normalized
            ),
        ));
    }

    Ok(())
}

fn check_digest_and_json(
    bytes: &[u8],
    metadata: &RemoteConfigValueMetadata,
    batch_digest: Option<[u8; 32]>,
) -> Result<(), StatsigErr> {
    let digest = batch_digest.unwrap_or_else(|| body_sha256(bytes));
    let actual_sha = lowercase_hex(&digest);
    if actual_sha != metadata.sha256.as_str() {
        return Err(hydration_error(
            HydrationFailureReason::ChecksumMismatch,
            &format!(
                "remote value {} failed SHA-256 verification",
                metadata.sha256
            ),
        ));
    }
    serde_json::from_slice::<&RawValue>(bytes).map_err(|error| {
        hydration_error(
            HydrationFailureReason::InvalidJson,
            &format!(
                "remote value {} was not valid JSON: {}",
                metadata.sha256, error
            ),
        )
    })?;
    Ok(())
}

pub(super) fn read_body_with_limit(
    data: &mut ResponseData,
    metadata: &RemoteConfigValueMetadata,
) -> Result<Vec<u8>, StatsigErr> {
    data.rewind()?;

    let read_limit = metadata.byte_length.saturating_add(1);
    let capacity = usize::try_from(metadata.byte_length)
        .unwrap_or(MAX_REMOTE_VALUE_BYTES)
        .min(MAX_REMOTE_VALUE_BYTES);
    let mut bytes = Vec::with_capacity(capacity);
    data.get_stream_mut()
        .take(read_limit)
        .read_to_end(&mut bytes)
        .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;

    if bytes.len() as u64 > metadata.byte_length {
        return Err(hydration_error(
            HydrationFailureReason::ByteLengthMismatch,
            &format!(
                "remote value {} expected {} bytes but received more",
                metadata.sha256, metadata.byte_length
            ),
        ));
    }

    Ok(bytes)
}

#[cfg(test)]
#[path = "__tests__/parallel_verification_tests.rs"]
mod parallel_verification_tests;
