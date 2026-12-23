use std::collections::{HashMap, HashSet, VecDeque, hash_map::Entry};
use std::sync::Arc;
use std::time::Instant;

use crate::specs_response::dynamic_config_load_mode::DynamicConfigLoadMode;
use bytes::Buf;
use futures::{FutureExt, StreamExt, future::BoxFuture, stream::FuturesUnordered};
use prost::Message;
use serde_json::value::RawValue;
use tokio::sync::OwnedSemaphorePermit;
use tokio::time::{Instant as TokioInstant, timeout_at};

#[cfg(test)]
use tokio::time::timeout;

#[cfg(test)]
use std::io::Write;

use crate::interned_string::InternedString;
use crate::networking::ResponseData;
use crate::specs_adapter::SpecsSyncTrigger;
use crate::specs_response::proto_specs::VerifiedRemoteConfigValues;
use crate::specs_response::proto_stream_reader::ProtoStreamReader;
use crate::specs_response::specs_hash_map::{
    json_maps_have_remote_metadata, may_mention_remote_metadata,
    raw_spec_has_unhydrated_remote_config_metadata,
};
use crate::specs_response::statsig_config_specs::{self as pb, return_value};
use crate::{DynamicReturnable, StatsigErr};

use super::download::VerifiedBody;
use super::errors::{HydrationFailureReason, HydrationTimeoutStep, hydration_error};
use super::metadata::{
    ReferenceTotals, RemoteConfigValueMetadata, RemoteConfigValueMetadataWire,
    RemoteValueReference, add_raw_value_reference, hydrated_value, validate_duplicate_reference,
    validate_reference_limits,
};
use super::telemetry::{HydrationOutcome, HydrationPhase, HydrationResult};
use super::verified_values::{VerifiedRemoteValue, VerifiedRemoteValues};
use super::{RemoteConfigValueHydrator, TAG, cold_start_hydration_deadline};

const REMOTE_METADATA_MARKER_WITHOUT_METADATA_TAG: &str = "proto::RemoteConfigMetadata";
const REMOTE_METADATA_MARKER_WITHOUT_METADATA_MESSAGE: &str =
    "Top-level remote config metadata marker was true, but no metadata was found";

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum ProtobufResponseMode {
    Full,
    Delta,
}

impl ProtobufResponseMode {
    const fn tolerates_malformed_entities(self) -> bool {
        matches!(self, Self::Full)
    }
}

type RemoteValueDownload<'a> = BoxFuture<'a, (String, Result<VerifiedBody, StatsigErr>)>;

impl RemoteConfigValueMetadata {
    fn matches_proto(&self, wire: &pb::RemoteConfigValueMetadata) -> bool {
        self.sha256.as_str() == wire.sha256
            && self.byte_length == wire.byte_length
            && self.content_type.as_str() == wire.content_type
            && self.compression.as_str() == wire.compression
    }
}

impl VerifiedRemoteValue {
    /// Identify the actual immutable value previously verified for this full
    /// metadata tuple without serializing it or trusting a value hash alone.
    pub(crate) fn matches_value(
        &self,
        metadata: &pb::RemoteConfigValueMetadata,
        value: &DynamicReturnable,
    ) -> bool {
        self.metadata().matches_proto(metadata) && self.matches_backing_value(value)
    }
}

pub(crate) struct ResolvedSpecValues {
    pub(crate) default_value: Option<DynamicReturnable>,
    pub(crate) rule_values: Vec<Option<DynamicReturnable>>,
    pub(crate) provenance: VerifiedRemoteValues,
    pub(crate) unavailable_slots: HashSet<Option<usize>>,
    pub(crate) failed_blobs: HashMap<String, HydrationFailureReason>,
}

enum PreviousValues<'a> {
    // Own the index so pending-config repair can update the snapshot before the session ends.
    Owned(VerifiedRemoteValues),
    Snapshot {
        configs: &'a VerifiedRemoteConfigValues,
        by_sha: Option<HashMap<&'a str, &'a Arc<VerifiedRemoteValue>>>,
    },
}

impl PreviousValues<'_> {
    fn get(
        &mut self,
        name: Option<&InternedString>,
        sha: &str,
    ) -> Option<&Arc<VerifiedRemoteValue>> {
        match self {
            Self::Owned(values) => values.get(sha),
            Self::Snapshot { configs, by_sha } => {
                if let Some(value) = name.and_then(|n| configs.get(n)?.get(sha)) {
                    return Some(value);
                }
                // A renamed config or a new rule can refer to another config's value.
                by_sha
                    .get_or_insert_with(|| {
                        configs
                            .values()
                            .flat_map(|values| values.iter())
                            .map(|(sha, value)| (sha.as_str(), value))
                            .collect()
                    })
                    .get(sha)
                    .copied()
            }
        }
    }
}

/// Tracks one protobuf store update while the parser pauses only at dynamic
/// config envelopes that actually reference remote values. Keeping the budget
/// here preserves the per-response concurrency window even though downloads
/// happen at the envelope boundary instead of in a second response-wide scan.
pub(crate) struct ProtobufHydrationSession<'a> {
    hydrator: &'a RemoteConfigValueHydrator,
    source_url: &'a str,
    started_at: Instant,
    result: HydrationResult<'a>,
    references: HashMap<String, RemoteValueReference>,
    // Keep verified bodies only until this update finishes. This preserves
    // same-response SHA deduplication without retaining worker-private blobs
    // for the lifetime of the adapter.
    verified_bodies: HashMap<String, VerifiedBody>,
    // A datastore sidecar can need the exact original bytes for a later
    // occurrence, even after the decoded value is available.
    pub(crate) discard_parsed_bodies: bool,
    discarded_body: bool,
    // Previous snapshots share parsed values; their original bodies are not
    // retained. Registration validates each incoming reference before reuse.
    previous_values: PreviousValues<'a>,
    pub(crate) published_values: Option<&'a super::PublishedValueIndex<'a>>,
    pub(crate) pending_proofs: super::PendingBlobProofs<'a>,
    pending_by_metadata: HashMap<&'a RemoteConfigValueMetadata, &'a Arc<VerifiedRemoteValue>>,
    // The immutable project-wide mmap table can be much larger than a sparse
    // update. Borrow it and retain only SHAs registered by this response.
    previous_mmap_values: Option<&'static VerifiedRemoteValues>,
    parsed_values: VerifiedRemoteValues,
    // An unavailable SHA has no value or verification provenance.
    failed_values: HashMap<String, HydrationFailureReason>,
    allow_partial_hydration: bool,
    // A delta with a complete base can retain whole configs during repair.
    partial_delta: Option<&'a super::PartialBlobRefresh<'a>>,
    download_deadline_expired: bool,
    // Keep the download fanout warm while the parser continues reading entity
    // envelopes. Unlike a batch-wide await, a completed request immediately
    // opens a slot for the next discovered SHA.
    in_flight_downloads: FuturesUnordered<RemoteValueDownload<'a>>,
    // Enqueue each SHA only on its first registration. Seeded/reused entries
    // are discarded lazily, so completed prefixes are never rescanned.
    download_queue: VecDeque<String>,
    // Registered SHAs absent from verified values and cold-start failures.
    pending_values: usize,
    // Charge only discovered bytes. If later metadata cannot immediately
    // extend the base reservation, one separate expansion permit guarantees
    // enough space for the remainder of the response's concurrency window.
    response_budget: Option<OwnedSemaphorePermit>,
    response_expansion_budget: Option<OwnedSemaphorePermit>,
    reference_totals: ReferenceTotals,
    saw_remote_metadata: bool,
}

struct PreparedProtobufStream {
    bytes: Vec<u8>,
    reference_count: usize,
    total_bytes: u64,
    _response_budget: OwnedSemaphorePermit,
}

enum PreparedProtobufEnvelope {
    Bytes(Vec<u8>),
    Lazy(Vec<u8>),
    // Two versions of just the header envelope, not the whole response.
    // Keep both until later config envelopes determine the final marker.
    TopLevel {
        original: Vec<u8>,
        hydrated: Vec<u8>,
    },
    RemoteDynamicConfig {
        encoded: Vec<u8>,
        spec_data: Vec<u8>,
        spec: Box<pb::Spec>,
    },
}

// Project only these tags while hydrating an explicitly opted-in protobuf
// response, avoiding decode work for large inline return values.
#[derive(Clone, PartialEq, prost::Message)]
struct RemoteMetadataProbeSpec {
    #[prost(message, repeated, tag = "7")]
    rules: Vec<RemoteMetadataProbeRule>,
    #[prost(bytes = "vec", optional, tag = "16")]
    remote_config_metadata: Option<Vec<u8>>,
}

#[derive(Clone, PartialEq, prost::Message)]
struct RemoteMetadataProbeRule {
    #[prost(bytes = "vec", optional, tag = "14")]
    remote_config_metadata: Option<Vec<u8>>,
}

// Only decode the top-level marker, not `SpecsTopLevel.rest`, which may itself
// contain a large JSON payload. Remote hydration is an explicit wire-level
// contract: `true` must have metadata; `false` and absence take the
// no-remote fast path.
#[derive(Clone, PartialEq, prost::Message)]
struct RemoteMetadataProbeTopLevel {
    #[prost(bool, optional, tag = "8")]
    may_have_remote_config_metadata: Option<bool>,
}

// Hydrated datastore sidecars retain the producer's original `true` marker
// and append a final `false` marker. Normal protobuf readers use the final
// value and see an offline-ready response with no metadata, while the
// integrated parser can use the marker history as durable provenance before
// deciding whether a same-checksum mmap pointer is safe to reuse.
#[derive(Clone, PartialEq, prost::Message)]
struct RemoteMetadataMarkerHistory {
    #[prost(bool, repeated, tag = "8")]
    may_have_remote_config_metadata: Vec<bool>,
}

pub(super) fn begin_session<'a>(
    hydrator: &'a RemoteConfigValueHydrator,
    source_url: &'a str,
    sync_trigger: Option<SpecsSyncTrigger>,
) -> ProtobufHydrationSession<'a> {
    ProtobufHydrationSession {
        hydrator,
        source_url,
        started_at: Instant::now(),
        result: HydrationResult::new_with_trigger(hydrator, sync_trigger),
        references: HashMap::new(),
        verified_bodies: HashMap::new(),
        discard_parsed_bodies: false,
        discarded_body: false,
        previous_values: PreviousValues::Owned(HashMap::new()),
        published_values: None,
        pending_proofs: super::PendingBlobProofs::default(),
        pending_by_metadata: HashMap::new(),
        previous_mmap_values: None,
        parsed_values: HashMap::new(),
        failed_values: HashMap::new(),
        allow_partial_hydration: false,
        partial_delta: None,
        download_deadline_expired: false,
        in_flight_downloads: FuturesUnordered::new(),
        download_queue: VecDeque::new(),
        pending_values: 0,
        response_budget: None,
        response_expansion_budget: None,
        reference_totals: ReferenceTotals::default(),
        saw_remote_metadata: false,
    }
}

pub(super) async fn hydrate_response(
    hydrator: &RemoteConfigValueHydrator,
    data: &mut ResponseData,
    source_url: &str,
    result: &mut HydrationResult<'_>,
) -> Result<bool, StatsigErr> {
    // Parser compatibility callers still need a rewritten protobuf
    // stream. Text/byte-returning callers negotiate JSON instead; normal
    // adapter-to-SpecStore updates and mmap publishing bypass this path
    // and hydrate inside proto_specs' single compressed reader loop.
    let Some(prepared) = hydrator
        .prepare_protobuf_stream(data, source_url, result)
        .await?
    else {
        data.rewind()?;
        return Ok(false);
    };

    // Preserve the original compressed response while ProtoStreamReader
    // consumes this decompressed hydrated stream during parsing, avoiding a
    // recompress followed by another decompress.
    let PreparedProtobufStream {
        bytes,
        reference_count,
        total_bytes,
        _response_budget,
    } = prepared;
    data.set_prepared_protobuf_stream(bytes);
    result.log_hydration_success(reference_count, total_bytes);
    Ok(true)
}

impl RemoteConfigValueHydrator {
    // For an explicitly opted-in compressed response, consume the stream once,
    // hydrate matching dynamic-config envelopes as they arrive, and hand the
    // parser an uncompressed stream.
    // This keeps the existing wire-preserving patch logic without paying for a
    // second decode or a full-response encode.
    async fn prepare_protobuf_stream(
        &self,
        data: &mut ResponseData,
        source_url: &str,
        hydration_result: &mut HydrationResult<'_>,
    ) -> Result<Option<PreparedProtobufStream>, StatsigErr> {
        data.rewind()?;
        let result = async {
            let started_at = Instant::now();
            let parsed = (|| {
                let mut reader = ProtoStreamReader::new_for_response(data)?;
                let first_encoded = reader.read_next_delimited_proto()?;
                let mut buffered = VecDeque::from([first_encoded]);
                let (response_mode, may_have_remote_metadata) = {
                    let first = decode_protobuf_envelope(
                        buffered.front().expect("first frame is buffered").as_ref(),
                    )
                    .ok();
                    let first_kind = first
                        .as_ref()
                        .and_then(|envelope| decode_protobuf_envelope_kind(envelope).ok());

                    match (first.as_ref(), first_kind) {
                        (Some(first), Some(pb::SpecsEnvelopeKind::TopLevel)) => {
                            hydration_result.set_response_type(false);
                            (
                                ProtobufResponseMode::Full,
                                protobuf_top_level_hint_for_mode(
                                    ProtobufResponseMode::Full,
                                    first,
                                )?,
                            )
                        }
                        (_, Some(pb::SpecsEnvelopeKind::CopyPrev)) => {
                            hydration_result.set_response_type(true);
                            let second_encoded = reader.read_next_delimited_proto()?;
                            let second = decode_protobuf_envelope(second_encoded.as_ref())?;
                            let second_kind = decode_protobuf_envelope_kind(&second)?;
                            buffered.push_back(second_encoded);
                            if second_kind == pb::SpecsEnvelopeKind::TopLevel {
                                (
                                    ProtobufResponseMode::Delta,
                                    protobuf_top_level_hint_for_mode(
                                        ProtobufResponseMode::Delta,
                                        &second,
                                    )?,
                                )
                            } else {
                                (ProtobufResponseMode::Delta, None)
                            }
                        }
                        _ => (ProtobufResponseMode::Full, None),
                    }
                };

                if may_have_remote_metadata != Some(true) {
                    return Ok(None);
                }

                let mut references = HashMap::<String, RemoteValueReference>::new();
                let mut envelopes = Vec::new();
                let mut marked_top_level = false;

                loop {
                    let encoded = match buffered.pop_front() {
                        Some(encoded) => encoded,
                        None => reader.read_next_delimited_proto()?,
                    };
                    let Some(envelope) = tolerate_malformed_full_response(
                        response_mode,
                        decode_protobuf_envelope(encoded.as_ref()),
                    )?
                    else {
                        envelopes.push(PreparedProtobufEnvelope::Bytes(encoded.to_vec()));
                        continue;
                    };
                    let Some(envelope_kind) = tolerate_malformed_full_response(
                        response_mode,
                        decode_protobuf_envelope_kind(&envelope),
                    )?
                    else {
                        envelopes.push(PreparedProtobufEnvelope::Bytes(encoded.to_vec()));
                        continue;
                    };
                    if declares_unsupported_remote_metadata(envelope_kind, &envelope) {
                        hydration_result.mark_remote_metadata();
                        return Err(super::errors::unsupported_entity_error());
                    }
                    let is_done = envelope_kind == pb::SpecsEnvelopeKind::Done;

                    let prepared_envelope = match envelope_kind {
                        pb::SpecsEnvelopeKind::DynamicConfig => self
                            .prepare_dynamic_config_envelope(
                                encoded.as_ref(),
                                &envelope,
                                source_url,
                                response_mode,
                                &mut references,
                                hydration_result,
                            )?
                            .unwrap_or_else(|| PreparedProtobufEnvelope::Bytes(encoded.to_vec())),
                        pb::SpecsEnvelopeKind::TopLevel if !marked_top_level => {
                            let rewritten = tolerate_malformed_full_response(
                                response_mode,
                                rewrite_top_level_envelope(encoded.as_ref(), &envelope),
                            )?;
                            if rewritten.is_some() {
                                marked_top_level = true;
                            }
                            // The header arrives before the configs. A later lazy config
                            // may retain remote references, so choosing the rewritten
                            // marker=false header here would be premature.
                            PreparedProtobufEnvelope::TopLevel {
                                original: encoded.to_vec(),
                                hydrated: rewritten.unwrap_or_else(|| encoded.to_vec()),
                            }
                        }
                        _ => PreparedProtobufEnvelope::Bytes(encoded.to_vec()),
                    };

                    envelopes.push(prepared_envelope);

                    if is_done {
                        break;
                    }
                }

                if references.is_empty()
                    && !envelopes
                        .iter()
                        .any(|envelope| matches!(envelope, PreparedProtobufEnvelope::Lazy(_)))
                {
                    return Err(remote_metadata_marker_without_metadata_error());
                }

                let (reference_count, total_bytes) =
                    validate_reference_limits(references.values())?;
                Ok::<_, StatsigErr>(Some((envelopes, references, reference_count, total_bytes)))
            })();
            self.log_phase_latency(started_at.elapsed(), HydrationPhase::ProtobufParse);
            let Some((envelopes, references, reference_count, total_bytes)) = parsed? else {
                return Ok(None);
            };
            let response_budget = self.reserve_response_bytes(total_bytes).await?;
            let hydrated = self
                .download_all(references.into_values())
                .await
                .inspect_err(|error| hydration_result.record_download_error(error))?;
            let started_at = Instant::now();
            let mut prepared = Vec::new();
            // This path buffers envelopes, so it can choose the final header before
            // assembling the uncompressed stream. Unlike the streaming datastore
            // capture in proto_specs.rs, it does not need a second compression
            // pass to correct an already-written header.
            let has_lazy = envelopes
                .iter()
                .any(|envelope| matches!(envelope, PreparedProtobufEnvelope::Lazy(_)));
            for envelope in envelopes {
                match envelope {
                    PreparedProtobufEnvelope::Bytes(bytes)
                    | PreparedProtobufEnvelope::Lazy(bytes) => prepared.extend_from_slice(&bytes),
                    PreparedProtobufEnvelope::TopLevel { original, hydrated } => {
                        if has_lazy {
                            // Keep deferred references visible to the next reader even
                            // when other configs now contain downloaded inline values.
                            let envelope = decode_protobuf_envelope(&original)?;
                            prepared.extend_from_slice(
                                &rewrite_top_level_envelope_with_remote_metadata(
                                    &original, &envelope, true,
                                )?,
                            );
                        } else {
                            prepared.extend_from_slice(&hydrated);
                        }
                    }
                    PreparedProtobufEnvelope::RemoteDynamicConfig {
                        encoded,
                        spec_data,
                        spec,
                    } => {
                        let rewritten = rewrite_decoded_dynamic_config_envelope(
                            &encoded,
                            &spec_data,
                            spec.as_ref(),
                            &hydrated,
                        )?;
                        prepared.extend_from_slice(&rewritten);
                    }
                }
            }
            self.log_phase_latency(started_at.elapsed(), HydrationPhase::ProtobufApply);
            Ok(Some(PreparedProtobufStream {
                bytes: prepared,
                reference_count,
                total_bytes,
                _response_budget: response_budget,
            }))
        }
        .await;

        let rewind_result = data.rewind();
        match result {
            Ok(prepared) => {
                rewind_result?;
                Ok(prepared)
            }
            Err(error) => {
                let _ = rewind_result;
                Err(error)
            }
        }
    }

    fn prepare_dynamic_config_envelope(
        &self,
        encoded: &[u8],
        envelope: &pb::SpecsEnvelope,
        source_url: &str,
        response_mode: ProtobufResponseMode,
        references: &mut HashMap<String, RemoteValueReference>,
        hydration_result: &mut HydrationResult<'_>,
    ) -> Result<Option<PreparedProtobufEnvelope>, StatsigErr> {
        let Some(spec_data) = tolerate_malformed_full_response(
            response_mode,
            dynamic_config_envelope_data(envelope),
        )?
        else {
            return Ok(None);
        };
        let Some(true) = tolerate_malformed_full_response(
            response_mode,
            protobuf_spec_has_remote_metadata(spec_data),
        )?
        else {
            return Ok(None);
        };
        let Some(spec) =
            tolerate_malformed_full_response(response_mode, decode_protobuf_spec(spec_data))?
        else {
            return Ok(None);
        };
        hydration_result.mark_remote_metadata();

        if self.defer_lazy_dynamic_configs
            && DynamicConfigLoadMode::from_protobuf_spec(&spec) == DynamicConfigLoadMode::Lazy
        {
            return Ok(Some(PreparedProtobufEnvelope::Lazy(encoded.to_vec())));
        }
        collect_protobuf_spec_references(references, &spec, source_url)?;
        validate_reference_limits(references.values())?;
        Ok(Some(PreparedProtobufEnvelope::RemoteDynamicConfig {
            encoded: encoded.to_vec(),
            spec_data: spec_data.to_vec(),
            spec: Box::new(spec),
        }))
    }
}

impl<'a> ProtobufHydrationSession<'a> {
    pub(crate) fn source_url(&self) -> &str {
        self.source_url
    }

    pub(crate) fn set_response_type(&mut self, is_delta: bool) {
        self.result.set_response_type(is_delta);
    }

    pub(crate) fn enable_partial_hydration(&mut self) {
        self.allow_partial_hydration = true;
        self.partial_delta = None;
    }

    pub(crate) fn retain_previous_configs(&mut self, refresh: &'a super::PartialBlobRefresh<'a>) {
        self.allow_partial_hydration = true;
        self.partial_delta = Some(refresh);
    }

    pub(crate) fn retains_previous_configs(&self) -> bool {
        self.partial_delta.is_some()
    }

    pub(crate) fn is_degraded(&self) -> bool {
        self.result.had_unavailable_blob()
    }

    #[cfg(test)]
    pub(crate) fn failed_value_reasons(&self) -> Vec<HydrationFailureReason> {
        self.failed_values.values().copied().collect()
    }

    fn hydration_deadline(&self) -> TokioInstant {
        if self.allow_partial_hydration && self.partial_delta.is_none() {
            cold_start_hydration_deadline(self.started_at, self.hydrator.hydration_timeout)
        } else {
            TokioInstant::from_std(self.started_at + self.hydrator.hydration_timeout)
        }
    }

    pub(crate) fn mark_remote_metadata(&mut self) {
        self.result.mark_remote_metadata();
    }

    /// Register one decoded dynamic config without awaiting network I/O. The
    /// parser can register a bounded run of envelopes first, so the session's
    /// download fanout spans configs instead of restarting for every envelope.
    /// Return whether every remote value is already verified for this spec.
    pub(crate) fn register_config_references(
        &mut self,
        name: &InternedString,
        spec: &pb::Spec,
        source_url: Option<&str>,
    ) -> Result<bool, StatsigErr> {
        self.register_spec_references_from(spec, source_url.unwrap_or(self.source_url), Some(name))
    }

    #[cfg(test)]
    pub(crate) fn register_spec_references(&mut self, spec: &pb::Spec) -> Result<bool, StatsigErr> {
        self.register_spec_references_from(spec, self.source_url, None)
    }

    fn register_spec_references_from(
        &mut self,
        spec: &pb::Spec,
        source_url: &str,
        name: Option<&InternedString>,
    ) -> Result<bool, StatsigErr> {
        self.saw_remote_metadata = true;
        self.mark_remote_metadata();

        let mut spec_references = HashMap::<String, RemoteValueReference>::new();
        collect_protobuf_spec_references(&mut spec_references, spec, source_url)?;
        let totals = self.validated_reference_totals(&spec_references)?;
        let pending = self
            .partial_delta
            .and_then(|refresh| refresh.previous_proofs(name?));
        let mut ready = true;
        for (sha256, reference) in spec_references {
            let mut previous = self
                .previous_values
                .get(name, &sha256)
                .or_else(|| {
                    self.previous_mmap_values
                        .and_then(|values| values.get(&sha256))
                })
                .filter(|value| value.matches_metadata(&reference.metadata))
                .or_else(|| {
                    pending?
                        .get(&sha256)
                        .filter(|value| value.matches_metadata(&reference.metadata))
                })
                .or_else(|| self.pending_by_metadata.get(&reference.metadata).copied())
                .map(Arc::clone);
            match self.references.entry(sha256.clone()) {
                Entry::Occupied(mut entry) => {
                    let occurrences =
                        validate_duplicate_reference(entry.key(), entry.get(), &reference)?;
                    entry.get_mut().occurrences = occurrences;
                }
                Entry::Vacant(entry) => {
                    if let (Some(index), None) = (self.published_values, &previous) {
                        previous = index.copy_value(&reference.metadata)?;
                    }
                    entry.insert(reference);
                    if !self.download_deadline_expired {
                        self.download_queue.push_back(sha256.clone());
                    }
                    self.pending_values += 1;
                }
            }
            if let Some(value) = previous {
                self.mark_reference_resolved(&sha256);
                // Another config may have attempted this SHA before its owner supplied a proof.
                self.failed_values.remove(&sha256);
                self.parsed_values.insert(sha256, value);
            } else {
                if self.download_deadline_expired && !self.has_resolved_value(&sha256) {
                    self.record_failed_value(sha256.clone(), HydrationFailureReason::TotalTimeout);
                }
                ready &= self.has_verified_value(&sha256);
            }
        }
        self.reference_totals = totals;

        Ok(ready)
    }

    fn validated_reference_totals(
        &self,
        spec_references: &HashMap<String, RemoteValueReference>,
    ) -> Result<ReferenceTotals, StatsigErr> {
        // Validate the new chunk before mutating session state. Check every
        // duplicate first so metadata conflicts take precedence over limits.
        for (sha256, reference) in spec_references {
            if let Some(registered) = self.references.get(sha256) {
                validate_duplicate_reference(sha256, registered, reference)?;
            }
        }
        let mut totals = self.reference_totals;
        for (sha256, reference) in spec_references {
            let registered = self.references.get(sha256).unwrap_or(reference);
            totals.add_occurrences(registered, reference.occurrences)?;
        }
        Ok(totals)
    }

    pub(crate) fn set_previous_configs(&mut self, configs: &'a VerifiedRemoteConfigValues) {
        self.previous_values = PreviousValues::Snapshot {
            configs,
            by_sha: None,
        };
        self.index_pending_proofs();
    }

    pub(crate) fn set_previous_values(&mut self, values: VerifiedRemoteValues) {
        self.previous_values = PreviousValues::Owned(values);
        self.index_pending_proofs();
    }

    fn index_pending_proofs(&mut self) {
        // A full refresh may reuse a pending blob under a different config name.
        self.pending_by_metadata = self
            .pending_proofs
            .values()
            .flat_map(|proofs| proofs.values())
            .map(|proof| (proof.metadata(), proof))
            .collect();
    }

    /// Consult this project's immutable mmap table only for incoming SHAs.
    /// Current-instance candidates keep precedence, including metadata checks.
    pub(crate) fn set_previous_mmap_values(
        &mut self,
        values: Option<&'static VerifiedRemoteValues>,
    ) {
        self.previous_mmap_values = values;
    }

    /// Atomically accept reused values only when every SHA was registered and
    /// every byte sequence matches its declared length and SHA-256 digest.
    pub(crate) fn seed_verified_values(&mut self, values: HashMap<String, Arc<Vec<u8>>>) -> bool {
        let Some(values) =
            VerifiedBody::verify_seeds(values, &self.references, &self.failed_values)
        else {
            return false;
        };

        if !self.try_reserve_response_budget().unwrap_or(false) {
            return false;
        }

        for (sha256, value) in values {
            self.mark_reference_resolved(&sha256);
            self.verified_bodies.insert(sha256, value);
        }
        true
    }

    /// Start newly registered values as soon as a download slot is available.
    /// When the parser discovers more SHAs than the active window can hold,
    /// wait for only one completion before starting the next value.
    pub(crate) async fn advance_download_window(&mut self) -> Result<(), StatsigErr> {
        self.reserve_download_budget().await?;
        self.start_available_downloads();
        while self.has_unstarted_references() {
            self.await_one_download().await?;
            self.start_available_downloads();
        }
        Ok(())
    }

    /// Drain every session reference before the parser publishes its ordered
    /// entity batch. This is reserved for real parser boundaries; ordinary
    /// concurrency backpressure uses `advance_download_window` instead.
    pub(crate) async fn download_registered_references(&mut self) -> Result<(), StatsigErr> {
        self.reserve_download_budget().await?;
        while self.pending_values > 0 {
            self.start_available_downloads();
            self.await_one_download().await?;
        }
        Ok(())
    }

    async fn reserve_download_budget(&mut self) -> Result<(), StatsigErr> {
        if self.download_deadline_expired {
            return Ok(());
        }
        if self.allow_partial_hydration
            && self.pending_values > 0
            && TokioInstant::now() >= self.hydration_deadline()
        {
            return self.handle_timeout(HydrationTimeoutStep::PermitPrecheck);
        }
        match self.reserve_response_budget().await {
            Err(error)
                if self.allow_partial_hydration
                    && HydrationFailureReason::from_error(&error)
                        == Some(HydrationFailureReason::TotalTimeout) =>
            {
                self.settle_timed_out_references()
            }
            result => result,
        }
    }

    async fn reserve_response_budget(&mut self) -> Result<(), StatsigErr> {
        // Reused parsed values hold no bodies. Downloaded and seeded bodies
        // still require byte admission, even when every value is ready.
        // Preserve admission and expansion timing after freeing a body.
        if (self.pending_values == 0 && self.verified_bodies.is_empty() && !self.discarded_body)
            || self.try_reserve_response_budget()?
        {
            return Ok(());
        }

        let deadline = self.hydration_deadline();
        if TokioInstant::now() >= deadline {
            return Err(self
                .hydrator
                .total_timeout_error(self.started_at, HydrationTimeoutStep::PermitPrecheck));
        }
        if let Some(reservation) = &self.response_budget {
            let expansion =
                (self.hydrator.response_budget.capacity - reservation.num_permits()) as u64;
            let permit = timeout_at(
                deadline,
                self.hydrator.reserve_response_expansion_bytes(expansion),
            )
            .await
            .map_err(|_| {
                self.hydrator
                    .total_timeout_error(self.started_at, HydrationTimeoutStep::PermitWait)
            })??;
            self.response_expansion_budget = Some(permit);
        } else {
            let permit = timeout_at(
                deadline,
                self.hydrator
                    .reserve_response_bytes(self.reference_totals.total_bytes),
            )
            .await
            .map_err(|_| {
                self.hydrator
                    .total_timeout_error(self.started_at, HydrationTimeoutStep::PermitWait)
            })??;
            self.response_budget = Some(permit);
        }
        Ok(())
    }

    fn try_reserve_response_budget(&mut self) -> Result<bool, StatsigErr> {
        let Some(reservation) = self.response_budget.as_mut() else {
            self.response_budget = self
                .hydrator
                .try_reserve_response_bytes(self.reference_totals.total_bytes)?;
            return Ok(self.response_budget.is_some());
        };

        let reserved = reservation.num_permits();
        let budgeted_total = self
            .reference_totals
            .total_bytes
            .min(self.hydrator.response_budget.capacity as u64);
        if budgeted_total <= reserved as u64 || self.response_expansion_budget.is_some() {
            return Ok(true);
        }
        let additional = budgeted_total - reserved as u64;
        if let Some(permit) = self.hydrator.try_reserve_response_bytes(additional)? {
            reservation.merge(permit);
            return Ok(true);
        }

        // Never await more base permits while retaining earlier response
        // bytes: other responses may be in the same state. A single expansion
        // reservation covers the rest of this response's concurrency window.
        let expansion = (self.hydrator.response_budget.capacity - reserved) as u64;
        self.response_expansion_budget = self
            .hydrator
            .try_reserve_response_expansion_bytes(expansion)?;
        Ok(self.response_expansion_budget.is_some())
    }

    fn start_available_downloads(&mut self) {
        let deadline = self.hydration_deadline();
        while self.in_flight_downloads.len() < self.hydrator.download_concurrency {
            let Some((sha256, reference)) = self.next_unstarted_reference() else {
                break;
            };
            let hydrator = self.hydrator;
            self.in_flight_downloads.push(
                async move {
                    let value = hydrator.download_one(&reference, Some(deadline)).await;
                    (sha256, value)
                }
                .boxed(),
            );
        }
    }

    fn next_unstarted_reference(&mut self) -> Option<(String, RemoteValueReference)> {
        self.discard_satisfied_queue_entries();
        let sha256 = self.download_queue.pop_front()?;
        let reference = self
            .references
            .get(&sha256)
            .expect("reference was registered");
        Some((sha256, reference.clone()))
    }

    fn has_unstarted_references(&mut self) -> bool {
        self.discard_satisfied_queue_entries();
        !self.download_queue.is_empty()
    }

    fn discard_satisfied_queue_entries(&mut self) {
        while self
            .download_queue
            .front()
            .is_some_and(|sha256| self.has_resolved_value(sha256))
        {
            self.download_queue.pop_front();
        }
    }

    fn has_verified_value(&self, sha256: &str) -> bool {
        self.parsed_values.contains_key(sha256) || self.verified_bodies.contains_key(sha256)
    }

    fn has_resolved_value(&self, sha256: &str) -> bool {
        self.has_verified_value(sha256) || self.failed_values.contains_key(sha256)
    }

    fn mark_reference_resolved(&mut self, sha256: &str) {
        // Seeding can overlap parsed reuse or an active download. Only the
        // first transition to a verified or failed value completes a pending SHA.
        if !self.has_resolved_value(sha256) {
            self.pending_values -= 1;
        }
    }

    fn record_failed_value(&mut self, sha256: String, reason: HydrationFailureReason) {
        if self.failed_values.contains_key(&sha256) {
            return;
        }
        self.mark_reference_resolved(&sha256);
        self.verified_bodies.remove(&sha256);
        self.parsed_values.remove(&sha256);
        self.failed_values.insert(sha256, reason);
        self.result.record_unavailable_blob(reason);
    }

    fn handle_timeout(&mut self, step: HydrationTimeoutStep) -> Result<(), StatsigErr> {
        let error = self.hydrator.total_timeout_error(self.started_at, step);
        if self.allow_partial_hydration {
            self.settle_timed_out_references()
        } else {
            Err(error)
        }
    }

    fn settle_timed_out_references(&mut self) -> Result<(), StatsigErr> {
        // Settle the existing registry once. Later metadata still validates,
        // but its unresolved SHAs fail during registration without rescanning
        // every previously registered value for each new envelope.
        self.download_deadline_expired = true;
        // Retain any downloads that completed at the deadline before cancelling
        // the remainder. Later registered links use the same response deadline.
        while let Some(Some((sha256, result))) = self.in_flight_downloads.next().now_or_never() {
            if result.is_ok() || !self.has_resolved_value(&sha256) {
                self.complete_download(sha256, result)?;
            }
        }
        self.in_flight_downloads = FuturesUnordered::new();
        self.download_queue.clear();
        let unresolved: Vec<_> = self
            .references
            .keys()
            .filter(|sha256| !self.has_resolved_value(sha256))
            .cloned()
            .collect();
        for sha256 in unresolved {
            self.record_failed_value(sha256, HydrationFailureReason::TotalTimeout);
        }
        Ok(())
    }

    async fn await_one_download(&mut self) -> Result<(), StatsigErr> {
        let deadline = self.hydration_deadline();
        if TokioInstant::now() >= deadline {
            return self.handle_timeout(HydrationTimeoutStep::DownloadPrecheck);
        }
        let started_at = Instant::now();
        let download = timeout_at(deadline, self.in_flight_downloads.next()).await;
        self.hydrator
            .log_phase_latency(started_at.elapsed(), HydrationPhase::DownloadWait);
        match download {
            Ok(Some((sha256, result))) => self.complete_download(sha256, result),
            Ok(None) => unreachable!("pending remote references must have an active download"),
            Err(_) => self.handle_timeout(HydrationTimeoutStep::DownloadWait),
        }
    }

    fn complete_download(
        &mut self,
        sha256: String,
        value: Result<VerifiedBody, StatsigErr>,
    ) -> Result<(), StatsigErr> {
        match value {
            Ok(value) => {
                self.mark_reference_resolved(&sha256);
                self.verified_bodies.insert(sha256, value);
            }
            Err(error) => {
                self.result.record_download_error(&error);
                if !self.allow_partial_hydration {
                    return Err(error);
                }
                if !self.has_resolved_value(&sha256) {
                    let reason = HydrationFailureReason::recoverable(&error).ok_or(error)?;
                    self.record_failed_value(sha256, reason);
                }
            }
        }
        Ok(())
    }

    pub(crate) fn clear_pending_config(&self, name: &crate::interned_string::InternedString) {
        if let Some(refresh) = self.partial_delta {
            refresh.clear_config(name);
        }
    }

    pub(crate) fn defer_config(
        &self,
        name: &crate::interned_string::InternedString,
        envelope: &mut pb::SpecsEnvelope,
        values: ResolvedSpecValues,
    ) {
        self.partial_delta
            .expect("partial delta download failed")
            .defer(
                name,
                Arc::new(super::partial::PendingBlobDefinition {
                    data: envelope.data.take().expect("spec was decoded"),
                    checksum: envelope.checksum.clone(),
                    source_url: Arc::from(self.source_url),
                }),
                values,
            )
    }

    pub(crate) fn saw_remote_metadata(&self) -> bool {
        self.saw_remote_metadata
    }

    /// Resolve downloaded bodies once per SHA and return parsed overrides in
    /// wire rule order. Run synchronously within the parser's mmap scope.
    pub(crate) fn take_resolved_spec_values(
        &mut self,
        spec: &mut pb::Spec,
    ) -> Result<ResolvedSpecValues, StatsigErr> {
        let mut entries = HashMap::new();
        let mut unavailable_slots = HashSet::new();
        let mut failed_blobs = HashMap::new();
        let mut resolve = |metadata: &pb::RemoteConfigValueMetadata, slot| {
            let proof = self.resolve_spec_value(metadata)?;
            if let Some(proof) = proof {
                let value = proof.value.clone();
                entries.insert(metadata.sha256.clone(), proof);
                Ok(Some(value))
            } else {
                unavailable_slots.insert(slot);
                failed_blobs.insert(
                    metadata.sha256.clone(),
                    self.failed_values[&metadata.sha256],
                );
                Ok(None)
            }
        };
        let default_value = if let Some(metadata) = &spec.remote_config_metadata {
            if spec.default_value.is_none() {
                return Err(hydration_error(
                    HydrationFailureReason::MetadataWithoutValue,
                    "protobuf remote metadata had no matching default value",
                ));
            }
            resolve(metadata, None)?
        } else {
            None
        };
        let mut rule_values = Vec::with_capacity(spec.rules.len());
        for (index, rule) in spec.rules.iter().enumerate() {
            let value = if let Some(metadata) = &rule.remote_config_metadata {
                if rule.return_value.is_none() {
                    return Err(hydration_error(
                        HydrationFailureReason::MetadataWithoutValue,
                        "protobuf remote metadata had no matching rule value",
                    ));
                }
                resolve(metadata, Some(index))?
            } else {
                None
            };
            rule_values.push(value);
        }

        // Mutate the protobuf only after every remote slot resolved. The
        // normal decoder handles ordinary values and cannot decode a remote
        // URL placeholder after the corresponding override is installed.
        if spec.remote_config_metadata.take().is_some() {
            spec.default_value = None;
        }
        for rule in &mut spec.rules {
            if rule.remote_config_metadata.take().is_some() {
                rule.return_value = None;
            }
        }
        Ok(ResolvedSpecValues {
            default_value,
            rule_values,
            provenance: entries,
            unavailable_slots,
            failed_blobs,
        })
    }

    fn resolve_spec_value(
        &mut self,
        metadata: &pb::RemoteConfigValueMetadata,
    ) -> Result<Option<Arc<VerifiedRemoteValue>>, StatsigErr> {
        // A failed link must match its registered tuple just like a verified link.
        let registered = self.registered_metadata(metadata)?;
        let sha = &metadata.sha256;
        if self.failed_values.contains_key(sha) {
            return Ok(None);
        }
        if let Some(value) = self.parsed_values.get(sha) {
            return Ok(Some(Arc::clone(value)));
        }
        let body = hydrated_value(&self.verified_bodies, sha)?;
        match VerifiedRemoteValue::from_verified_body(registered.clone(), body) {
            Ok(value) => {
                let value = Arc::new(value);
                self.parsed_values.insert(sha.clone(), Arc::clone(&value));
                if self.discard_parsed_bodies {
                    // Future references use the same verified parsed value.
                    self.verified_bodies.remove(sha);
                    self.discarded_body = true;
                }
                Ok(Some(value))
            }
            Err(error)
                if self.allow_partial_hydration
                    && HydrationFailureReason::from_error(&error)
                        == Some(HydrationFailureReason::InvalidJson) =>
            {
                self.record_failed_value(sha.clone(), HydrationFailureReason::InvalidJson);
                Ok(None)
            }
            Err(error) => Err(error),
        }
    }

    fn registered_metadata(
        &self,
        metadata: &pb::RemoteConfigValueMetadata,
    ) -> Result<&RemoteConfigValueMetadata, StatsigErr> {
        self.references
            .get(&metadata.sha256)
            .map(|reference| &reference.metadata)
            .filter(|registered| registered.matches_proto(metadata))
            .ok_or_else(|| {
                hydration_error(
                    HydrationFailureReason::MetadataConflict,
                    "remote value metadata was not registered with the same tuple",
                )
            })
    }

    /// Materialize only this frame's semantic JSON for an offline datastore
    /// sidecar. The temporary bytes must never seed verified remote bodies:
    /// reserialization does not preserve the original wire length or digest.
    pub(crate) fn data_store_values(
        &self,
        spec: &pb::Spec,
    ) -> Result<HashMap<String, Arc<Vec<u8>>>, StatsigErr> {
        let mut values = HashMap::new();
        for metadata in spec.remote_config_metadata.iter().chain(
            spec.rules
                .iter()
                .filter_map(|rule| rule.remote_config_metadata.as_ref()),
        ) {
            let metadata = self.registered_metadata(metadata)?;
            let sha256 = metadata.sha256.as_str();
            if values.contains_key(sha256) {
                continue;
            }
            if let Some(body) = self.verified_bodies.get(sha256) {
                values.insert(sha256.to_string(), Arc::clone(body.bytes()));
                continue;
            }
            let value = self.parsed_values.get(sha256).ok_or_else(|| {
                hydration_error(
                    HydrationFailureReason::MissingHydratedValue,
                    "remote value has no verified parsed value",
                )
            })?;
            let bytes = serde_json::to_vec(&value.value).map_err(|error| {
                hydration_error(HydrationFailureReason::InvalidJson, &error.to_string())
            })?;
            values.insert(sha256.to_string(), Arc::new(bytes));
        }
        Ok(values)
    }

    /// Apply already-verified values to one queued spec. This remains
    /// synchronous so mmap and parse-option thread-local scopes never cross an
    /// await boundary.
    #[cfg(test)]
    pub(crate) fn apply_registered_spec(&self, spec: &mut pb::Spec) -> Result<(), StatsigErr> {
        let hydrated = self.data_store_values(spec)?;
        apply_protobuf_spec_hydration(spec, &hydrated)
    }

    pub(crate) fn finish(mut self, result: Result<(), &StatsigErr>) {
        self.result.finish(result);
        if !self.saw_remote_metadata {
            return;
        }

        let succeeded = result.is_ok();
        let outcome = if succeeded && self.is_degraded() {
            HydrationOutcome::Degraded
        } else if succeeded {
            HydrationOutcome::Success
        } else {
            HydrationOutcome::Failure
        };
        self.result.log_hydration_outcome(self.started_at, outcome);

        if succeeded && !self.is_degraded() {
            self.result.log_hydration_success(
                self.reference_totals.reference_count,
                self.reference_totals.total_bytes,
            );
        }
    }
}

fn collect_protobuf_spec_references(
    references: &mut HashMap<String, RemoteValueReference>,
    spec: &pb::Spec,
    source_url: &str,
) -> Result<(), StatsigErr> {
    if let Some(metadata) = spec.remote_config_metadata.as_ref() {
        let placeholder = protobuf_return_value_raw(&spec.default_value)?;
        add_raw_value_reference(
            references,
            placeholder.as_deref(),
            metadata_from_proto(metadata)?,
            source_url,
        )?;
    }
    for rule in &spec.rules {
        let Some(metadata) = rule.remote_config_metadata.as_ref() else {
            continue;
        };
        let placeholder = protobuf_return_value_raw(&rule.return_value)?;
        add_raw_value_reference(
            references,
            placeholder.as_deref(),
            metadata_from_proto(metadata)?,
            source_url,
        )?;
    }
    Ok(())
}

#[cfg(test)]
fn apply_protobuf_spec_hydration(
    spec: &mut pb::Spec,
    hydrated: &HashMap<String, Arc<Vec<u8>>>,
) -> Result<(), StatsigErr> {
    if let Some(metadata) = spec.remote_config_metadata.take() {
        let metadata = metadata_from_proto(&metadata)?;
        let body = hydrated_value(hydrated, metadata.sha256.as_str())?;
        if spec.default_value.is_none() {
            return Err(hydration_error(
                HydrationFailureReason::MetadataWithoutValue,
                "protobuf remote metadata had no matching default value",
            ));
        }
        spec.default_value = Some(pb::ReturnValue {
            value: Some(return_value::Value::RawValue(body.to_vec())),
        });
    }

    for rule in &mut spec.rules {
        let Some(metadata) = rule.remote_config_metadata.take() else {
            continue;
        };
        let metadata = metadata_from_proto(&metadata)?;
        let body = hydrated_value(hydrated, metadata.sha256.as_str())?;
        if rule.return_value.is_none() {
            return Err(hydration_error(
                HydrationFailureReason::MetadataWithoutValue,
                "protobuf remote metadata had no matching rule value",
            ));
        }
        rule.return_value = Some(pb::ReturnValue {
            value: Some(return_value::Value::RawValue(body.to_vec())),
        });
    }

    Ok(())
}

fn metadata_from_proto(
    metadata: &pb::RemoteConfigValueMetadata,
) -> Result<RemoteConfigValueMetadata, StatsigErr> {
    RemoteConfigValueMetadataWire {
        sha256: metadata.sha256.clone(),
        byte_length: metadata.byte_length,
        content_type: metadata.content_type.clone(),
        compression: metadata.compression.clone(),
    }
    .try_into()
}

const ENVELOPE_DATA_TAG: u32 = 4;
const SPEC_DEFAULT_VALUE_TAG: u32 = 3;
const SPEC_RULES_TAG: u32 = 7;
const SPEC_REMOTE_METADATA_TAG: u32 = 16;
const RULE_RETURN_VALUE_TAG: u32 = 7;
const RULE_REMOTE_METADATA_TAG: u32 = 14;
const RETURN_VALUE_BOOL_TAG: u32 = 1;
const RETURN_VALUE_RAW_TAG: u32 = 2;

pub(super) struct RawProtobufField<'a> {
    pub(super) tag: u32,
    raw: &'a [u8],
    pub(super) length_delimited_value: Option<&'a [u8]>,
}

pub(crate) fn rewrite_decoded_dynamic_config_envelope(
    encoded: &[u8],
    spec_data: &[u8],
    spec: &pb::Spec,
    hydrated: &HashMap<String, Arc<Vec<u8>>>,
) -> Result<Vec<u8>, StatsigErr> {
    let patched_spec = patch_dynamic_config_spec(spec_data, spec, hydrated)?;
    let envelope_data = delimited_protobuf_message(encoded)?;
    let patched_envelope =
        replace_length_delimited_field(envelope_data, ENVELOPE_DATA_TAG, &patched_spec)?;
    encode_delimited_message(&patched_envelope)
}

pub(crate) fn rewrite_top_level_envelope(
    encoded: &[u8],
    envelope: &pb::SpecsEnvelope,
) -> Result<Vec<u8>, StatsigErr> {
    rewrite_top_level_envelope_with_remote_metadata(encoded, envelope, false)
}

pub(crate) fn rewrite_top_level_envelope_with_remote_metadata(
    encoded: &[u8],
    envelope: &pb::SpecsEnvelope,
    has_remote_metadata: bool,
) -> Result<Vec<u8>, StatsigErr> {
    let mut top_level_data = envelope.data.clone().ok_or_else(|| {
        hydration_error(
            HydrationFailureReason::MissingProtoData,
            "top-level protobuf envelope had no data",
        )
    })?;

    // Append marker fields instead of erasing the producer's marker. Readers
    // of this singular protobuf field use the last value: false when fully
    // hydrated, or true when remote references remain. The earlier true->false
    // transition also identifies an SDK-rewritten response. Producer checksums
    // stay unchanged, so a checksum match alone cannot prove that an older
    // mmap/current pointer contains the newly inlined values.
    top_level_data.extend_from_slice(
        &RemoteMetadataProbeTopLevel {
            may_have_remote_config_metadata: Some(false),
        }
        .encode_to_vec(),
    );

    if has_remote_metadata {
        top_level_data.extend_from_slice(
            &RemoteMetadataProbeTopLevel {
                may_have_remote_config_metadata: Some(true),
            }
            .encode_to_vec(),
        );
    }
    let envelope_data = delimited_protobuf_message(encoded)?;
    let patched_envelope =
        replace_length_delimited_field(envelope_data, ENVELOPE_DATA_TAG, &top_level_data)?;
    encode_delimited_message(&patched_envelope)
}

fn patch_dynamic_config_spec(
    data: &[u8],
    spec: &pb::Spec,
    hydrated: &HashMap<String, Arc<Vec<u8>>>,
) -> Result<Vec<u8>, StatsigErr> {
    let default_metadata = spec
        .remote_config_metadata
        .as_ref()
        .map(metadata_from_proto)
        .transpose()?;
    let default_body = default_metadata
        .as_ref()
        .map(|metadata| hydrated_value(hydrated, metadata.sha256.as_str()))
        .transpose()?;

    let fields = parse_raw_protobuf_fields(data)?;
    let mut output = Vec::with_capacity(data.len());
    let mut saw_default_value = false;
    for field in fields {
        match field.tag {
            SPEC_DEFAULT_VALUE_TAG if default_body.is_some() => {
                let value =
                    required_length_delimited_value(&field, "dynamic config default value")?;
                let patched = patch_return_value(value, default_body.expect("checked above"))?;
                append_length_delimited_field(&mut output, SPEC_DEFAULT_VALUE_TAG, &patched);
                saw_default_value = true;
            }
            SPEC_RULES_TAG => {
                let value = required_length_delimited_value(&field, "dynamic config rule")?;
                if let Some(patched) = patch_rule(value, hydrated)? {
                    append_length_delimited_field(&mut output, SPEC_RULES_TAG, &patched);
                } else {
                    output.extend_from_slice(field.raw);
                }
            }
            SPEC_REMOTE_METADATA_TAG => {}
            _ => output.extend_from_slice(field.raw),
        }
    }

    if default_body.is_some() && !saw_default_value {
        return Err(hydration_error(
            HydrationFailureReason::MetadataWithoutValue,
            "protobuf remote metadata had no matching default value",
        ));
    }
    Ok(output)
}

fn patch_rule(
    data: &[u8],
    hydrated: &HashMap<String, Arc<Vec<u8>>>,
) -> Result<Option<Vec<u8>>, StatsigErr> {
    let rule = pb::Rule::decode(data)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))?;
    let Some(metadata) = rule.remote_config_metadata.as_ref() else {
        return Ok(None);
    };
    let metadata = metadata_from_proto(metadata)?;
    let body = hydrated_value(hydrated, metadata.sha256.as_str())?;

    let fields = parse_raw_protobuf_fields(data)?;
    let mut output = Vec::with_capacity(data.len());
    let mut saw_return_value = false;
    for field in fields {
        match field.tag {
            RULE_RETURN_VALUE_TAG => {
                let value = required_length_delimited_value(&field, "dynamic config rule value")?;
                let patched = patch_return_value(value, body)?;
                append_length_delimited_field(&mut output, RULE_RETURN_VALUE_TAG, &patched);
                saw_return_value = true;
            }
            RULE_REMOTE_METADATA_TAG => {}
            _ => output.extend_from_slice(field.raw),
        }
    }

    if !saw_return_value {
        return Err(hydration_error(
            HydrationFailureReason::MetadataWithoutValue,
            "protobuf remote metadata had no matching rule value",
        ));
    }
    Ok(Some(output))
}

fn patch_return_value(data: &[u8], body: &[u8]) -> Result<Vec<u8>, StatsigErr> {
    let fields = parse_raw_protobuf_fields(data)?;
    let mut output = Vec::with_capacity(data.len().saturating_add(body.len()));
    for field in fields {
        if field.tag != RETURN_VALUE_BOOL_TAG && field.tag != RETURN_VALUE_RAW_TAG {
            output.extend_from_slice(field.raw);
        }
    }
    append_length_delimited_field(&mut output, RETURN_VALUE_RAW_TAG, body);
    Ok(output)
}

pub(super) fn parse_raw_protobuf_fields(
    data: &[u8],
) -> Result<Vec<RawProtobufField<'_>>, StatsigErr> {
    let mut remaining = data;
    let mut fields = Vec::new();
    while remaining.has_remaining() {
        let start = data.len() - remaining.remaining();
        let (tag, wire_type) =
            prost::encoding::decode_key(&mut remaining).map_err(protobuf_wire_error)?;
        let length_delimited_value = if wire_type == prost::encoding::WireType::LengthDelimited {
            let length =
                prost::encoding::decode_varint(&mut remaining).map_err(protobuf_wire_error)?;
            let length = usize::try_from(length)
                .map_err(|_| protobuf_wire_error("length-delimited field was too large"))?;
            if length > remaining.remaining() {
                return Err(protobuf_wire_error("length-delimited field exceeded input"));
            }
            let value = &remaining[..length];
            remaining.advance(length);
            Some(value)
        } else {
            prost::encoding::skip_field(
                wire_type,
                tag,
                &mut remaining,
                prost::encoding::DecodeContext::default(),
            )
            .map_err(protobuf_wire_error)?;
            None
        };
        let end = data.len() - remaining.remaining();
        fields.push(RawProtobufField {
            tag,
            raw: &data[start..end],
            length_delimited_value,
        });
    }
    Ok(fields)
}

fn required_length_delimited_value<'a>(
    field: &RawProtobufField<'a>,
    label: &str,
) -> Result<&'a [u8], StatsigErr> {
    field.length_delimited_value.ok_or_else(|| {
        hydration_error(
            HydrationFailureReason::InvalidProtoWireType,
            &format!("{label} was not length-delimited"),
        )
    })
}

fn replace_length_delimited_field(
    data: &[u8],
    tag: u32,
    value: &[u8],
) -> Result<Vec<u8>, StatsigErr> {
    let fields = parse_raw_protobuf_fields(data)?;
    let mut output = Vec::with_capacity(data.len().saturating_add(value.len()));
    for field in fields {
        if field.tag != tag {
            output.extend_from_slice(field.raw);
        }
    }
    append_length_delimited_field(&mut output, tag, value);
    Ok(output)
}

pub(super) fn append_length_delimited_field(output: &mut Vec<u8>, tag: u32, value: &[u8]) {
    prost::encoding::encode_key(tag, prost::encoding::WireType::LengthDelimited, output);
    prost::encoding::encode_varint(value.len() as u64, output);
    output.extend_from_slice(value);
}

fn delimited_protobuf_message(encoded: &[u8]) -> Result<&[u8], StatsigErr> {
    let mut remaining = encoded;
    let length = prost::decode_length_delimiter(&mut remaining).map_err(protobuf_wire_error)?;
    if length != remaining.remaining() {
        return Err(protobuf_wire_error(
            "length-delimited protobuf frame had trailing or missing bytes",
        ));
    }
    Ok(&remaining[..length])
}

pub(super) fn encode_delimited_message(message: &[u8]) -> Result<Vec<u8>, StatsigErr> {
    let mut encoded =
        Vec::with_capacity(prost::length_delimiter_len(message.len()) + message.len());
    prost::encode_length_delimiter(message.len(), &mut encoded)
        .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
    encoded.extend_from_slice(message);
    Ok(encoded)
}

fn protobuf_wire_error(error: impl std::fmt::Display) -> StatsigErr {
    StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string())
}

fn protobuf_return_value_raw(
    return_value: &Option<pb::ReturnValue>,
) -> Result<Option<Box<RawValue>>, StatsigErr> {
    let Some(return_value) = return_value else {
        return Ok(None);
    };
    let Some(value) = return_value.value.as_ref() else {
        return Ok(None);
    };
    match value {
        return_value::Value::RawValue(bytes) => serde_json::from_slice::<Box<RawValue>>(bytes)
            .map(Some)
            .map_err(|error| {
                hydration_error(
                    HydrationFailureReason::InvalidPlaceholder,
                    &error.to_string(),
                )
            }),
        return_value::Value::BoolValue(_) => Ok(None),
    }
}

pub(super) fn full_response_has_remote_marker(data: &mut ResponseData) -> Result<bool, StatsigErr> {
    data.rewind()?;
    let frame = ProtoStreamReader::new_for_response(data)?.read_next_delimited_proto()?;
    data.rewind()?;
    let envelope = decode_protobuf_envelope(&frame)?;
    Ok(
        decode_protobuf_envelope_kind(&envelope)? == pb::SpecsEnvelopeKind::TopLevel
            && protobuf_top_level_hint_for_mode(ProtobufResponseMode::Full, &envelope)?
                == Some(true),
    )
}

fn protobuf_top_level_hint_for_mode(
    response_mode: ProtobufResponseMode,
    top_level: &pb::SpecsEnvelope,
) -> Result<Option<bool>, StatsigErr> {
    let Some(top_level_data) =
        tolerate_malformed_full_response(response_mode, top_level_envelope_data(top_level))?
    else {
        return Ok(None);
    };
    let Some(may_have_remote_metadata) = tolerate_malformed_full_response(
        response_mode,
        protobuf_top_level_may_have_remote_metadata_hint(top_level_data),
    )?
    else {
        return Ok(None);
    };
    Ok(may_have_remote_metadata)
}

fn protobuf_top_level_may_have_remote_metadata_hint(
    data: &[u8],
) -> Result<Option<bool>, StatsigErr> {
    let probe = RemoteMetadataProbeTopLevel::decode(data)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))?;
    Ok(probe.may_have_remote_config_metadata)
}

pub(crate) fn protobuf_top_level_has_hydrated_sidecar_provenance(
    data: &[u8],
) -> Result<bool, StatsigErr> {
    let history = RemoteMetadataMarkerHistory::decode(data)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))?;
    // Mixed snapshots end in true because some references remain. Look for
    // the earlier hydration transition rather than requiring a final false.
    Ok(history
        .may_have_remote_config_metadata
        .windows(2)
        .any(|pair| pair == [true, false]))
}

/// A missing or false hydration hint does not make an inline-only declaration valid.
pub(crate) fn declares_unsupported_remote_metadata(
    kind: pb::SpecsEnvelopeKind,
    envelope: &pb::SpecsEnvelope,
) -> bool {
    let Some(data) = envelope.data.as_deref() else {
        return false;
    };
    match kind {
        // Only decode the top level to inspect its JSON if the wire bytes can contain the key.
        pb::SpecsEnvelopeKind::TopLevel if may_mention_remote_metadata(data) => {
            pb::SpecsTopLevel::decode(data)
                .is_ok_and(|top| json_maps_have_remote_metadata(&top.rest, ["override_rules"]))
        }
        pb::SpecsEnvelopeKind::ParamStore => {
            std::str::from_utf8(data).is_ok_and(raw_spec_has_unhydrated_remote_config_metadata)
        }
        pb::SpecsEnvelopeKind::FeatureGate | pb::SpecsEnvelopeKind::LayerConfig => {
            protobuf_spec_has_remote_metadata(data).unwrap_or(false)
        }
        _ => false,
    }
}

pub(crate) fn protobuf_spec_has_remote_metadata(data: &[u8]) -> Result<bool, StatsigErr> {
    let probe = RemoteMetadataProbeSpec::decode(data)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))?;
    Ok(probe.remote_config_metadata.is_some()
        || probe
            .rules
            .iter()
            .any(|rule| rule.remote_config_metadata.is_some()))
}

#[cfg(test)]
pub(super) fn parse_protobuf_envelopes(
    data: &mut ResponseData,
) -> Result<Vec<pb::SpecsEnvelope>, StatsigErr> {
    data.rewind()?;
    let mut reader = ProtoStreamReader::new(data);
    let mut envelopes = Vec::new();
    loop {
        let encoded = reader.read_next_delimited_proto()?;
        let envelope = decode_protobuf_envelope(encoded.as_ref())?;
        let is_done = pb::SpecsEnvelopeKind::try_from(envelope.kind).ok()
            == Some(pb::SpecsEnvelopeKind::Done);
        envelopes.push(envelope);
        if is_done {
            return Ok(envelopes);
        }
    }
}

pub(super) fn decode_protobuf_envelope(encoded: &[u8]) -> Result<pb::SpecsEnvelope, StatsigErr> {
    pb::SpecsEnvelope::decode_length_delimited(encoded)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))
}

fn decode_protobuf_envelope_kind(
    envelope: &pb::SpecsEnvelope,
) -> Result<pb::SpecsEnvelopeKind, StatsigErr> {
    pb::SpecsEnvelopeKind::try_from(envelope.kind)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))
}

fn decode_protobuf_spec(data: &[u8]) -> Result<pb::Spec, StatsigErr> {
    pb::Spec::decode(data)
        .map_err(|error| StatsigErr::ProtobufParseError(TAG.to_string(), error.to_string()))
}

fn dynamic_config_envelope_data(envelope: &pb::SpecsEnvelope) -> Result<&[u8], StatsigErr> {
    envelope.data.as_deref().ok_or_else(|| {
        hydration_error(
            HydrationFailureReason::MissingProtoData,
            "dynamic config protobuf envelope had no data",
        )
    })
}

fn top_level_envelope_data(envelope: &pb::SpecsEnvelope) -> Result<&[u8], StatsigErr> {
    envelope.data.as_deref().ok_or_else(|| {
        hydration_error(
            HydrationFailureReason::MissingProtoData,
            "top-level protobuf envelope had no data",
        )
    })
}

fn tolerate_malformed_full_response<T>(
    response_mode: ProtobufResponseMode,
    result: Result<T, StatsigErr>,
) -> Result<Option<T>, StatsigErr> {
    match result {
        Ok(value) => Ok(Some(value)),
        Err(_) if response_mode.tolerates_malformed_entities() => Ok(None),
        Err(error) => Err(error),
    }
}

#[cfg(test)]
pub(super) fn serialize_protobuf_envelopes(
    envelopes: &[pb::SpecsEnvelope],
) -> Result<Vec<u8>, StatsigErr> {
    let mut uncompressed = Vec::new();
    for envelope in envelopes {
        envelope
            .encode_length_delimited(&mut uncompressed)
            .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
    }

    let mut compressed = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::new(&mut compressed, 4096, 5, 22);
        writer
            .write_all(&uncompressed)
            .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
    }
    Ok(compressed)
}

pub(crate) fn remote_metadata_marker_without_metadata_error() -> StatsigErr {
    StatsigErr::ProtobufParseError(
        REMOTE_METADATA_MARKER_WITHOUT_METADATA_TAG.to_string(),
        REMOTE_METADATA_MARKER_WITHOUT_METADATA_MESSAGE.to_string(),
    )
}

#[cfg(test)]
#[path = "../__tests__/protobuf_cold_start_session_tests.rs"]
mod cold_start_tests;
