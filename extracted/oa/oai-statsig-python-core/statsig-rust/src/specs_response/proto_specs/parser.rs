use std::{collections::HashMap, io::Read, sync::Arc};

use bytes::Bytes;
use prost::Message;
use sha2::{Digest, Sha256};

use crate::{
    StatsigErr,
    interned_string::InternedString,
    log_error_to_statsig_and_console,
    observability::{ops_stats::OpsStatsForInstance, sdk_errors_observer::ErrorBoundaryEvent},
    specs_adapter::remote_config_value_hydrator::{
        declares_unsupported_remote_metadata, unsupported_entity_error,
    },
    specs_response::{
        parse_options::SpecsResponseParseOptions,
        proto_stream_reader::ProtoStreamReader,
        spec_types::{ProtoSpecsPartial, SpecsResponseFull, SpecsResponsePartial},
        specs_hash_map::{SpecDecodeStats, SpecPointer, seed_spec_decode_stats},
        statsig_config_specs as pb,
    },
};

use super::{
    ProtobufMapChanges, ProtobufMapReuse, ProtobufUpdate, SpecsFieldChecksums, TAG,
    decode_deletions_update, deletions_are_empty, log_parse_result, make_proto_parse_error,
    map_decode_err, map_serde_json_err, map_unknown_enum_value, validate_envelope_data,
};

// Smaller maps rarely justify advertising a digest on every poll.
const MIN_REUSABLE_LAYER_MAP_BYTES: usize = 4096;

/// Protocol state shared by the synchronous and hydrating parsers. Methods are
/// synchronous so callers can scope mmap accounting without crossing an await.
pub(super) struct ProtobufParser<'a> {
    pub(super) ops_stats: &'a OpsStatsForInstance,
    pub(super) current_specs: &'a SpecsResponseFull,
    pub(super) pending_producer_configs: Option<&'a HashMap<InternedString, SpecPointer>>,
    pub(super) map_reuse: Option<(&'a ProtobufMapReuse, &'a Arc<SpecsResponseFull>)>,
    pub(super) map_changes: Option<ProtobufMapChanges>,
    current_field_checksums: &'a SpecsFieldChecksums,
    previous_spec_decode_stats: SpecDecodeStats,
    pub(super) next_specs: &'a mut SpecsResponseFull,
    pub(super) next_field_checksums: SpecsFieldChecksums,
    pub(super) options: SpecsResponseParseOptions,
    state: ParseState,
    parsed_envelopes_count: usize,
    remote_metadata_hint: Option<bool>,
    reuse_layer_map: bool,
    top_level_envelope_checksum: Option<String>,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum ParseState {
    Initial,
    Full,
    DeltaAwaitingTopLevel,
    DeltaDeferred,
    DeltaMaterialized,
    DeltaDeferredValidated,
    DeltaMaterializedValidated,
}

impl ParseState {
    fn is_delta(self) -> bool {
        !matches!(self, Self::Initial | Self::Full)
    }
}

impl<'a> ProtobufParser<'a> {
    pub(super) fn new(
        ops_stats: &'a OpsStatsForInstance,
        reuse_layer_map: bool,
        current_specs: &'a SpecsResponseFull,
        previous_spec_decode_stats: SpecDecodeStats,
        current_field_checksums: &'a SpecsFieldChecksums,
        next_specs: &'a mut SpecsResponseFull,
        options: SpecsResponseParseOptions,
    ) -> Result<Self, StatsigErr> {
        // The caller is responsible for resetting the candidate snapshot.
        if !next_specs.is_empty() {
            return Err(StatsigErr::ProtobufParseError(
                "SpecsResponseFull".to_string(),
                "Next specs are not empty".to_string(),
            ));
        }
        Ok(Self {
            ops_stats,
            current_specs,
            pending_producer_configs: None,
            map_reuse: None,
            map_changes: None,
            current_field_checksums,
            previous_spec_decode_stats,
            next_specs,
            next_field_checksums: SpecsFieldChecksums::default(),
            options,
            state: ParseState::Initial,
            parsed_envelopes_count: 0,
            remote_metadata_hint: None,
            reuse_layer_map,
            top_level_envelope_checksum: None,
        })
    }

    fn copy_previous_values(&mut self) {
        seed_spec_decode_stats(self.previous_spec_decode_stats);
        let retired = self.map_reuse.and_then(|(reuse, snapshot)| {
            let retired = reuse.take_for(snapshot);
            self.map_changes = Some(ProtobufMapChanges::new(retired.is_some()));
            retired
        });
        if let Some(retired) = retired {
            self.next_specs.dynamic_configs = retired.dynamic_configs;
            self.next_specs.feature_gates = retired.feature_gates;
            self.next_specs.layer_configs = retired.layer_configs;
            self.next_specs.condition_map = retired.condition_map;
            self.next_specs.param_stores = retired.param_stores;
        } else {
            self.next_specs
                .copy_previous_values_from(self.current_specs);
        }
        if let Some(pending) = self.pending_producer_configs {
            self.next_specs.restore_producer_configs(pending);
        }
    }

    fn materialize_delta(&mut self) {
        if self.is_deferred_delta() {
            self.copy_previous_values();
            self.state = ParseState::DeltaMaterialized;
        }
    }

    fn tolerates_malformed_input(&self) -> bool {
        !self.options.is_strict_full() && !self.state.is_delta()
    }

    pub(super) fn is_delta(&self) -> bool {
        self.state.is_delta()
    }

    pub(super) fn is_deferred_delta(&self) -> bool {
        self.state == ParseState::DeltaDeferred
    }

    pub(super) fn remote_metadata_hint(&self) -> Option<bool> {
        self.remote_metadata_hint
    }

    pub(super) fn read_frame<R: Read>(
        &mut self,
        reader: &mut ProtoStreamReader<'_, R>,
    ) -> Result<Bytes, StatsigErr> {
        let frame = reader.read_next_delimited_proto().map_err(|e| {
            if matches!(
                e,
                StatsigErr::SerializationError(_) | StatsigErr::ChecksumFailure(_)
            ) {
                return e;
            }
            let sample = reader.sample_current_buf();
            let parsed_envelopes_count = self.parsed_envelopes_count;
            let err = StatsigErr::ProtobufParseError(
                "SpecsEnvelope".to_string(),
                format!(
                    "Error reading next delimited proto: {e}
                    \n Previous Parsed Envelope Count: {parsed_envelopes_count}
                    \n Current Buffer Sample: {sample}"
                ),
            );
            log_error_to_statsig_and_console!(self.ops_stats, TAG, err);
            err
        })?;
        self.parsed_envelopes_count += 1;
        Ok(frame.freeze())
    }

    pub(super) fn decode_envelope(
        &self,
        frame: Bytes,
    ) -> Result<Option<(pb::SpecsEnvelopeKind, pb::SpecsEnvelope)>, StatsigErr> {
        let result = pb::SpecsEnvelope::decode_length_delimited(frame)
            .map_err(|e| map_decode_err("SpecsEnvelope", e))
            .and_then(|envelope| {
                pb::SpecsEnvelopeKind::try_from(envelope.kind)
                    .map(|kind| (kind, envelope))
                    .map_err(|e| map_unknown_enum_value("SpecsEnvelopeKind", e))
            });
        match log_parse_result(self.ops_stats, result) {
            Ok((kind, envelope)) if declares_unsupported_remote_metadata(kind, &envelope) => {
                log_parse_result(self.ops_stats, Err(unsupported_entity_error()))
            }
            Ok(envelope) => Ok(Some(envelope)),
            Err(error) if !self.tolerates_malformed_input() => Err(error),
            Err(_) => Ok(None),
        }
    }

    /// Returns false when an ordinary full response skips a malformed top level.
    /// Prepared snapshots and deltas reject it.
    pub(super) fn handle_top_level(
        &mut self,
        envelope: pb::SpecsEnvelope,
    ) -> Result<bool, StatsigErr> {
        if self.options.is_strict_full() && self.state != ParseState::Initial {
            return make_proto_parse_error("SpecsEnvelope", "Duplicate full snapshot top level");
        }
        let next_state = match self.state {
            ParseState::Initial | ParseState::Full => ParseState::Full,
            ParseState::DeltaAwaitingTopLevel => ParseState::DeltaDeferred,
            _ => {
                return make_proto_parse_error(
                    "SpecsEnvelope",
                    "Unexpected top-level envelope in delta response",
                );
            }
        };
        match log_parse_result(self.ops_stats, self.decode_top_level(envelope.data)) {
            Ok(hint) => {
                if self.options.is_strict_full() {
                    if !envelope.checksum.is_empty() {
                        self.validate_control_checksum(&envelope.checksum)?;
                        self.top_level_envelope_checksum = Some(envelope.checksum);
                    }
                    // Proto3 represents an omitted format as the empty string.
                    if self.next_specs.response_format.as_deref() == Some("") {
                        self.next_specs.response_format = None;
                    }
                }
                self.remote_metadata_hint = hint;
                self.state = next_state;
                Ok(true)
            }
            Err(error) if !self.tolerates_malformed_input() => Err(error),
            Err(_) => Ok(false),
        }
    }

    fn decode_top_level(&mut self, data: Option<Vec<u8>>) -> Result<Option<bool>, StatsigErr> {
        let data = validate_envelope_data("TopLevel", data)?;
        let top_level =
            pb::SpecsTopLevel::decode(data).map_err(|e| map_decode_err("SpecsTopLevel", e))?;
        let partial = if self.reuse_layer_map {
            self.resolve_layer_map(&top_level.rest)?
        } else {
            serde_json::from_slice(&top_level.rest)
                .map_err(|e| map_serde_json_err("SpecsResponsePartial", e))?
        };

        self.next_specs.merge_from_partial(partial);
        self.next_specs.checksum = Some(top_level.checksum);
        self.next_specs.time = top_level.time;
        self.next_specs.has_updates = top_level.has_updates;
        self.next_specs.response_format = Some(top_level.response_format);
        self.next_specs.company_id = Some(top_level.company_id);
        Ok(top_level.may_have_remote_config_metadata)
    }

    fn resolve_layer_map(&mut self, rest: &[u8]) -> Result<SpecsResponsePartial, StatsigErr> {
        let partial: ProtoSpecsPartial<'_> = serde_json::from_slice(rest)
            .map_err(|e| map_serde_json_err("SpecsResponsePartial", e))?;
        let raw = partial.experiment_to_layer.get();
        if raw.starts_with('"') {
            // Entity checksums do not cover this map. Validate the exact digest against
            // the immutable parse base even if the store advanced since the request.
            let digest = self.current_field_checksums.experiment_to_layer_sha256;
            if self.is_delta()
                && digest.is_some_and(|hash| {
                    raw == format!("\"sha256:{}\"", crate::hashing::lowercase_hex(&hash))
                })
            {
                return Ok(partial.resolve(self.current_specs.experiment_to_layer.clone()));
            }
            return Err(StatsigErr::ChecksumFailure(
                "Unverifiable experiment_to_layer reference".into(),
            ));
        }

        let digest =
            (raw.len() >= MIN_REUSABLE_LAYER_MAP_BYTES).then(|| Sha256::digest(raw).into());
        // A proxy may still inline the map even when we advertised its exact digest.
        // Only reuse the verified parse base. A deletion clears the stored digest.
        let map = if self.is_delta()
            && digest.is_some()
            && digest == self.current_field_checksums.experiment_to_layer_sha256
        {
            self.current_specs.experiment_to_layer.clone()
        } else {
            serde_json::from_str(raw).map_err(|e| map_serde_json_err("experiment_to_layer", e))?
        };
        self.next_field_checksums.experiment_to_layer_sha256 = digest;
        Ok(partial.resolve(map))
    }

    pub(super) fn prepare_entity_update(&mut self) -> Result<bool, StatsigErr> {
        match self.state {
            ParseState::Full => Ok(self.tolerates_malformed_input()),
            ParseState::DeltaDeferred | ParseState::DeltaMaterialized => {
                self.materialize_delta();
                Ok(false)
            }
            ParseState::Initial | ParseState::DeltaAwaitingTopLevel => {
                make_proto_parse_error("SpecsEnvelope", "Entity envelope before top-level envelope")
            }
            ParseState::DeltaDeferredValidated | ParseState::DeltaMaterializedValidated => {
                make_proto_parse_error(
                    "SpecsEnvelope",
                    "Unexpected entity envelope after delta checksums",
                )
            }
        }
    }

    /// Return successfully applied dynamic-config deletions when requested;
    /// ordinary full responses skip malformed deletions, and deltas skip empty ones.
    pub(super) fn handle_deletions(
        &mut self,
        envelope: pb::SpecsEnvelope,
        collect_dynamic_config_names: bool,
    ) -> Result<Option<Vec<String>>, StatsigErr> {
        let is_full = match self.state {
            ParseState::Full => true,
            ParseState::DeltaDeferred | ParseState::DeltaMaterialized => false,
            _ => return make_proto_parse_error("SpecsEnvelope", "Unexpected deletions envelope"),
        };
        let deletions = match log_parse_result(self.ops_stats, decode_deletions_update(envelope)) {
            Ok(deletions) => deletions,
            Err(_) if self.tolerates_malformed_input() => return Ok(None),
            Err(error) => return Err(error),
        };
        if !is_full && deletions_are_empty(&deletions) {
            return Ok(None);
        }
        if !is_full {
            self.materialize_delta();
        }
        if let Some(changes) = &mut self.map_changes {
            changes.record_deletions(&deletions);
        }
        let deleted_dynamic_configs =
            collect_dynamic_config_names.then(|| deletions.dynamic_configs.clone());
        self.next_specs
            .apply_deletions(deletions, &mut self.next_field_checksums);
        Ok(deleted_dynamic_configs)
    }

    pub(super) fn handle_checksums(
        &mut self,
        envelope: pb::SpecsEnvelope,
    ) -> Result<(), StatsigErr> {
        let (checksums, next_state) = match self.state {
            ParseState::Full => (&self.next_field_checksums, ParseState::Full),
            ParseState::DeltaDeferred => (
                self.current_field_checksums,
                ParseState::DeltaDeferredValidated,
            ),
            ParseState::DeltaMaterialized => (
                &self.next_field_checksums,
                ParseState::DeltaMaterializedValidated,
            ),
            _ => return make_proto_parse_error("SpecsEnvelope", "Unexpected checksums envelope"),
        };
        match checksums.validate_envelope(envelope) {
            Ok(()) => {
                self.state = next_state;
                self.ops_stats.log_checksum_validation_result(true);
                Ok(())
            }
            Err(e) => {
                self.ops_stats.log_checksum_validation_result(false);
                Err(StatsigErr::ChecksumFailure(format!(
                    "Failed to apply protobuf checksums update: {e}"
                )))
            }
        }
    }

    pub(super) fn handle_copy_prev(&mut self) -> Result<(), StatsigErr> {
        if self.options.is_strict_full() {
            return make_proto_parse_error("SpecsEnvelope", "Expected full snapshot, found delta");
        }
        if self.state != ParseState::Initial || self.parsed_envelopes_count != 1 {
            return make_proto_parse_error(
                "SpecsEnvelope",
                "Duplicate or misplaced copy-prev envelope",
            );
        }
        self.next_field_checksums = *self.current_field_checksums;
        self.state = ParseState::DeltaAwaitingTopLevel;
        Ok(())
    }

    fn validate_control_checksum(&self, checksum: &str) -> Result<(), StatsigErr> {
        let expected = self
            .top_level_envelope_checksum
            .as_deref()
            .or(self.next_specs.checksum.as_deref());
        if !checksum.is_empty() && expected.is_some_and(|s| !s.is_empty() && s != checksum) {
            return make_proto_parse_error("SpecsEnvelope", "Conflicting full snapshot checksums");
        }
        Ok(())
    }

    pub(super) fn finish(&mut self, done_checksum: &str) -> Result<ProtobufUpdate, StatsigErr> {
        if self.options.is_strict_full() {
            self.validate_control_checksum(done_checksum)?;
        }
        match self.state {
            ParseState::Full => Ok(ProtobufUpdate::Materialized {
                field_checksums: self.next_field_checksums,
                is_delta: false,
            }),
            ParseState::DeltaMaterializedValidated => Ok(ProtobufUpdate::Materialized {
                field_checksums: self.next_field_checksums,
                is_delta: true,
            }),
            ParseState::DeltaDeferredValidated => {
                if self
                    .next_specs
                    .has_same_semantic_values_as(self.current_specs)
                    && self.next_specs.time > 0
                {
                    if let Some(checksum) = self
                        .next_specs
                        .checksum
                        .as_ref()
                        .filter(|checksum| !checksum.is_empty())
                    {
                        return Ok(ProtobufUpdate::CursorOnly {
                            lcut: self.next_specs.time,
                            checksum: checksum.clone(),
                            // Equal maps can have different wire bytes, or a JSON
                            // bootstrap may not have established a digest yet.
                            field_checksums: self.next_field_checksums,
                        });
                    }
                }

                self.copy_previous_values();
                Ok(ProtobufUpdate::Materialized {
                    field_checksums: self.next_field_checksums,
                    is_delta: true,
                })
            }
            ParseState::Initial | ParseState::DeltaAwaitingTopLevel => {
                make_proto_parse_error("SpecsEnvelope", "Missing top-level envelope")
            }
            ParseState::DeltaDeferred | ParseState::DeltaMaterialized => make_proto_parse_error(
                "SpecsEnvelope",
                "Missing checksums envelope for delta response",
            ),
        }
    }
}
