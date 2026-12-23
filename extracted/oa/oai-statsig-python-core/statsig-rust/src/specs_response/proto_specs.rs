use std::{
    borrow::Cow,
    collections::HashMap,
    io::{Cursor, Read, Write},
    sync::Arc,
    time::Instant,
};

use crate::spec_store::lazy_dynamic_configs::DeferredConfig;
use crate::specs_response::dynamic_config_load_mode::DynamicConfigLoadMode;
use prost::Message;
use serde_json::json;

use crate::{
    StatsigErr,
    evaluation::{
        dynamic_returnable::DynamicReturnable,
        dynamic_string::DynamicString,
        evaluation_data::ReturnableRef,
        evaluator_value::{EvaluatorArrayKeyMode, EvaluatorValue},
    },
    interned_str,
    interned_string::InternedString,
    interned_values::{InternedStore, interned_store::MmapProjectId},
    log_error_to_statsig_and_console,
    networking::ResponseData,
    observability::{ops_stats::OpsStatsForInstance, sdk_errors_observer::ErrorBoundaryEvent},
    specs_response::{
        explicit_params::ExplicitParameters,
        param_store_types::ParameterStore,
        parse_options::{SpecsResponseParseOptions, is_strict_full, with_parse_options},
        proto_compression::{ProtoCompression, ProtobufBody},
        proto_stream_reader::{BUFFER_SIZE, ProtoStreamReader},
        spec_types::UnavailableValues,
        spec_types::{
            Condition, ConditionMetadata, ConditionOperator, Rule, SharedControlExperiment, Spec,
            SpecsResponseFull,
        },
        specs_hash_map::{SpecDecodeStats, SpecPointer, SpecsHashMap},
        statsig_config_specs::{self as pb, any_value},
    },
};

use crate::specs_adapter::remote_config_value_hydrator::{
    HydrationFailureReason, HydrationPhase, PartialBlobRefresh, PartialHydration,
    ProtobufHydrationSession, RemoteConfigValueHydrator, ResolvedSpecValues, StoreHydrationOptions,
    VerifiedRemoteValues, protobuf_spec_bytes_have_remote_metadata,
    protobuf_top_level_has_hydrated_sidecar_provenance,
    remote_metadata_marker_without_metadata_error, rewrite_decoded_dynamic_config_envelope,
    rewrite_top_level_envelope, rewrite_top_level_envelope_with_remote_metadata,
};

mod map_reuse;
mod parser;
mod pending_configs;

use pending_configs::repair_carried_configs;
pub(crate) use pending_configs::repair_pending_blob_configs;

pub(crate) use map_reuse::{ProtobufMapChanges, ProtobufMapReuse};
use parser::ProtobufParser;

const TAG: &str = "ProtoSpecs";
const UNHYDRATED_REMOTE_CONFIG_METADATA_TAG: &str = "proto::RemoteConfigMetadata";
const UNHYDRATED_REMOTE_CONFIG_METADATA_MESSAGE: &str =
    "Remote config metadata reached the protobuf decoder before hydration";
// Keep decoded entity envelopes bounded while the hydrator's sliding download
// window keeps the global fanout full without turning the parser back into a
// response-sized buffer.
const MAX_PENDING_HYDRATION_ENVELOPES: usize = 128;
const MAX_PENDING_HYDRATION_BYTES: usize = 8 * 1024 * 1024;

// Keep verified SHAs from the current payload, including healthy siblings of a
// withheld config. Entries share parsed values without retaining original blob bytes.
pub(crate) type VerifiedRemoteConfigValues = HashMap<InternedString, Arc<VerifiedRemoteValues>>;

/// Immutable parse inputs from the same published snapshot.
pub(crate) struct ProtobufStoreParseBase<'a> {
    pub(crate) reuse_layer_map: bool,
    specs: &'a SpecsResponseFull,
    decode_stats: SpecDecodeStats,
    field_checksums: &'a SpecsFieldChecksums,
    verified_remote_values: &'a VerifiedRemoteConfigValues,
    pub(crate) partial_delta: Option<&'a PartialBlobRefresh<'a>>,
    pub(crate) pending_producer_configs: Option<&'a HashMap<InternedString, SpecPointer>>,
    pub(crate) unavailable: Option<&'a UnavailableValues>,
    pub(crate) map_reuse: Option<(&'a ProtobufMapReuse, &'a Arc<SpecsResponseFull>)>,
}

impl<'a> ProtobufStoreParseBase<'a> {
    pub(crate) fn new(
        specs: &'a SpecsResponseFull,
        decode_stats: SpecDecodeStats,
        field_checksums: &'a SpecsFieldChecksums,
        verified_remote_values: &'a VerifiedRemoteConfigValues,
    ) -> Self {
        Self {
            reuse_layer_map: false,
            specs,
            decode_stats,
            field_checksums,
            verified_remote_values,
            partial_delta: None,
            pending_producer_configs: None,
            unavailable: None,
            map_reuse: None,
        }
    }
    fn is_incomplete(&self, name: &InternedString) -> bool {
        self.unavailable
            .is_some_and(|slots| slots.contains_key(name))
            || self
                .pending_producer_configs
                .is_some_and(|pending| pending.contains_key(name))
    }
}

pub(crate) struct HydratedProtobufStoreUpdate {
    pub(crate) update: ProtobufUpdate,
    pub(crate) spec_decode_stats: SpecDecodeStats,
    pub(crate) hydrated_data_store_bytes: Option<Vec<u8>>,
    pub(crate) verified_remote_values: VerifiedRemoteConfigValues,
    pub(crate) partial_hydration: Option<PartialHydration>,
    pub(crate) map_changes: Option<ProtobufMapChanges>,
}

#[derive(Debug, PartialEq, Eq)]
pub(crate) enum ProtobufUpdate {
    Materialized {
        field_checksums: SpecsFieldChecksums,
        is_delta: bool,
    },
    CursorOnly {
        lcut: u64,
        checksum: String,
        field_checksums: SpecsFieldChecksums,
    },
}

// Field order is part of the V3 mmap format.
#[derive(
    Clone, Copy, Debug, Default, PartialEq, Eq, rkyv::Archive, rkyv::Serialize, rkyv::Deserialize,
)]
pub(crate) struct SpecsFieldChecksums {
    // Only an original protobuf JSON value establishes a reusable map digest.
    // Keep the five archived checksums compatible. Learn the wire digest on refresh.
    #[rkyv(with = rkyv::with::Skip)]
    pub(crate) experiment_to_layer_sha256: Option<[u8; 32]>,
    condition_map: u64,
    dynamic_configs: u64,
    feature_gates: u64,
    layer_configs: u64,
    param_stores: u64,
}

impl SpecsFieldChecksums {
    pub(crate) fn from_specs(specs: &SpecsResponseFull) -> Self {
        Self {
            experiment_to_layer_sha256: None,
            condition_map: sum_checksums(specs.condition_map.values().map(checksum_for_condition)),
            dynamic_configs: sum_checksums(specs.dynamic_configs.0.values().map(checksum_for_spec)),
            feature_gates: sum_checksums(specs.feature_gates.0.values().map(checksum_for_spec)),
            layer_configs: sum_checksums(specs.layer_configs.0.values().map(checksum_for_spec)),
            param_stores: sum_checksums(
                specs
                    .param_stores
                    .as_ref()
                    .map(|stores| stores.values().map(checksum_for_param_store))
                    .into_iter()
                    .flatten(),
            ),
        }
    }

    fn validate_envelope(&self, envelope: pb::SpecsEnvelope) -> Result<(), StatsigErr> {
        let envelope_data = validate_envelope_data("Checksums", envelope.data)?;
        let checksums = pb::RulesetsChecksums::decode(envelope_data)
            .map_err(|e| map_decode_err("RulesetsChecksums", e))?;
        let expected = &checksums.field_checksums;

        validate_field_checksum("condition_map", expected, self.condition_map)?;
        validate_field_checksum("dynamic_configs", expected, self.dynamic_configs)?;
        validate_field_checksum("feature_gates", expected, self.feature_gates)?;
        validate_field_checksum("layer_configs", expected, self.layer_configs)?;
        validate_field_checksum("param_stores", expected, self.param_stores)?;

        Ok(())
    }

    fn replace_for_entity(
        &mut self,
        kind: pb::SpecsEnvelopeKind,
        old_checksum: Option<u32>,
        new_checksum: Option<u32>,
    ) {
        let total = match kind {
            pb::SpecsEnvelopeKind::FeatureGate => &mut self.feature_gates,
            pb::SpecsEnvelopeKind::DynamicConfig => &mut self.dynamic_configs,
            pb::SpecsEnvelopeKind::LayerConfig => &mut self.layer_configs,
            pb::SpecsEnvelopeKind::ParamStore => &mut self.param_stores,
            pb::SpecsEnvelopeKind::Condition => &mut self.condition_map,
            _ => unreachable!(),
        };
        replace_checksum(total, old_checksum, new_checksum);
    }
}

/// Streams a hydrated protobuf copy while the main parser consumes the
/// response. Match the datastore key's codec (original coding, or Brotli if
/// HTTP already decoded the body). Discard if no remote metadata was hydrated.
struct HydratedProtobufDataStoreCapture {
    writer: HydratedProtobufDataStoreWriter,
    saw_remote_metadata: bool,
}

enum HydratedProtobufDataStoreWriter {
    Brotli(Box<brotli::CompressorWriter<Vec<u8>>>),
    Zstd(zstd::stream::write::Encoder<'static, Vec<u8>>),
}

impl HydratedProtobufDataStoreCapture {
    fn new(compression: ProtoCompression) -> Result<Self, StatsigErr> {
        let writer = match compression {
            ProtoCompression::Brotli => HydratedProtobufDataStoreWriter::Brotli(Box::new(
                // Rebuilding the hydrated datastore snapshot is on the full-sync
                // path. Favor encoder CPU over compression density while keeping
                // the same Brotli format and decoded protobuf bytes for readers.
                brotli::CompressorWriter::new(Vec::new(), BUFFER_SIZE, 2, 22),
            )),
            ProtoCompression::Zstd => HydratedProtobufDataStoreWriter::Zstd(
                zstd::stream::write::Encoder::new(Vec::new(), 3)
                    .map_err(|error| StatsigErr::SerializationError(error.to_string()))?,
            ),
        };

        Ok(Self {
            writer,
            saw_remote_metadata: false,
        })
    }

    fn write_frame(&mut self, frame: &[u8]) -> Result<(), StatsigErr> {
        let result = match &mut self.writer {
            HydratedProtobufDataStoreWriter::Brotli(writer) => writer.write_all(frame),
            HydratedProtobufDataStoreWriter::Zstd(writer) => writer.write_all(frame),
        };
        result.map_err(|error| StatsigErr::SerializationError(error.to_string()))
    }

    fn mark_remote_metadata(&mut self) {
        self.saw_remote_metadata = true;
    }

    // The ordinary capture streams directly into compression. Only mixed
    // snapshots need a second streaming pass to restore the header's remote
    // marker; never buffer the entire uncompressed DCS to postpone that choice.
    fn finish_with_deferred_configs(
        self,
        has_deferred: bool,
    ) -> Result<Option<Vec<u8>>, StatsigErr> {
        let compression = match &self.writer {
            HydratedProtobufDataStoreWriter::Brotli(_) => ProtoCompression::Brotli,
            HydratedProtobufDataStoreWriter::Zstd(_) => ProtoCompression::Zstd,
        };
        // Finalize the first compressed copy. With no deferred configs, its
        // marker=false header is already correct and no second pass is needed.
        let bytes = self.finish()?;
        if !has_deferred {
            return Ok(bytes);
        }
        // No rewritten values means there is no hydrated copy to retain;
        // the datastore writer can use the original response instead.
        let Some(bytes) = bytes else {
            return Ok(None);
        };
        // Read the captured bytes locally using their original codec. These
        // headers select the decompressor; this does not issue an HTTP request.
        let headers = HashMap::from([
            (
                "content-type".to_owned(),
                "application/octet-stream".to_owned(),
            ),
            (
                "content-encoding".to_owned(),
                compression.content_encoding().to_owned(),
            ),
        ]);
        let mut data = ResponseData::from_bytes_with_headers(bytes, Some(headers));
        let mut reader = ProtoStreamReader::new_for_response(&mut data)?;
        // Full snapshots start with the top-level header. Rewrite only that
        // frame so the saved response advertises its remaining remote refs.
        let first = reader.read_next_delimited_proto()?;
        let envelope = pb::SpecsEnvelope::decode_length_delimited(first.as_ref())
            .map_err(|error| map_decode_err("SpecsEnvelope", error))?;
        let mut capture = Self::new(compression)?;
        // The first capture already contained hydrated values. Carry that
        // fact into the new writer so finish() retains its output.
        capture.mark_remote_metadata();
        capture.write_frame(&rewrite_top_level_envelope_with_remote_metadata(
            first.as_ref(),
            &envelope,
            true,
        )?)?;
        // Stream the remaining frames into the new compressor unchanged:
        // eager A keeps its downloaded values and lazy B keeps its reference.
        // This holds the compressed copies plus frame/codec buffers, without
        // collecting the full uncompressed response or downloading values again.
        loop {
            let frame = reader.read_next_delimited_proto()?;
            // Full responses may contain malformed envelopes that the parser
            // deliberately skipped. Preserve them without tightening validation.
            let is_done = pb::SpecsEnvelope::decode_length_delimited(frame.as_ref())
                .is_ok_and(|envelope| envelope.kind == pb::SpecsEnvelopeKind::Done as i32);
            capture.write_frame(frame.as_ref())?;
            if is_done {
                break;
            }
        }
        capture.finish()
    }

    fn finish(self) -> Result<Option<Vec<u8>>, StatsigErr> {
        if !self.saw_remote_metadata {
            return Ok(None);
        }

        let bytes = match self.writer {
            HydratedProtobufDataStoreWriter::Brotli(writer) => writer.into_inner(),
            HydratedProtobufDataStoreWriter::Zstd(writer) => writer
                .finish()
                .map_err(|error| StatsigErr::SerializationError(error.to_string()))?,
        };

        Ok(Some(bytes))
    }
}

/// One bounded, ordered parser entry waiting for a shared remote-value
/// download batch. Non-dynamic entities are queued too, so dynamic configs
/// separated by other entity kinds still share the same download fanout while
/// every mutation and datastore frame remains in wire order.
enum PendingEntityUpdate {
    Dynamic(Box<PendingDynamicConfigUpdate>),
    Other {
        kind: pb::SpecsEnvelopeKind,
        envelope: pb::SpecsEnvelope,
        tolerates_malformed_entity: bool,
        raw_frame: Option<Vec<u8>>,
    },
}

/// Response-wide state shared by pending-entity preparation and publication.
struct PendingEntityParserContext<'a, 'h> {
    parser: ProtobufParser<'a>,
    hydrated_sidecar_provenance: bool,
    hydration: &'a mut ProtobufHydrationSession<'h>,
    mmap_project_id: MmapProjectId,
    // Permission to defer eligible configs during this parse.
    defer_lazy_dynamic_configs: bool,
    // Whether this response actually left any config as a remote reference.
    saw_deferred_config: bool,
    spec_decode_stats: SpecDecodeStats,
    pending_base: Option<&'a PartialBlobRefresh<'a>>,
    parse_base: ProtobufStoreParseBase<'a>,
    next_verified_values: Cow<'a, VerifiedRemoteConfigValues>,
    unavailable_values: UnavailableValues,
    failed_by_config: HashMap<InternedString, HashMap<String, HydrationFailureReason>>,
}

impl PendingEntityParserContext<'_, '_> {
    fn record_remote_values(&mut self, name: &InternedString, values: Option<ResolvedSpecValues>) {
        if !self.unavailable_values.is_empty() {
            self.unavailable_values.remove(name);
            self.failed_by_config.remove(name);
        }
        if let Some(values) = values {
            if !values.unavailable_slots.is_empty() {
                self.failed_by_config
                    .insert(name.clone(), values.failed_blobs);
                self.unavailable_values
                    .insert(name.clone(), values.unavailable_slots);
            }
            self.next_verified_values
                .to_mut()
                .insert(name.clone(), Arc::new(values.provenance));
        } else {
            self.next_verified_values.to_mut().remove(name);
        }
    }
}

/// Bounded, ordered entity work waiting for the next shared hydration batch.
#[derive(Default)]
struct PendingEntityBatch {
    updates: Vec<PendingEntityUpdate>,
    bytes: usize,
}

impl PendingEntityBatch {
    fn push(&mut self, update: PendingEntityUpdate, raw_envelope_len: usize) {
        self.updates.push(update);
        self.bytes = self.bytes.saturating_add(raw_envelope_len);
    }

    fn should_flush(&self, context: &PendingEntityParserContext<'_, '_>) -> bool {
        context.parser.remote_metadata_hint() != Some(true)
            || self.updates.len() >= MAX_PENDING_HYDRATION_ENVELOPES
            || self.bytes >= MAX_PENDING_HYDRATION_BYTES
    }
}

enum PendingDynamicConfigUpdate {
    // A matching mmap/current value needs no decode or download when there is
    // no datastore sidecar to rewrite.
    Reused {
        name: InternedString,
        spec_pointer: SpecPointer,
        // Deferred configs keep their remote references in the cache snapshot.
        raw_frame: Option<Vec<u8>>,
    },
    Decoded(Box<PendingDecodedDynamicConfigUpdate>),
}

struct PendingDecodedDynamicConfigUpdate {
    envelope: pb::SpecsEnvelope,
    spec: pb::Spec,
    name: InternedString,
    reused: Option<SpecPointer>,
    verify_reused_against_decoded: bool,
    tolerates_malformed_entity: bool,
    has_remote_metadata: bool,
    raw_frame: Option<Vec<u8>>,
}

pub fn deserialize_protobuf(
    ops_stats: &OpsStatsForInstance,
    current_specs: &SpecsResponseFull, /* Intentionally immutable so we can continue using it if parsing fails */
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
) -> Result<(), StatsigErr> {
    deserialize_protobuf_with_options(
        ops_stats,
        current_specs,
        next_specs,
        data,
        SpecsResponseParseOptions::default(),
    )
}

/// Decodes an uncompressed, length-delimited protobuf specs stream from its
/// current position. Uses the same parsing defaults as `deserialize_protobuf`.
/// The reader may be borrowed and does not need to support seeking.
pub fn deserialize_protobuf_from_reader(
    ops_stats: &OpsStatsForInstance,
    current_specs: &SpecsResponseFull,
    next_specs: &mut SpecsResponseFull,
    reader: &mut dyn Read,
) -> Result<(), StatsigErr> {
    let current_field_checksums = SpecsFieldChecksums::from_specs(current_specs);
    if matches!(
        deserialize_protobuf_from_stream(
            ops_stats,
            ProtobufStoreParseBase::new(
                current_specs,
                SpecDecodeStats::default(),
                &current_field_checksums,
                &Default::default()
            ),
            next_specs,
            ProtoStreamReader::from_reader(reader),
            SpecsResponseParseOptions::default(),
        )?,
        ProtobufUpdate::CursorOnly { .. }
    ) {
        next_specs.copy_previous_values_from(current_specs);
    }

    Ok(())
}

pub fn deserialize_protobuf_with_options(
    ops_stats: &OpsStatsForInstance,
    current_specs: &SpecsResponseFull, /* Intentionally immutable so we can continue using it if parsing fails */
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
    options: SpecsResponseParseOptions,
) -> Result<(), StatsigErr> {
    let current_field_checksums = SpecsFieldChecksums::from_specs(current_specs);
    if matches!(
        with_parse_options(options, || {
            deserialize_protobuf_from_stream(
                ops_stats,
                ProtobufStoreParseBase::new(
                    current_specs,
                    SpecDecodeStats::default(),
                    &current_field_checksums,
                    &Default::default(),
                ),
                next_specs,
                ProtoStreamReader::new_for_response(data)?,
                options,
            )
        })?,
        ProtobufUpdate::CursorOnly { .. }
    ) {
        next_specs.copy_previous_values_from(current_specs);
    }

    Ok(())
}

/// Parses and hydrates one compressed protobuf response in the same envelope
/// loop. The reader stays on the original compressed body; only the synchronous
/// mutation steps enter mmap/decode-stat thread-local scopes, so no
/// thread-local state survives a remote-value await.
#[cfg(test)]
pub(crate) async fn deserialize_protobuf_for_store_with_hydration(
    ops_stats: &OpsStatsForInstance,
    current_specs: &SpecsResponseFull,
    previous_spec_decode_stats: SpecDecodeStats,
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
    hydrator: &RemoteConfigValueHydrator,
    options: StoreHydrationOptions<'_>,
) -> Result<HydratedProtobufStoreUpdate, StatsigErr> {
    let current_field_checksums = SpecsFieldChecksums::from_specs(current_specs);
    let current_verified_values = VerifiedRemoteConfigValues::new();
    prepare_protobuf_store_update(
        ops_stats,
        ProtobufStoreParseBase::new(
            current_specs,
            previous_spec_decode_stats,
            &current_field_checksums,
            &current_verified_values,
        ),
        next_specs,
        data,
        hydrator,
        options,
    )
    .await
}

pub(crate) async fn prepare_protobuf_store_update(
    ops_stats: &OpsStatsForInstance,
    base: ProtobufStoreParseBase<'_>,
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
    hydrator: &RemoteConfigValueHydrator,
    options: StoreHydrationOptions<'_>,
) -> Result<HydratedProtobufStoreUpdate, StatsigErr> {
    let mut hydration =
        hydrator.begin_protobuf_hydration_with_trigger(options.source_url, options.sync_trigger);
    hydration.discard_parsed_bodies = !options.capture_data_store_bytes;
    hydration.pending_proofs = options.pending_proofs;
    hydration.published_values = options.published_values;
    let started_at = Instant::now();
    let partial = base.partial_delta;
    let result = async {
        let mut result = deserialize_protobuf_for_store_with_hydration_inner(
            ops_stats,
            base,
            next_specs,
            data,
            &mut hydration,
            options,
        )
        .await?;
        if let (Some(refresh), ProtobufUpdate::Materialized { is_delta: true, .. }) =
            (partial, &result.update)
        {
            let repaired = repair_carried_configs(
                &mut hydration,
                options,
                refresh,
                &result.verified_remote_values,
            )
            .await?;
            result
                .spec_decode_stats
                .with_mmap_project(options.mmap_project_id, || {
                    for (name, spec) in repaired.configs {
                        next_specs.dynamic_configs.insert(name, spec);
                    }
                });
            result.verified_remote_values.extend(repaired.verified);
        }
        Ok(result)
    }
    .await;
    hydrator.log_phase_latency(started_at.elapsed(), HydrationPhase::ProtobufResponse);
    hydration.finish(result.as_ref().map(|_| ()));
    result
}

async fn deserialize_protobuf_for_store_with_hydration_inner<'a>(
    ops_stats: &OpsStatsForInstance,
    base: ProtobufStoreParseBase<'a>,
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
    hydration: &mut ProtobufHydrationSession<'a>,
    options: StoreHydrationOptions<'_>,
) -> Result<HydratedProtobufStoreUpdate, StatsigErr> {
    let ProtobufStoreParseBase {
        specs: current_specs,
        decode_stats: previous_spec_decode_stats,
        field_checksums: current_field_checksums,
        verified_remote_values: current_verified_values,
        partial_delta,
        pending_producer_configs,
        map_reuse,
        ..
    } = base;
    let StoreHydrationOptions {
        mmap_project_id,
        capture_data_store_bytes,
        parse_options,
        allow_partial_full_response,
        ..
    } = options;
    let mut data_store_capture: Option<HydratedProtobufDataStoreCapture> = None;
    let mut pending_entity_batch = PendingEntityBatch::default();
    let data_store_compression = ProtobufBody::from_response(data)
        .map_or(ProtoCompression::Brotli, ProtobufBody::storage_codec);

    let mut parser = ProtobufParser::new(
        ops_stats,
        base.reuse_layer_map,
        current_specs,
        previous_spec_decode_stats,
        current_field_checksums,
        next_specs,
        parse_options,
    )?;
    parser.map_reuse = map_reuse;
    let mut parser_context = PendingEntityParserContext {
        parser,
        hydrated_sidecar_provenance: false,
        hydration,
        mmap_project_id,
        defer_lazy_dynamic_configs: parse_options.should_defer_lazy_dynamic_configs(),
        saw_deferred_config: false,
        spec_decode_stats: SpecDecodeStats::default(),
        pending_base: partial_delta,
        parse_base: base,
        next_verified_values: Cow::default(),
        unavailable_values: UnavailableValues::new(),
        failed_by_config: HashMap::new(),
    };

    data.rewind()?;
    let mut reader = ProtoStreamReader::new_for_response(data)?;

    loop {
        let proto_msg_bytes = parser_context.parser.read_frame(&mut reader)?;
        // Keep the raw frame for hydration capture without copying the decoder input.
        let Some((envelope_kind, env)) = parser_context
            .parser
            .decode_envelope(proto_msg_bytes.clone())?
        else {
            flush_pending_entity_updates(
                &mut parser_context,
                &mut pending_entity_batch,
                &mut data_store_capture,
            )
            .await?;
            if let Some(capture) = data_store_capture.as_mut() {
                capture.write_frame(proto_msg_bytes.as_ref())?;
            }
            continue;
        };

        let mut data_store_frame = None;
        let is_entity_envelope = matches!(
            envelope_kind,
            pb::SpecsEnvelopeKind::FeatureGate
                | pb::SpecsEnvelopeKind::DynamicConfig
                | pb::SpecsEnvelopeKind::LayerConfig
                | pb::SpecsEnvelopeKind::ParamStore
                | pb::SpecsEnvelopeKind::Condition
        );

        if !is_entity_envelope {
            // Entity updates batch remote-value downloads for concurrency.
            // Flush before control envelopes so deletions, checksums, and
            // completion observe every preceding entity update.
            flush_pending_entity_updates(
                &mut parser_context,
                &mut pending_entity_batch,
                &mut data_store_capture,
            )
            .await?;
        }

        match envelope_kind {
            pb::SpecsEnvelopeKind::Done => {
                if parser_context.parser.options.is_strict_full() {
                    reader.validate_eof()?;
                }
                // The producer only sets the marker when this response
                // actually carries remote metadata. Reject a mismatched
                // response before the candidate snapshot can be published.
                if parser_context.parser.remote_metadata_hint() == Some(true)
                    && !parser_context.hydration.saw_remote_metadata()
                    && !parser_context.saw_deferred_config
                {
                    return Err(remote_metadata_marker_without_metadata_error());
                }
                // An overwritten failure can still have discarded the offline writer's frames.
                let needs_sidecar_retry = capture_data_store_bytes
                    && !parser_context.parser.is_delta()
                    && parser_context.hydration.is_degraded();
                let update = parser_context
                    .spec_decode_stats
                    .with_mmap_project(parser_context.mmap_project_id, || {
                        parser_context.parser.finish(&env.checksum)
                    })?;
                if let Some(capture) = data_store_capture.as_mut() {
                    capture.write_frame(proto_msg_bytes.as_ref())?;
                }
                // All configs have now been seen. Keep any downloaded eager
                // values alongside deferred references, fixing the header if
                // needed rather than discarding the mixed cache copy.
                let hydrated_data_store_bytes = data_store_capture
                    .map(|capture| {
                        capture.finish_with_deferred_configs(parser_context.saw_deferred_config)
                    })
                    .transpose()?
                    .flatten();
                // A cursor update leaves the store's existing verification index in place.
                let verified_remote_values = match update {
                    ProtobufUpdate::CursorOnly { .. } => VerifiedRemoteConfigValues::new(),
                    ProtobufUpdate::Materialized { .. } => {
                        parser_context.next_verified_values.into_owned()
                    }
                };
                return Ok(HydratedProtobufStoreUpdate {
                    update,
                    spec_decode_stats: parser_context.spec_decode_stats,
                    hydrated_data_store_bytes,
                    verified_remote_values,
                    map_changes: parser_context.parser.map_changes.take(),
                    partial_hydration: PartialHydration::from_failures(
                        parser_context.unavailable_values,
                        parser_context
                            .failed_by_config
                            .into_values()
                            .flatten()
                            .collect(),
                        needs_sidecar_retry,
                    ),
                });
            }
            pb::SpecsEnvelopeKind::TopLevel => {
                let top_level_hydrated_sidecar_provenance = env
                    .data
                    .as_deref()
                    .map(protobuf_top_level_has_hydrated_sidecar_provenance)
                    .transpose()?
                    .unwrap_or(false);
                let rewritten_top_level = (capture_data_store_bytes
                    && !parser_context.parser.is_delta())
                .then(|| rewrite_top_level_envelope(proto_msg_bytes.as_ref(), &env));

                let accepted = parser_context.spec_decode_stats.with_mmap_project(
                    parser_context.mmap_project_id,
                    || {
                        with_parse_options(parse_options, || {
                            parser_context.parser.handle_top_level(env)
                        })
                    },
                )?;
                if accepted {
                    let is_delta = parser_context.parser.is_delta();
                    let may_have_remote_metadata =
                        parser_context.parser.remote_metadata_hint() == Some(true);
                    parser_context.hydration.set_response_type(is_delta);
                    if allow_partial_full_response && !is_delta {
                        parser_context.hydration.enable_partial_hydration();
                    }
                    if may_have_remote_metadata {
                        parser_context
                            .hydration
                            .set_previous_configs(current_verified_values);
                    }
                    parser_context.next_verified_values = if is_delta {
                        Cow::Borrowed(current_verified_values)
                    } else {
                        Cow::default()
                    };
                    parser_context.hydrated_sidecar_provenance =
                        top_level_hydrated_sidecar_provenance;
                    if capture_data_store_bytes
                        && !is_delta
                        && !parser_context.hydration.is_degraded()
                        && may_have_remote_metadata
                    {
                        if data_store_capture.is_none() {
                            data_store_capture = Some(HydratedProtobufDataStoreCapture::new(
                                data_store_compression,
                            )?);
                        }
                        data_store_frame = Some(
                            rewritten_top_level.expect("full top-level capture was prepared")?,
                        );
                    }
                }
            }
            kind @ (pb::SpecsEnvelopeKind::FeatureGate
            | pb::SpecsEnvelopeKind::DynamicConfig
            | pb::SpecsEnvelopeKind::LayerConfig
            | pb::SpecsEnvelopeKind::ParamStore
            | pb::SpecsEnvelopeKind::Condition) => {
                let pending = prepare_pending_entity_update(
                    &mut parser_context,
                    kind,
                    env,
                    proto_msg_bytes.as_ref(),
                    data_store_capture.is_some(),
                )?;

                let Some(pending) = pending else {
                    // A malformed full-response entity is tolerated, but any
                    // earlier queued entities still need to publish first.
                    flush_pending_entity_updates(
                        &mut parser_context,
                        &mut pending_entity_batch,
                        &mut data_store_capture,
                    )
                    .await?;
                    if let Some(capture) = data_store_capture.as_mut() {
                        capture.write_frame(proto_msg_bytes.as_ref())?;
                    }
                    continue;
                };

                pending_entity_batch.push(pending, proto_msg_bytes.as_ref().len());
                if pending_entity_batch.should_flush(&parser_context) {
                    flush_pending_entity_updates(
                        &mut parser_context,
                        &mut pending_entity_batch,
                        &mut data_store_capture,
                    )
                    .await?;
                } else {
                    // Keep newly discovered remote values moving without
                    // treating a full download window as a parser boundary.
                    parser_context.hydration.advance_download_window().await?;
                }

                // Queued entity frames are written by the ordered flush, not
                // by the generic bottom-of-loop capture path below.
                continue;
            }
            pb::SpecsEnvelopeKind::Deletions => {
                let deleted = parser_context
                    .spec_decode_stats
                    .with_mmap_project(parser_context.mmap_project_id, || {
                        parser_context.parser.handle_deletions(env, true)
                    })?;
                for name in deleted.into_iter().flatten() {
                    let name = InternedString::from_string(name);
                    parser_context.hydration.clear_pending_config(&name);
                    parser_context.record_remote_values(&name, None);
                }
            }
            pb::SpecsEnvelopeKind::Checksums => {
                parser_context
                    .spec_decode_stats
                    .with_mmap_project(parser_context.mmap_project_id, || {
                        parser_context.parser.handle_checksums(env)
                    })?;
            }
            pb::SpecsEnvelopeKind::CopyPrev => {
                parser_context.parser.handle_copy_prev()?;
                // A poll can receive a full fallback. Only CopyPrev identifies a wire delta.
                if let Some(refresh) = partial_delta {
                    parser_context.parser.pending_producer_configs = pending_producer_configs;
                    parser_context.hydration.retain_previous_configs(refresh);
                }
            }
            pb::SpecsEnvelopeKind::Unknown => {
                return make_proto_parse_error("SpecsEnvelope", "Unknown envelope kind");
            }
        };

        if let Some(capture) = data_store_capture.as_mut() {
            capture.write_frame(
                data_store_frame
                    .as_deref()
                    .unwrap_or_else(|| proto_msg_bytes.as_ref()),
            )?;
        }
    }
}

fn prepare_pending_entity_update(
    context: &mut PendingEntityParserContext<'_, '_>,
    kind: pb::SpecsEnvelopeKind,
    envelope: pb::SpecsEnvelope,
    raw_envelope: &[u8],
    capture_hydrated_frame: bool,
) -> Result<Option<PendingEntityUpdate>, StatsigErr> {
    // Only the deferred transition copies specs and needs decode accounting.
    let tolerates_malformed_entity = if context.parser.is_deferred_delta() {
        context
            .spec_decode_stats
            .with_mmap_project(context.mmap_project_id, || {
                context.parser.prepare_entity_update()
            })?
    } else {
        context.parser.prepare_entity_update()?
    };
    if let Some(changes) = &mut context.parser.map_changes {
        changes.record_entity(kind, &envelope.name);
    }
    let raw_frame = capture_hydrated_frame.then(|| raw_envelope.to_vec());

    if kind != pb::SpecsEnvelopeKind::DynamicConfig {
        return Ok(Some(PendingEntityUpdate::Other {
            kind,
            envelope,
            tolerates_malformed_entity,
            raw_frame,
        }));
    }

    if context.defer_lazy_dynamic_configs {
        if let Some(bytes) = envelope.data.as_deref() {
            if let Ok(spec) = pb::Spec::decode(bytes) {
                if DynamicConfigLoadMode::from_protobuf_spec(&spec) == DynamicConfigLoadMode::Lazy
                    && protobuf_spec_has_remote_metadata(&spec)
                {
                    if context.parser.remote_metadata_hint() != Some(true) {
                        return Err(unhydrated_remote_config_metadata_error());
                    }
                    context.hydration.mark_remote_metadata();
                    let deferred = match DeferredConfig::from_protobuf(bytes, &envelope.checksum) {
                        Ok(config) => config,
                        Err(error) => {
                            finish_entity_parse_result(
                                context.parser.ops_stats,
                                Err(error),
                                tolerates_malformed_entity,
                            )?;
                            return Ok(None);
                        }
                    };
                    // Publish this config as pending in memory. Its original frame
                    // must also survive for the datastore copy, which cannot
                    // serialize the in-memory deferred pointer as ready values.
                    context.saw_deferred_config = true;
                    deferred.bind_source(context.hydration.source_url());
                    return Ok(Some(PendingEntityUpdate::Dynamic(Box::new(
                        PendingDynamicConfigUpdate::Reused {
                            name: InternedString::from_str_ref(&envelope.name),
                            spec_pointer: SpecPointer::from_deferred(deferred),
                            raw_frame,
                        },
                    ))));
                }
            }
        }
    }
    let (name, candidates) =
        context
            .spec_decode_stats
            .with_mmap_project(context.mmap_project_id, || {
                let name = InternedString::from_str_ref(&envelope.name);
                // The writer must decode every wire entity, even on a checksum hit.
                if context.parser.options.is_strict_full()
                    || context.parse_base.is_incomplete(&name)
                    || context
                        .pending_base
                        .is_some_and(|base| base.was_pending(&name))
                {
                    return (name, None);
                }
                let candidates = SpecCandidates::new(
                    &envelope.checksum,
                    InternedStore::try_get_preloaded_dynamic_config(&name),
                    context.parser.current_specs.dynamic_configs.get(&name),
                );
                (name, candidates)
            });
    // Hydrated sidecars retain the producer checksum even when their values
    // change. Remote slots also need proof before a whole spec can be reused.
    let may_skip_decode = !capture_hydrated_frame
        && !context.hydrated_sidecar_provenance
        && (envelope.data.is_some() || context.parser.remote_metadata_hint() != Some(true));
    if may_skip_decode {
        if let Some(spec_pointer) = candidates.as_ref().and_then(|candidates| {
            candidates.match_wire(
                &envelope,
                context.parser.options.should_preserve_session_update_mode(),
            )
        }) {
            return Ok(Some(PendingEntityUpdate::Dynamic(Box::new(
                PendingDynamicConfigUpdate::Reused {
                    name,
                    spec_pointer,
                    raw_frame: None,
                },
            ))));
        }
    }

    let envelope_data = match validate_envelope_data("DynamicConfig", envelope.data.as_deref()) {
        Ok(data) => data,
        Err(error) => {
            finish_entity_parse_result(
                context.parser.ops_stats,
                Err(error),
                tolerates_malformed_entity,
            )?;
            return Ok(None);
        }
    };
    let spec = match pb::Spec::decode(envelope_data) {
        Ok(spec) => spec,
        Err(error) => {
            finish_entity_parse_result(
                context.parser.ops_stats,
                Err(map_decode_err("DynamicConfig", error)),
                tolerates_malformed_entity,
            )?;
            return Ok(None);
        }
    };
    let mut reused = candidates.as_ref().and_then(|candidates| {
        candidates.matching(
            spec.served_version,
            spec.session_update_mode.as_deref(),
            context.parser.options.should_preserve_session_update_mode(),
        )
    });

    let has_remote_metadata = protobuf_spec_has_remote_metadata(&spec);
    if has_remote_metadata {
        context.hydration.mark_remote_metadata();
        // Remote hydration is an explicit producer opt-in. A missing or false
        // top-level marker must not make a markerless response hydrate.
        if context.parser.remote_metadata_hint() != Some(true) {
            return Err(unhydrated_remote_config_metadata_error());
        }
        let mapped_values = InternedStore::mapped_config_values(context.mmap_project_id, &name);
        context.hydration.set_previous_mmap_values(mapped_values);
        let mut remote_values_ready = context
            .hydration
            .register_config_references(&name, &spec, None)?;
        let mut verified = false;
        if let (Some(candidates), Some(values)) = (
            &candidates,
            context.parse_base.verified_remote_values.get(&name),
        ) {
            let candidate =
                context
                    .spec_decode_stats
                    .with_mmap_project(context.mmap_project_id, || {
                        let current = candidates.current?;
                        if current.view().served_version() != spec.served_version {
                            return None;
                        }
                        if !existing_verified_values_match(current, &spec, values) {
                            if remote_values_ready {
                                return None;
                            }
                            let bodies = existing_hydrated_values(current, &spec, Some(values))?;
                            if !context.hydration.seed_verified_values(bodies) {
                                return None;
                            }
                            remote_values_ready = true;
                        }
                        if context.parser.options.should_preserve_session_update_mode() {
                            current.with_session_update_mode(spec.session_update_mode.as_deref())
                        } else {
                            Some(current.clone())
                        }
                    });
            if let Some(candidate) = candidate {
                reused = Some(candidate);
                verified = true;
            }
        }
        // A matching config checksum alone cannot verify the remote value in each slot.
        if !verified {
            if let (Some(candidate), Some(values)) = (reused.as_ref(), mapped_values) {
                verified = context
                    .spec_decode_stats
                    .with_mmap_project(context.mmap_project_id, || {
                        existing_verified_values_match(candidate, &spec, values)
                    });
            }
        }
        if !remote_values_ready {
            if let Some(candidate_values) = reused.as_ref().and_then(|spec_pointer| {
                context
                    .spec_decode_stats
                    .with_mmap_project(context.mmap_project_id, || {
                        existing_hydrated_values(spec_pointer, &spec, None)
                    })
            }) {
                // A snapshot loaded before this SDK verified the blob has no
                // provenance. Keep the conservative exact-wire verification path.
                verified |= context.hydration.seed_verified_values(candidate_values);
            }
        }
        if !verified {
            reused = None;
        }
    }

    Ok(Some(PendingEntityUpdate::Dynamic(Box::new(
        PendingDynamicConfigUpdate::Decoded(Box::new(PendingDecodedDynamicConfigUpdate {
            envelope,
            spec,
            name,
            reused,
            verify_reused_against_decoded: context.hydrated_sidecar_provenance,
            tolerates_malformed_entity,
            has_remote_metadata,
            raw_frame,
        })),
    ))))
}

fn existing_verified_values_match(
    existing: &SpecPointer,
    incoming: &pb::Spec,
    verified: &VerifiedRemoteValues,
) -> bool {
    let existing = existing.view();
    if existing.rules_len() != incoming.rules.len() {
        return false;
    }
    let matches = |metadata: &pb::RemoteConfigValueMetadata, value: ReturnableRef<'_>| {
        verified
            .get(&metadata.sha256)
            .is_some_and(|entry| entry.matches_value(metadata, &value.to_owned()))
    };
    if incoming
        .remote_config_metadata
        .as_ref()
        .is_some_and(|metadata| !matches(metadata, existing.default_value()))
    {
        return false;
    }
    incoming.rules.iter().enumerate().all(|(index, rule)| {
        let old = existing.rule(index);
        old.id().as_str() == rule.id
            && rule
                .remote_config_metadata
                .as_ref()
                .is_none_or(|metadata| matches(metadata, old.return_value()))
    })
}

fn existing_hydrated_values(
    existing: &SpecPointer,
    incoming: &pb::Spec,
    proofs: Option<&VerifiedRemoteValues>,
) -> Option<HashMap<String, Arc<Vec<u8>>>> {
    let existing = existing.view();
    if existing.rules_len() != incoming.rules.len() {
        return None;
    }

    let mut verified = HashMap::new();
    if let Some(metadata) = incoming.remote_config_metadata.as_ref() {
        insert_existing_hydrated_value(&mut verified, existing.default_value(), metadata, proofs)?;
    }

    for (index, rule) in incoming.rules.iter().enumerate() {
        let existing_rule = existing.rule(index);
        if existing_rule.id().as_str() != rule.id {
            return None;
        }
        if let Some(metadata) = rule.remote_config_metadata.as_ref() {
            insert_existing_hydrated_value(
                &mut verified,
                existing_rule.return_value(),
                metadata,
                proofs,
            )?;
        }
    }

    Some(verified)
}

fn insert_existing_hydrated_value(
    verified: &mut HashMap<String, Arc<Vec<u8>>>,
    value: ReturnableRef<'_>,
    metadata: &pb::RemoteConfigValueMetadata,
    proofs: Option<&VerifiedRemoteValues>,
) -> Option<()> {
    if proofs
        .and_then(|p| p.get(&metadata.sha256))
        .is_some_and(|proof| proof.matches_value(metadata, &value.to_owned()))
    {
        return Some(());
    }
    // Archived returnables retain parsed JSON, not its original wire bytes.
    // Reuse only when serialization exactly reconstructs the producer's
    // authenticated bytes; whitespace, key-order, or numeric-lexeme changes
    // safely fall back to the normal verified download path.
    let bytes = serde_json::to_vec(&value.to_owned()).ok()?;
    if bytes.len() as u64 != metadata.byte_length {
        return None;
    }

    if let Some(existing) = verified.get(&metadata.sha256) {
        return (existing.as_slice() == bytes.as_slice()).then_some(());
    }

    verified.insert(metadata.sha256.clone(), Arc::new(bytes));
    Some(())
}

async fn flush_pending_entity_updates(
    context: &mut PendingEntityParserContext<'_, '_>,
    batch: &mut PendingEntityBatch,
    data_store_capture: &mut Option<HydratedProtobufDataStoreCapture>,
) -> Result<(), StatsigErr> {
    if batch.updates.is_empty() {
        return Ok(());
    }

    context.hydration.download_registered_references().await?;
    if context.hydration.is_degraded() {
        *data_store_capture = None;
    }
    with_parse_options(context.parser.options, || {
        apply_pending_entity_updates(context, batch, data_store_capture)
    })
}

fn apply_pending_entity_updates(
    context: &mut PendingEntityParserContext<'_, '_>,
    batch: &mut PendingEntityBatch,
    data_store_capture: &mut Option<HydratedProtobufDataStoreCapture>,
) -> Result<(), StatsigErr> {
    for pending in batch.updates.drain(..) {
        match pending {
            PendingEntityUpdate::Other {
                kind,
                envelope,
                tolerates_malformed_entity,
                raw_frame,
            } => {
                let result =
                    context
                        .spec_decode_stats
                        .with_mmap_project(context.mmap_project_id, || {
                            apply_entity_update(
                                kind,
                                envelope,
                                context.parser.current_specs,
                                context.parser.next_specs,
                                context.parser.options,
                                &mut context.parser.next_field_checksums,
                            )
                        });
                finish_entity_parse_result(
                    context.parser.ops_stats,
                    result,
                    tolerates_malformed_entity,
                )?;
                if let Some(capture) = data_store_capture.as_mut() {
                    capture.write_frame(
                        raw_frame
                            .as_deref()
                            .expect("captured entity frame must retain wire bytes"),
                    )?;
                }
            }
            PendingEntityUpdate::Dynamic(pending) => match *pending {
                PendingDynamicConfigUpdate::Reused {
                    name,
                    spec_pointer,
                    raw_frame,
                } => {
                    // Deferred entries carry their original frame so a cache
                    // reader can discover and resolve the same remote reference.
                    if let (Some(capture), Some(frame)) = (data_store_capture.as_mut(), raw_frame) {
                        capture.write_frame(&frame)?;
                    }
                    context.hydration.clear_pending_config(&name);
                    context.record_remote_values(&name, None);
                    let checksum_name = name.clone();
                    let old_checksum = entity_checksum(
                        pb::SpecsEnvelopeKind::DynamicConfig,
                        context.parser.next_specs,
                        &checksum_name,
                    );
                    context
                        .spec_decode_stats
                        .with_mmap_project(context.mmap_project_id, || {
                            context
                                .parser
                                .next_specs
                                .insert_reused_dynamic_config_update(name, spec_pointer);
                        });
                    record_entity_checksum_update(
                        pb::SpecsEnvelopeKind::DynamicConfig,
                        context.parser.next_specs,
                        &mut context.parser.next_field_checksums,
                        &checksum_name,
                        old_checksum,
                    );
                }
                PendingDynamicConfigUpdate::Decoded(decoded) => {
                    let PendingDecodedDynamicConfigUpdate {
                        mut envelope,
                        mut spec,
                        name,
                        mut reused,
                        verify_reused_against_decoded,
                        tolerates_malformed_entity,
                        has_remote_metadata,
                        raw_frame,
                    } = *decoded;
                    let mut deferred = false;
                    let mut hydrated_frame = None;
                    let mut remote_values = None;
                    if has_remote_metadata {
                        if let Some(raw_frame) = raw_frame
                            .as_deref()
                            .filter(|_| data_store_capture.is_some())
                        {
                            let sidecar_values = context.hydration.data_store_values(&spec)?;
                            hydrated_frame = Some(rewrite_decoded_dynamic_config_envelope(
                                raw_frame,
                                envelope
                                    .data
                                    .as_deref()
                                    .expect("decoded dynamic config must retain spec bytes"),
                                &spec,
                                &sidecar_values,
                            )?);
                        }
                        let values = context
                            .spec_decode_stats
                            .with_mmap_project(context.mmap_project_id, || {
                                context.hydration.take_resolved_spec_values(&mut spec)
                            })?;
                        if context.hydration.is_degraded() {
                            *data_store_capture = None;
                        }
                        if context.hydration.retains_previous_configs()
                            && !values.unavailable_slots.is_empty()
                        {
                            // Keep the producer's checksum-bearing entity for the delta chain.
                            // The store will serve its prior complete definition, if compatible.
                            context.hydration.defer_config(&name, &mut envelope, values);
                            deferred = true;
                            reused = None;
                        } else {
                            remote_values = Some(values);
                        }
                    }

                    let old_checksum = entity_checksum(
                        pb::SpecsEnvelopeKind::DynamicConfig,
                        context.parser.next_specs,
                        &name,
                    );
                    if let Some(spec_pointer) = reused {
                        context.record_remote_values(&name, remote_values);
                        // A hydrated sidecar can retain a placeholder's checksum.
                        // In that case compare the actual content before reuse.
                        let replacement = if verify_reused_against_decoded {
                            let decoded = spec_from_pb(envelope.checksum, spec)?;
                            (!spec_pointer.matches_owned_spec(&decoded)).then_some(decoded)
                        } else {
                            None
                        };
                        context.spec_decode_stats.with_mmap_project(
                            context.mmap_project_id,
                            || {
                                let next = &mut context.parser.next_specs;
                                if let Some(decoded) = replacement {
                                    next.insert_owned_dynamic_config_update(name.clone(), decoded);
                                } else {
                                    next.insert_reused_dynamic_config_update(
                                        name.clone(),
                                        spec_pointer,
                                    );
                                }
                            },
                        );
                        context.hydration.clear_pending_config(&name);
                        record_entity_checksum_update(
                            pb::SpecsEnvelopeKind::DynamicConfig,
                            context.parser.next_specs,
                            &mut context.parser.next_field_checksums,
                            &name,
                            old_checksum,
                        );
                    } else {
                        let result = context.spec_decode_stats.with_mmap_project(
                            context.mmap_project_id,
                            || {
                                let decoded = spec_with_remote_values(
                                    envelope.checksum,
                                    spec,
                                    remote_values.as_ref(),
                                )?;
                                context
                                    .parser
                                    .next_specs
                                    .insert_owned_dynamic_config_update(name.clone(), decoded);
                                Ok(())
                            },
                        );
                        let updated = result.is_ok();
                        finish_entity_parse_result(
                            context.parser.ops_stats,
                            result,
                            tolerates_malformed_entity,
                        )?;
                        if updated {
                            if !deferred {
                                context.hydration.clear_pending_config(&name);
                            }
                            context.record_remote_values(&name, remote_values);
                            record_entity_checksum_update(
                                pb::SpecsEnvelopeKind::DynamicConfig,
                                context.parser.next_specs,
                                &mut context.parser.next_field_checksums,
                                &name,
                                old_checksum,
                            );
                        }
                    }

                    if let Some(capture) = data_store_capture.as_mut() {
                        if hydrated_frame.is_some() {
                            capture.mark_remote_metadata();
                        }
                        capture.write_frame(
                            hydrated_frame
                                .as_deref()
                                .or(raw_frame.as_deref())
                                .expect("captured dynamic config frame must retain wire bytes"),
                        )?;
                    }
                }
            },
        }
    }

    batch.bytes = 0;

    Ok(())
}

fn finish_entity_parse_result(
    ops_stats: &OpsStatsForInstance,
    result: Result<(), StatsigErr>,
    tolerates_malformed_entity: bool,
) -> Result<(), StatsigErr> {
    match log_parse_result(ops_stats, result) {
        Ok(()) => Ok(()),
        Err(error)
            if tolerates_malformed_entity
                && !is_unhydrated_remote_config_metadata_error(&error) =>
        {
            Ok(())
        }
        Err(error) => Err(error),
    }
}

fn protobuf_spec_has_remote_metadata(spec: &pb::Spec) -> bool {
    spec.remote_config_metadata.is_some()
        || spec
            .rules
            .iter()
            .any(|rule| rule.remote_config_metadata.is_some())
}

pub(crate) fn deserialize_protobuf_for_store_with_options(
    ops_stats: &OpsStatsForInstance,
    base: ProtobufStoreParseBase<'_>,
    next_specs: &mut SpecsResponseFull,
    data: &mut ResponseData,
    options: SpecsResponseParseOptions,
) -> Result<ProtobufUpdate, StatsigErr> {
    deserialize_protobuf_from_stream(
        ops_stats,
        base,
        next_specs,
        ProtoStreamReader::new_for_response(data)?,
        options,
    )
}

fn deserialize_protobuf_from_stream<R: Read>(
    ops_stats: &OpsStatsForInstance,
    base: ProtobufStoreParseBase<'_>,
    next_specs: &mut SpecsResponseFull,
    mut reader: ProtoStreamReader<'_, R>,
    options: SpecsResponseParseOptions,
) -> Result<ProtobufUpdate, StatsigErr> {
    let mut parser = ProtobufParser::new(
        ops_stats,
        base.reuse_layer_map,
        base.specs,
        base.decode_stats,
        base.field_checksums,
        next_specs,
        options,
    )?;

    // The preload snapshot omits remote specs, so their last checksums live
    // separately until a later update or deletion replaces them on the wire.
    let mut skipped_remote_checksums = HashMap::new();

    loop {
        let frame = parser.read_frame(&mut reader)?;
        let Some((kind, envelope)) = parser.decode_envelope(frame)? else {
            continue;
        };

        match kind {
            pb::SpecsEnvelopeKind::Done => {
                if options.is_strict_full() {
                    reader.validate_eof()?;
                }
                return parser.finish(&envelope.checksum);
            }
            pb::SpecsEnvelopeKind::TopLevel => {
                parser.handle_top_level(envelope)?;
                if options.is_strict_full() && parser.remote_metadata_hint() == Some(true) {
                    return Err(unhydrated_remote_config_metadata_error());
                }
            }
            pb::SpecsEnvelopeKind::FeatureGate
            | pb::SpecsEnvelopeKind::DynamicConfig
            | pb::SpecsEnvelopeKind::LayerConfig
            | pb::SpecsEnvelopeKind::ParamStore
            | pb::SpecsEnvelopeKind::Condition => {
                let tolerates_malformed_entity = parser.prepare_entity_update()?;
                let skip_unhydrated = options.should_skip_unhydrated_dynamic_configs_for_preload();
                let lazy = options.should_defer_lazy_dynamic_configs()
                    && kind == pb::SpecsEnvelopeKind::DynamicConfig;
                let result = if lazy {
                    let marker = parser.remote_metadata_hint();
                    apply_dynamic_config_update_with_lazy_policy(
                        envelope,
                        parser.next_specs,
                        &mut parser.next_field_checksums,
                        marker,
                    )
                } else if kind == pb::SpecsEnvelopeKind::DynamicConfig
                    && (skip_unhydrated
                        || base.is_incomplete(&InternedString::from_str_ref(&envelope.name)))
                {
                    let skip_remote =
                        skip_unhydrated && parser.remote_metadata_hint() == Some(true);
                    apply_dynamic_config_update_without_reuse(
                        envelope,
                        parser.next_specs,
                        &mut parser.next_field_checksums,
                        &mut skipped_remote_checksums,
                        skip_remote,
                    )
                } else {
                    apply_entity_update(
                        kind,
                        envelope,
                        parser.current_specs,
                        parser.next_specs,
                        options,
                        &mut parser.next_field_checksums,
                    )
                };
                finish_entity_parse_result(ops_stats, result, tolerates_malformed_entity)?;
            }
            pb::SpecsEnvelopeKind::Deletions => {
                let deleted_dynamic_configs = parser.handle_deletions(
                    envelope,
                    options.should_skip_unhydrated_dynamic_configs_for_preload(),
                )?;
                for name in deleted_dynamic_configs.into_iter().flatten() {
                    if let Some(checksum) =
                        skipped_remote_checksums.remove(&InternedString::from_string(name))
                    {
                        parser.next_field_checksums.replace_for_entity(
                            pb::SpecsEnvelopeKind::DynamicConfig,
                            Some(checksum),
                            None,
                        );
                    }
                }
            }
            pb::SpecsEnvelopeKind::Checksums => parser.handle_checksums(envelope)?,
            pb::SpecsEnvelopeKind::CopyPrev => parser.handle_copy_prev()?,
            pb::SpecsEnvelopeKind::Unknown => {
                return make_proto_parse_error("SpecsEnvelope", "Unknown envelope kind");
            }
        }
    }
}

fn apply_dynamic_config_update_without_reuse(
    envelope: pb::SpecsEnvelope,
    next_specs: &mut SpecsResponseFull,
    field_checksums: &mut SpecsFieldChecksums,
    skipped_remote_checksums: &mut HashMap<InternedString, u32>,
    skip_remote: bool,
) -> Result<(), StatsigErr> {
    let name = InternedString::from_str_ref(&envelope.name);
    let old_checksum = next_specs
        .dynamic_configs
        .get(&name)
        .and_then(checksum_for_spec)
        .or_else(|| skipped_remote_checksums.get(&name).copied());
    let new_checksum = checksum_str_to_u32(&envelope.checksum);
    let data = validate_envelope_data("DynamicConfig", envelope.data)?;
    let pb_spec = pb::Spec::decode(data).map_err(|e| map_decode_err("DynamicConfig", e))?;

    if protobuf_spec_has_remote_metadata(&pb_spec) {
        // Only a producer-declared remote response is eligible for this
        // shared-cache omission. The worker hydrator also requires true.
        if !skip_remote {
            return Err(unhydrated_remote_config_metadata_error());
        }
        // The full payload, including this omitted shared-cache entry, is
        // checked against the producer's field checksum envelope.
        next_specs.dynamic_configs.remove(&name);
        if let Some(checksum) = new_checksum {
            skipped_remote_checksums.insert(name, checksum);
        } else {
            skipped_remote_checksums.remove(&name);
        }
    } else {
        let spec = spec_from_pb(envelope.checksum, pb_spec)?;
        next_specs
            .dynamic_configs
            .insert(name.clone(), SpecPointer::from_spec(spec));
        skipped_remote_checksums.remove(&name);
    }
    field_checksums.replace_for_entity(
        pb::SpecsEnvelopeKind::DynamicConfig,
        old_checksum,
        new_checksum,
    );
    Ok(())
}

fn apply_dynamic_config_update_with_lazy_policy(
    envelope: pb::SpecsEnvelope,
    next: &mut SpecsResponseFull,
    checksums: &mut SpecsFieldChecksums,
    marker: Option<bool>,
) -> Result<(), StatsigErr> {
    let name = InternedString::from_str_ref(&envelope.name);
    let previous = entity_checksum(pb::SpecsEnvelopeKind::DynamicConfig, next, &name);
    let next_checksum = checksum_str_to_u32(&envelope.checksum);
    let bytes = validate_envelope_data("DynamicConfig", envelope.data.as_deref())?;
    let spec = pb::Spec::decode(bytes).map_err(|error| map_decode_err("DynamicConfig", error))?;
    let pointer = if DynamicConfigLoadMode::from_protobuf_spec(&spec) == DynamicConfigLoadMode::Lazy
        && protobuf_spec_has_remote_metadata(&spec)
    {
        if marker != Some(true) {
            return Err(unhydrated_remote_config_metadata_error());
        }
        SpecPointer::from_deferred(DeferredConfig::from_protobuf(
            envelope.data.as_deref().unwrap(),
            &envelope.checksum,
        )?)
    } else {
        SpecPointer::from_spec(spec_from_pb(envelope.checksum, spec)?)
    };
    next.dynamic_configs.insert(name, pointer);
    checksums.replace_for_entity(
        pb::SpecsEnvelopeKind::DynamicConfig,
        previous,
        next_checksum,
    );
    Ok(())
}

fn apply_entity_update(
    kind: pb::SpecsEnvelopeKind,
    envelope: pb::SpecsEnvelope,
    current_specs: &SpecsResponseFull,
    next_specs: &mut SpecsResponseFull,
    options: SpecsResponseParseOptions,
    field_checksums: &mut SpecsFieldChecksums,
) -> Result<(), StatsigErr> {
    let name = InternedString::from_str_ref(&envelope.name);
    let old_checksum = entity_checksum(kind, next_specs, &name);
    let new_checksum = checksum_str_to_u32(&envelope.checksum);

    let reusable_current = (!options.is_strict_full()).then_some(current_specs);
    match kind {
        pb::SpecsEnvelopeKind::FeatureGate => {
            next_specs.handle_feature_gate_update(envelope, current_specs, options)
        }
        pb::SpecsEnvelopeKind::DynamicConfig => {
            next_specs.handle_dynamic_config_update(envelope, current_specs, options)
        }
        pb::SpecsEnvelopeKind::LayerConfig => {
            next_specs.handle_layer_config_update(envelope, current_specs, options)
        }
        pb::SpecsEnvelopeKind::ParamStore => {
            next_specs.handle_param_store_update(envelope, reusable_current)
        }
        pb::SpecsEnvelopeKind::Condition => {
            next_specs.handle_condition_update(envelope, reusable_current)
        }
        _ => unreachable!(),
    }?;

    field_checksums.replace_for_entity(kind, old_checksum, new_checksum);
    Ok(())
}

fn entity_checksum(
    kind: pb::SpecsEnvelopeKind,
    specs: &SpecsResponseFull,
    name: &InternedString,
) -> Option<u32> {
    match kind {
        pb::SpecsEnvelopeKind::FeatureGate => {
            specs.feature_gates.get(name).and_then(checksum_for_spec)
        }
        pb::SpecsEnvelopeKind::DynamicConfig => {
            specs.dynamic_configs.get(name).and_then(checksum_for_spec)
        }
        pb::SpecsEnvelopeKind::LayerConfig => {
            specs.layer_configs.get(name).and_then(checksum_for_spec)
        }
        pb::SpecsEnvelopeKind::ParamStore => specs
            .param_stores
            .as_ref()
            .and_then(|stores| stores.get(name))
            .and_then(checksum_for_param_store),
        pb::SpecsEnvelopeKind::Condition => specs
            .condition_map
            .get(name)
            .and_then(checksum_for_condition),
        _ => unreachable!(),
    }
}

fn record_entity_checksum_update(
    kind: pb::SpecsEnvelopeKind,
    specs: &SpecsResponseFull,
    field_checksums: &mut SpecsFieldChecksums,
    name: &InternedString,
    old_checksum: Option<u32>,
) {
    let new_checksum = entity_checksum(kind, specs, name);
    field_checksums.replace_for_entity(kind, old_checksum, new_checksum);
}

fn log_parse_result<T>(
    ops_stats: &OpsStatsForInstance,
    result: Result<T, StatsigErr>,
) -> Result<T, StatsigErr> {
    if let Err(error) = &result {
        log_error_to_statsig_and_console!(ops_stats, TAG, error);
    }

    result
}

impl SpecsResponseFull {
    fn handle_feature_gate_update(
        &mut self,
        envelope: pb::SpecsEnvelope,
        existing: &SpecsResponseFull,
        options: SpecsResponseParseOptions,
    ) -> Result<(), StatsigErr> {
        Self::handle_individual_spec_update(
            "FeatureGate",
            envelope,
            &existing.feature_gates,
            &mut self.feature_gates,
            InternedStore::try_get_preloaded_feature_gate,
            options,
        )
    }

    fn handle_dynamic_config_update(
        &mut self,
        envelope: pb::SpecsEnvelope,
        existing: &SpecsResponseFull,
        options: SpecsResponseParseOptions,
    ) -> Result<(), StatsigErr> {
        Self::handle_individual_spec_update(
            "DynamicConfig",
            envelope,
            &existing.dynamic_configs,
            &mut self.dynamic_configs,
            InternedStore::try_get_preloaded_dynamic_config,
            options,
        )
    }

    fn insert_reused_dynamic_config_update(
        &mut self,
        name: InternedString,
        spec_pointer: SpecPointer,
    ) {
        self.dynamic_configs.insert(name, spec_pointer);
    }

    fn insert_owned_dynamic_config_update(&mut self, name: InternedString, spec: Spec) {
        self.dynamic_configs
            .insert(name, SpecPointer::from_spec(spec));
    }

    fn handle_layer_config_update(
        &mut self,
        envelope: pb::SpecsEnvelope,
        existing: &SpecsResponseFull,
        options: SpecsResponseParseOptions,
    ) -> Result<(), StatsigErr> {
        Self::handle_individual_spec_update(
            "LayerConfig",
            envelope,
            &existing.layer_configs,
            &mut self.layer_configs,
            InternedStore::try_get_preloaded_layer_config,
            options,
        )
    }

    fn handle_individual_spec_update(
        tag: &str,
        envelope: pb::SpecsEnvelope,
        existing_map: &SpecsHashMap,
        new_map: &mut SpecsHashMap,
        preload_fetcher: fn(&InternedString) -> Option<SpecPointer>,
        options: SpecsResponseParseOptions,
    ) -> Result<(), StatsigErr> {
        let name = InternedString::from_str_ref(&envelope.name);

        if !options.is_strict_full() {
            if let Some(spec) = SpecCandidates::new(
                &envelope.checksum,
                preload_fetcher(&name),
                existing_map.get(&name),
            )
            .and_then(|candidates| {
                candidates.match_wire(&envelope, options.should_preserve_session_update_mode())
            }) {
                new_map.insert(name, spec);
                return Ok(());
            }
        }

        let envelope_data = validate_envelope_data(tag, envelope.data)?;
        let pb_spec = pb::Spec::decode(envelope_data).map_err(|e| map_decode_err(tag, e))?;
        let spec = spec_from_pb(envelope.checksum, pb_spec)?;
        new_map.insert(name, SpecPointer::from_spec(spec));

        Ok(())
    }

    fn handle_param_store_update(
        &mut self,
        envelope: pb::SpecsEnvelope,
        existing: Option<&SpecsResponseFull>,
    ) -> Result<(), StatsigErr> {
        let name = InternedString::from_string(envelope.name);

        let existing_param_store = existing
            .and_then(|specs| specs.param_stores.as_ref())
            .and_then(|param_stores| param_stores.get(&name));

        if let Some(param_store) = existing_param_store {
            if !envelope.checksum.is_empty()
                && param_store.checksum.as_deref() == Some(&envelope.checksum)
            {
                self.param_stores
                    .get_or_insert_with(HashMap::default)
                    .insert(name, param_store.clone());
                return Ok(());
            }
        }

        let envelope_data = validate_envelope_data("ParamStore", envelope.data)?;

        let mut param_store = serde_json::from_slice::<ParameterStore>(envelope_data.get_ref())
            .map_err(|e| map_serde_json_err("ParameterStore", e))?;

        param_store.checksum = Some(InternedString::from_string(envelope.checksum));

        self.param_stores
            .get_or_insert_with(HashMap::default)
            .insert(name, param_store);
        Ok(())
    }

    fn handle_condition_update(
        &mut self,
        envelope: pb::SpecsEnvelope,
        existing: Option<&SpecsResponseFull>,
    ) -> Result<(), StatsigErr> {
        let name = InternedString::from_string(envelope.name);

        if let Some(condition) = existing.and_then(|specs| specs.condition_map.get(&name)) {
            if !envelope.checksum.is_empty()
                && condition.checksum.as_deref() == Some(&envelope.checksum)
            {
                self.condition_map.insert(name, condition.clone());
                return Ok(());
            }
        }

        let envelope_data = validate_envelope_data("Condition", envelope.data)?;
        let pb_condition =
            pb::Condition::decode(envelope_data).map_err(|e| map_decode_err("Condition", e))?;
        let mut condition = condition_from_pb(pb_condition)?;
        condition.checksum = Some(InternedString::from_string(envelope.checksum));
        self.condition_map.insert(name, condition);

        Ok(())
    }

    fn has_same_semantic_values_as(&self, existing: &SpecsResponseFull) -> bool {
        self.common_fields_match(existing)
            && self.company_id == existing.company_id
            && self.response_format == existing.response_format
    }

    pub(crate) fn with_cursor(
        &self,
        time: u64,
        checksum: Option<String>,
    ) -> serde_json::Result<Self> {
        let mut projected = Self {
            time,
            checksum,
            company_id: self.company_id.clone(),
            response_format: self.response_format.clone(),
            has_updates: self.has_updates,
            ..Default::default()
        };
        projected.copy_common_fields_from(self)?;
        // Keep the verified SpecPointers, including their mmap and blob backing.
        projected.copy_previous_values_from(self);
        Ok(projected)
    }

    pub(crate) fn restore_producer_configs(
        &mut self,
        pending: &HashMap<InternedString, SpecPointer>,
    ) {
        // CopyPrev already seeded decode counts for these producer entries.
        for (name, spec) in pending {
            self.dynamic_configs.0.insert(name.clone(), spec.clone());
        }
    }

    fn copy_previous_values_from(&mut self, existing: &SpecsResponseFull) {
        self.dynamic_configs = SpecsHashMap(existing.dynamic_configs.0.clone());
        self.feature_gates = SpecsHashMap(existing.feature_gates.0.clone());
        self.layer_configs = SpecsHashMap(existing.layer_configs.0.clone());
        self.condition_map = existing.condition_map.clone();
        self.param_stores = existing.param_stores.clone();
    }

    fn apply_deletions(
        &mut self,
        deletions: pb::RulesetsResponseDeletions,
        field_checksums: &mut SpecsFieldChecksums,
    ) {
        let pb::RulesetsResponseDeletions {
            dynamic_configs,
            feature_gates,
            layer_configs,
            experiment_to_layer,
            condition_map,
            sdk_configs,
            param_stores,
            cmab_configs,
            override_rules,
            overrides,
        } = deletions;

        remove_interned_from_specs_map(
            &mut self.dynamic_configs,
            dynamic_configs,
            &mut field_checksums.dynamic_configs,
        );
        remove_interned_from_specs_map(
            &mut self.feature_gates,
            feature_gates,
            &mut field_checksums.feature_gates,
        );
        remove_interned_from_specs_map(
            &mut self.layer_configs,
            layer_configs,
            &mut field_checksums.layer_configs,
        );
        for name in experiment_to_layer {
            // Missing keys leave both the shared map and its digest untouched.
            if self.experiment_to_layer.contains_key(&name) {
                Arc::make_mut(&mut self.experiment_to_layer).remove(&name);
                field_checksums.experiment_to_layer_sha256 = None;
            }
        }
        remove_conditions(
            &mut self.condition_map,
            condition_map,
            &mut field_checksums.condition_map,
        );
        remove_string_from_opt_map(&mut self.sdk_configs, sdk_configs);
        remove_param_stores(
            &mut self.param_stores,
            param_stores,
            &mut field_checksums.param_stores,
        );
        remove_string_from_opt_map(&mut self.cmab_configs, cmab_configs);
        remove_string_from_opt_map(&mut self.override_rules, override_rules);
        remove_string_from_opt_map(&mut self.overrides, overrides);
    }
}

fn decode_deletions_update(
    envelope: pb::SpecsEnvelope,
) -> Result<pb::RulesetsResponseDeletions, StatsigErr> {
    let envelope_data = validate_envelope_data("Deletions", envelope.data)?;
    pb::RulesetsResponseDeletions::decode(envelope_data)
        .map_err(|e| map_decode_err("RulesetsResponseDeletions", e))
}

fn deletions_are_empty(deletions: &pb::RulesetsResponseDeletions) -> bool {
    deletions.dynamic_configs.is_empty()
        && deletions.feature_gates.is_empty()
        && deletions.layer_configs.is_empty()
        && deletions.experiment_to_layer.is_empty()
        && deletions.condition_map.is_empty()
        && deletions.sdk_configs.is_empty()
        && deletions.param_stores.is_empty()
        && deletions.cmab_configs.is_empty()
        && deletions.override_rules.is_empty()
        && deletions.overrides.is_empty()
}

fn remove_interned_from_specs_map(map: &mut SpecsHashMap, names: Vec<String>, checksum: &mut u64) {
    for name in names {
        if let Some(removed) = map.remove(&InternedString::from_string(name)) {
            replace_checksum(checksum, checksum_for_spec(&removed), None);
        }
    }
}

fn remove_conditions<S: std::hash::BuildHasher>(
    map: &mut HashMap<InternedString, Condition, S>,
    names: Vec<String>,
    checksum: &mut u64,
) {
    for name in names {
        if let Some(removed) = map.remove(&InternedString::from_string(name)) {
            replace_checksum(checksum, checksum_for_condition(&removed), None);
        }
    }
}

fn remove_string_from_map<V>(map: &mut HashMap<String, V>, names: Vec<String>) {
    for name in names {
        map.remove(&name);
    }
}

fn remove_param_stores(
    map: &mut Option<HashMap<InternedString, ParameterStore>>,
    names: Vec<String>,
    checksum: &mut u64,
) {
    let Some(map) = map.as_mut() else {
        return;
    };
    for name in names {
        if let Some(removed) = map.remove(&InternedString::from_string(name)) {
            replace_checksum(checksum, checksum_for_param_store(&removed), None);
        }
    }
}

fn remove_string_from_opt_map<V>(map: &mut Option<HashMap<String, V>>, names: Vec<String>) {
    let Some(map) = map.as_mut() else {
        return;
    };
    remove_string_from_map(map, names);
}

fn validate_field_checksum(
    field: &str,
    field_checksums: &HashMap<String, u64>,
    computed: u64,
) -> Result<(), StatsigErr> {
    let Some(expected) = field_checksums.get(field) else {
        return Err(StatsigErr::ProtobufParseError(
            "proto::RulesetsChecksums".to_string(),
            format!("Missing checksum for {field}"),
        ));
    };

    if *expected != computed {
        return Err(StatsigErr::ProtobufParseError(
            "proto::RulesetsChecksums".to_string(),
            format!("Checksum mismatch for {field}: expected {expected}, got {computed}"),
        ));
    }

    Ok(())
}

fn sum_checksums(checksums: impl Iterator<Item = Option<u32>>) -> u64 {
    checksums.fold(0u64, |acc, checksum| {
        acc.wrapping_add(checksum.unwrap_or_default() as u64)
    })
}

fn replace_checksum(total: &mut u64, old_checksum: Option<u32>, new_checksum: Option<u32>) {
    *total = total
        .wrapping_sub(old_checksum.unwrap_or_default() as u64)
        .wrapping_add(new_checksum.unwrap_or_default() as u64);
}

fn checksum_for_condition(condition: &Condition) -> Option<u32> {
    checksum_to_u32(condition.checksum.as_ref())
}

fn checksum_for_spec(pointer: &SpecPointer) -> Option<u32> {
    // Delta totals describe the producer revision, even while evaluation serves
    // a previous ready revision during a lazy refresh. Subtracting the serving
    // checksum here corrupts both replacement and deletion accounting.
    if let Some(config) = pointer.deferred() {
        return checksum_to_u32(config.template.checksum.as_ref());
    }
    pointer
        .view()
        .checksum()
        .and_then(|checksum| checksum.as_str().parse::<u32>().ok())
}

fn checksum_for_param_store(store: &ParameterStore) -> Option<u32> {
    checksum_to_u32(store.checksum.as_ref())
}

fn checksum_to_u32(checksum: Option<&InternedString>) -> Option<u32> {
    checksum.and_then(|value| checksum_str_to_u32(value.as_str()))
}

#[inline]
fn checksum_str_to_u32(checksum: &str) -> Option<u32> {
    checksum.parse::<u32>().ok()
}

fn validate_envelope_data<T: AsRef<[u8]>>(
    envelope_tag: &str,
    data: Option<T>,
) -> Result<Cursor<T>, StatsigErr> {
    match data {
        Some(data) => Ok(Cursor::new(data)),
        None => Err(StatsigErr::ProtobufParseError(
            "SpecsEnvelope".to_string(),
            format!("No data in {} envelope", envelope_tag),
        )),
    }
}

/// A producer checksum can survive changes to the served version and session mode.
/// Try both sources against the incoming metadata before decoding any rules or values.
struct SpecCandidates<'a> {
    preloaded: Option<SpecPointer>,
    current: Option<&'a SpecPointer>,
}

impl<'a> SpecCandidates<'a> {
    fn new(
        checksum: &str,
        preloaded: Option<SpecPointer>,
        current: Option<&'a SpecPointer>,
    ) -> Option<Self> {
        if checksum.is_empty() {
            return None;
        }
        let matches =
            |spec: &SpecPointer| spec.deferred().is_none() && spec.matches_checksum(Some(checksum));
        let preloaded = preloaded
            .filter(matches)
            .map(SpecPointer::without_archived_mode);
        let current = current.filter(|spec| matches(spec));
        (preloaded.is_some() || current.is_some()).then_some(Self { preloaded, current })
    }

    fn matching(
        &self,
        served_version: Option<u32>,
        mode: Option<&str>,
        preserve_mode: bool,
    ) -> Option<SpecPointer> {
        self.preloaded
            .iter()
            .chain(self.current)
            .find_map(|candidate| candidate.matching_metadata(served_version, mode, preserve_mode))
    }

    fn match_wire(&self, envelope: &pb::SpecsEnvelope, preserve_mode: bool) -> Option<SpecPointer> {
        #[derive(Message)]
        struct Version {
            #[prost(uint32, optional, tag = "18")]
            served_version: Option<u32>,
        }
        #[derive(Message)]
        struct VersionAndMode {
            #[prost(uint32, optional, tag = "18")]
            served_version: Option<u32>,
            #[prost(string, optional, tag = "15")]
            session_update_mode: Option<String>,
        }

        // Probe only checksum hits. On malformed data the normal decoder applies
        // the full/delta error policy. Mode is opaque unless explicitly requested.
        let Some(bytes) = envelope.data.as_deref() else {
            if preserve_mode {
                return None;
            }
            // With no metadata update, keep the published version. An older
            // archive may have discarded it and cannot establish a match.
            return self
                .current
                .into_iter()
                .chain(self.preloaded.iter())
                .find(|spec| spec.stores_served_version())
                .cloned();
        };
        // The top-level hydration marker can be absent or false. Even then a
        // checksum hit must not hide unhydrated metadata on a config or rule.
        if envelope.kind == pb::SpecsEnvelopeKind::DynamicConfig as i32
            && protobuf_spec_bytes_have_remote_metadata(bytes).ok()?
        {
            return None;
        }
        if preserve_mode {
            let metadata = VersionAndMode::decode(bytes).ok()?;
            self.matching(
                metadata.served_version,
                metadata.session_update_mode.as_deref(),
                true,
            )
        } else {
            self.matching(Version::decode(bytes).ok()?.served_version, None, false)
        }
    }
}

fn condition_from_pb(v: pb::Condition) -> Result<Condition, StatsigErr> {
    let condition_type = condition_type_from_pb(
        pb::ConditionType::try_from(v.condition_type)
            .map_err(|e| map_unknown_enum_value("ConditionType", e))?,
    )?;
    let operator = match v.operator {
        Some(operator) => Some(operator_from_pb(
            pb::Operator::try_from(operator).map_err(|e| map_unknown_enum_value("Operator", e))?,
        )?),
        None => None,
    };
    let compiled_operator = ConditionOperator::from_str(operator.as_deref());
    let mut target_value =
        target_value_from_pb(v.target_value, compiled_operator.evaluator_array_key_mode())?;
    let field = v.field.map(DynamicString::from);
    let metadata = ConditionMetadata {
        condition_type,
        operator,
        additional_values: additional_values_from_pb(v.additional_values)?,
    };
    let id_type = id_type_from_pb_to_dynamic_string(v.id_type)?;
    if compiled_operator == ConditionOperator::StrMatches {
        if let Some(target) = &mut target_value {
            target.compile_regex();
        }
    }

    Ok(Condition::from_parts(
        metadata,
        compiled_operator,
        target_value,
        field,
        id_type,
        None,
    ))
}

fn additional_values_from_pb(
    additional_values: Option<Vec<u8>>,
) -> Result<Option<HashMap<InternedString, InternedString>>, StatsigErr> {
    let additional_values = match additional_values {
        Some(additional_values) => additional_values,
        None => return Ok(None),
    };

    let map = serde_json::from_slice(&additional_values)
        .map_err(|e| map_serde_json_err("AdditionalValues", e))?;
    Ok(Some(map))
}

fn any_value_to_json_value(
    any_value: Option<pb::AnyValue>,
) -> Result<Option<serde_json::Value>, StatsigErr> {
    let value = match any_value.and_then(|v| v.value) {
        Some(value) => value,
        None => return Ok(None),
    };

    let json_value = match value {
        pb::any_value::Value::BoolValue(value) => serde_json::Value::Bool(value),
        pb::any_value::Value::RawValue(value) => {
            serde_json::from_slice(value.as_ref()).map_err(|e| map_serde_json_err("AnyValue", e))?
        }
        pb::any_value::Value::StringValue(value) => serde_json::Value::String(value),
        pb::any_value::Value::DoubleValue(value) => json!(value),
        pb::any_value::Value::Int64Value(value) => json!(value),
        pb::any_value::Value::Uint64Value(value) => json!(value),
    };

    Ok(Some(json_value))
}

fn target_value_from_pb(
    target_value: Option<pb::AnyValue>,
    array_key_mode: EvaluatorArrayKeyMode,
) -> Result<Option<EvaluatorValue>, StatsigErr> {
    if let Some(any_value) = &target_value {
        if let Some(any_value::Value::RawValue(raw_value)) = &any_value.value {
            if let Some(evaluator_value) =
                InternedStore::try_get_preloaded_evaluator_value_with_array_key_mode(
                    raw_value.as_ref(),
                    array_key_mode,
                )
            {
                return Ok(Some(evaluator_value));
            }
        }
    }

    match any_value_to_json_value(target_value)? {
        Some(json_value) => {
            let evaluator_value =
                EvaluatorValue::from_json_value_with_array_key_mode(json_value, array_key_mode);
            Ok(Some(evaluator_value))
        }
        None => Ok(None),
    }
}

fn operator_from_pb(operator: pb::Operator) -> Result<InternedString, StatsigErr> {
    match operator {
        pb::Operator::Unknown => Err(StatsigErr::ProtobufParseError(
            "proto::Operator".to_string(),
            "Unknown operator".to_string(),
        )),

        // strict equals
        pb::Operator::Eq => Ok(interned_str!("eq")),
        pb::Operator::Neq => Ok(interned_str!("neq")),

        // numerical comparisons
        pb::Operator::Gt => Ok(interned_str!("gt")),
        pb::Operator::Gte => Ok(interned_str!("gte")),
        pb::Operator::Lte => Ok(interned_str!("lte")),
        pb::Operator::Lt => Ok(interned_str!("lt")),

        // string/array comparisons
        pb::Operator::Any => Ok(interned_str!("any")),
        pb::Operator::None => Ok(interned_str!("none")),
        pb::Operator::StrStartsWithAny => Ok(interned_str!("str_starts_with_any")),
        pb::Operator::StrEndsWithAny => Ok(interned_str!("str_ends_with_any")),
        pb::Operator::StrContainsAny => Ok(interned_str!("str_contains_any")),
        pb::Operator::StrContainsNone => Ok(interned_str!("str_contains_none")),
        pb::Operator::StrMatches => Ok(interned_str!("str_matches")),
        pb::Operator::AnyCaseSensitive => Ok(interned_str!("any_case_sensitive")),
        pb::Operator::NoneCaseSensitive => Ok(interned_str!("none_case_sensitive")),

        // time comparisions
        pb::Operator::Before => Ok(interned_str!("before")),
        pb::Operator::After => Ok(interned_str!("after")),
        pb::Operator::On => Ok(interned_str!("on")),
        pb::Operator::InCronWindow => Ok(interned_str!("in_cron_window")),

        // id_lists
        pb::Operator::InSegmentList => Ok(interned_str!("in_segment_list")),
        pb::Operator::NotInSegmentList => Ok(interned_str!("not_in_segment_list")),

        // array comparisons
        pb::Operator::ArrayContainsAny => Ok(interned_str!("array_contains_any")),
        pb::Operator::ArrayContainsNone => Ok(interned_str!("array_contains_none")),
        pb::Operator::ArrayContainsAll => Ok(interned_str!("array_contains_all")),
        pb::Operator::NotArrayContainsAll => Ok(interned_str!("not_array_contains_all")),

        // version comparisons
        pb::Operator::VersionGt => Ok(interned_str!("version_gt")),
        pb::Operator::VersionGte => Ok(interned_str!("version_gte")),
        pb::Operator::VersionLt => Ok(interned_str!("version_lt")),
        pb::Operator::VersionLte => Ok(interned_str!("version_lte")),
        pb::Operator::VersionEq => Ok(interned_str!("version_eq")),
        pb::Operator::VersionNeq => Ok(interned_str!("version_neq")),

        // encoded any
        pb::Operator::EncodedAny => Ok(interned_str!("encoded_any")),
    }
}

fn condition_type_from_pb(condition_type: pb::ConditionType) -> Result<InternedString, StatsigErr> {
    match condition_type {
        pb::ConditionType::Unknown => Err(StatsigErr::ProtobufParseError(
            "proto::ConditionType".to_string(),
            "Unknown condition type".to_string(),
        )),

        pb::ConditionType::CurrentTime => Ok(interned_str!("current_time")),
        pb::ConditionType::Public => Ok(interned_str!("public")),
        pb::ConditionType::FailGate => Ok(interned_str!("fail_gate")),
        pb::ConditionType::PassGate => Ok(interned_str!("pass_gate")),
        pb::ConditionType::ExperimentGroup => Ok(interned_str!("experiment_group")),
        pb::ConditionType::UaBased => Ok(interned_str!("ua_based")),
        pb::ConditionType::IpBased => Ok(interned_str!("ip_based")),
        pb::ConditionType::UserField => Ok(interned_str!("user_field")),
        pb::ConditionType::EnvironmentField => Ok(interned_str!("environment_field")),
        pb::ConditionType::UserBucket => Ok(interned_str!("user_bucket")),
        pb::ConditionType::TargetApp => Ok(interned_str!("target_app")),
        pb::ConditionType::UnitId => Ok(interned_str!("unit_id")),
    }
}

pub(crate) fn spec_with_remote_values(
    checksum: String,
    spec: pb::Spec,
    values: Option<&ResolvedSpecValues>,
) -> Result<Spec, StatsigErr> {
    let mut decoded = spec_from_pb(checksum, spec)?;
    if let Some(values) = values {
        if let Some(value) = &values.default_value {
            decoded.default_value = value.clone();
        }
        for (rule, value) in decoded.rules.iter_mut().zip(&values.rule_values) {
            if let Some(value) = value {
                rule.return_value = value.clone();
            }
        }
    }
    Ok(decoded)
}

fn spec_from_pb(checksum: String, spec: pb::Spec) -> Result<Spec, StatsigErr> {
    if protobuf_spec_has_remote_metadata(&spec) {
        return Err(unhydrated_remote_config_metadata_error());
    }

    let checksum = InternedString::from_string(checksum);
    let entity_type = pb::EntityType::try_from(spec.entity)
        .map_err(|e| map_unknown_enum_value("EntityType", e))?;

    let _type = entity_type.to_legacy_type();

    let mut target_app_ids: Option<Vec<InternedString>> = None;
    if !spec.target_app_ids.is_empty() {
        target_app_ids = Some(
            spec.target_app_ids
                .into_iter()
                .map(InternedString::from_string)
                .collect(),
        );
    }

    let mut fields_used: Option<Vec<InternedString>> = None;
    if !spec.fields_used.is_empty() {
        fields_used = Some(
            spec.fields_used
                .into_iter()
                .map(InternedString::from_string)
                .collect(),
        );
    }

    let spec = Spec {
        checksum: Some(checksum),
        _type,
        salt: InternedString::from_string(spec.salt),
        enabled: spec.enabled,
        rules: rules_from_pb(spec.rules)?,
        id_type: id_type_from_pb(spec.id_type)?,
        explicit_parameters: match spec.explicit_parameters.is_empty() {
            true => None,
            false => Some(ExplicitParameters::from_vec(spec.explicit_parameters)),
        },
        entity: entity_type.to_string_type()?,
        has_shared_params: spec.has_shared_params,
        is_active: spec.is_active,
        version: Some(spec.version),
        served_version: spec.served_version,
        target_app_ids,
        forward_all_exposures: spec.forward_all_exposures,
        fields_used,
        default_value: return_value_from_pb(spec.default_value)?,
        use_new_layer_eval: spec.use_new_layer_eval,
        session_update_mode: spec.session_update_mode.map(InternedString::from_string),
    };

    Ok(spec)
}

fn unhydrated_remote_config_metadata_error() -> StatsigErr {
    StatsigErr::ProtobufParseError(
        UNHYDRATED_REMOTE_CONFIG_METADATA_TAG.to_string(),
        UNHYDRATED_REMOTE_CONFIG_METADATA_MESSAGE.to_string(),
    )
}

fn is_unhydrated_remote_config_metadata_error(error: &StatsigErr) -> bool {
    matches!(
        error,
        StatsigErr::ProtobufParseError(tag, message)
            if tag == UNHYDRATED_REMOTE_CONFIG_METADATA_TAG
                && message == UNHYDRATED_REMOTE_CONFIG_METADATA_MESSAGE
    )
}

fn rules_from_pb(rules: Vec<pb::Rule>) -> Result<Vec<Rule>, StatsigErr> {
    rules
        .into_iter()
        .map(|pb_rule| {
            let rule = Rule {
                name: InternedString::from_string(pb_rule.name),
                pass_percentage: pb_rule
                    .pass_percentage_float
                    .unwrap_or(pb_rule.pass_percentage as f64),
                id: InternedString::from_string(pb_rule.id),
                salt: pb_rule.salt.map(InternedString::from_string),
                conditions: pb_rule
                    .conditions
                    .into_iter()
                    .map(InternedString::from_string)
                    .collect(),
                id_type: id_type_from_pb_to_dynamic_string(pb_rule.id_type)?,

                group_name: pb_rule.group_name.map(InternedString::from_string),

                config_delegate: pb_rule.config_delegate.map(InternedString::from_string),

                is_experiment_group: pb_rule.is_experiment_group,

                sampling_rate: sampling_rate_from_pb(pb_rule.sampling_rate)?,
                return_value: return_value_from_pb(pb_rule.return_value)?,
                shared_control_experiments: (!pb_rule.shared_control_experiments.is_empty()).then(
                    || {
                        pb_rule
                            .shared_control_experiments
                            .into_iter()
                            .map(shared_control_exp_from_pb)
                            .collect::<Vec<_>>()
                            .into()
                    },
                ),
            };

            Ok(rule)
        })
        .collect::<Result<Vec<Rule>, StatsigErr>>()
}

fn shared_control_exp_from_pb(experiment: pb::SharedControlExperiment) -> SharedControlExperiment {
    SharedControlExperiment {
        name: InternedString::from_string(experiment.name),
        control_group_id: InternedString::from_string(experiment.control_group_id),
    }
}

fn sampling_rate_from_pb(sampling_rate: Option<f32>) -> Result<Option<u64>, StatsigErr> {
    let Some(sampling_rate) = sampling_rate else {
        return Ok(None);
    };

    if !sampling_rate.is_finite() || sampling_rate < 0.0 || sampling_rate.fract() != 0.0 {
        return Err(StatsigErr::ProtobufParseError(
            "proto::Rule".to_string(),
            format!(
                "Expected sampling rate to be a non-negative whole number, got {sampling_rate}"
            ),
        ));
    }

    Ok(Some(sampling_rate as u64))
}

fn return_value_from_pb(
    return_value: Option<pb::ReturnValue>,
) -> Result<DynamicReturnable, StatsigErr> {
    let return_value = match return_value {
        Some(return_value) => return_value,
        None => return Ok(DynamicReturnable::empty()),
    };

    let return_value = match return_value.value {
        Some(return_value) => return_value,
        None => {
            return Err(StatsigErr::ProtobufParseError(
                "proto::ReturnValue".to_string(),
                "No return value".to_string(),
            ));
        }
    };

    let bytes = match return_value {
        pb::return_value::Value::BoolValue(value) => {
            return Ok(DynamicReturnable::from_bool(value));
        }
        pb::return_value::Value::RawValue(value) => value,
    };

    if !is_strict_full() {
        if let Some(returnable) = InternedStore::try_get_preloaded_returnable(bytes.as_ref()) {
            return Ok(returnable);
        }
    }

    serde_json::from_slice(bytes.as_ref()).map_err(|e| map_serde_json_err("ReturnValue", e))
}

fn id_type_from_pb_to_dynamic_string(
    id_type: Option<pb::IdType>,
) -> Result<DynamicString, StatsigErr> {
    let id_type = match id_type.and_then(|i| i.id_type) {
        Some(id_type) => id_type,
        None => {
            return Ok(DynamicString {
                value: InternedString::empty(),
                lowercased_value: InternedString::empty(),
                hash_value: 0,
            });
        }
    };

    match id_type {
        pb::id_type::IdType::KnownIdType(id_type) => match pb::KnownIdType::try_from(id_type) {
            Ok(pb::KnownIdType::UserId) => Ok(DynamicString::from("userID".to_string())),
            Ok(pb::KnownIdType::StableId) => Ok(DynamicString::from("stableID".to_string())),
            Ok(pb::KnownIdType::Unknown) => Err(StatsigErr::ProtobufParseError(
                "proto::KnownIdType".to_string(),
                "Expected ID type to be known".to_string(),
            )),
            Err(e) => Err(map_unknown_enum_value("KnownIdType", e)),
        },
        pb::id_type::IdType::CustomIdType(id_type) => Ok(DynamicString::from(id_type)),
    }
}

fn id_type_from_pb(id_type: Option<pb::IdType>) -> Result<InternedString, StatsigErr> {
    let id_type = match id_type.and_then(|i| i.id_type) {
        Some(id_type) => id_type,
        None => return Ok(InternedString::empty()),
    };

    match id_type {
        pb::id_type::IdType::KnownIdType(id_type) => match pb::KnownIdType::try_from(id_type) {
            Ok(pb::KnownIdType::UserId) => Ok(interned_str!("userID")),
            Ok(pb::KnownIdType::StableId) => Ok(interned_str!("stableID")),
            Ok(pb::KnownIdType::Unknown) => Err(StatsigErr::ProtobufParseError(
                "proto::KnownIdType".to_string(),
                "Expected ID type to be known".to_string(),
            )),
            Err(e) => Err(map_unknown_enum_value("KnownIdType", e)),
        },
        pb::id_type::IdType::CustomIdType(id_type) => Ok(InternedString::from_string(id_type)),
    }
}

impl pb::EntityType {
    fn to_legacy_type(self) -> InternedString {
        if self == pb::EntityType::EntityFeatureGate
            || self == pb::EntityType::EntityHoldout
            || self == pb::EntityType::EntitySegment
        {
            return interned_str!("feature_gate");
        }

        if self == pb::EntityType::EntityDynamicConfig
            || self == pb::EntityType::EntityAutotune
            || self == pb::EntityType::EntityExperiment
            || self == pb::EntityType::EntityLayer
        {
            interned_str!("dynamic_config")
        } else {
            interned_str!("unknown")
        }
    }

    fn to_string_type(self) -> Result<InternedString, StatsigErr> {
        match self {
            pb::EntityType::EntityFeatureGate => Ok(interned_str!("feature_gate")),
            pb::EntityType::EntityDynamicConfig => Ok(interned_str!("dynamic_config")),
            pb::EntityType::EntityAutotune => Ok(interned_str!("autotune")),
            pb::EntityType::EntityExperiment => Ok(interned_str!("experiment")),
            pb::EntityType::EntityLayer => Ok(interned_str!("layer")),
            pb::EntityType::EntitySegment => Ok(interned_str!("segment")),
            pb::EntityType::EntityHoldout => Ok(interned_str!("holdout")),
            pb::EntityType::EntityUnknown => Err(StatsigErr::ProtobufParseError(
                "proto::EntityType".to_string(),
                "Expected entity type to be known".to_string(),
            )),
        }
    }
}

fn map_decode_err(tag: &str, e: prost::DecodeError) -> StatsigErr {
    StatsigErr::ProtobufParseError(format!("proto::{}", tag), e.to_string())
}

fn map_unknown_enum_value(tag: &str, value: prost::UnknownEnumValue) -> StatsigErr {
    StatsigErr::ProtobufParseError(
        format!("proto::{}", tag),
        format!("Unknown enum value: {}", value),
    )
}

fn map_serde_json_err(tag: &str, e: serde_json::Error) -> StatsigErr {
    StatsigErr::ProtobufParseError(format!("proto::{}", tag), e.to_string())
}

fn make_proto_parse_error<T>(tag: &str, message: &str) -> Result<T, StatsigErr> {
    Err(StatsigErr::ProtobufParseError(
        format!("proto::{}", tag),
        message.to_string(),
    ))
}

#[cfg(test)]
pub(crate) use tests::full_dynamic_config_response;

#[cfg(test)]
#[path = "__tests__/proto_specs_tests.rs"]
mod tests;
