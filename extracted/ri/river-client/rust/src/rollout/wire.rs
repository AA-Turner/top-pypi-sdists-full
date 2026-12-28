//! Protobuf framing the core writes and reads by hand.
//!
//! Submissions carry each prompt's whole context, tens of thousands of ids
//! that grow by a few thousand a turn. The core keeps every rollout's context
//! already varint-encoded and appends only new ids, so an envelope is a copy.
//! Envelopes are written in field-number order with proto3's implicit
//! presence, which is how the Python client's protobuf runtime (upb)
//! serializes them: the same request encodes to the same bytes.
//!
//! Results are read the same way: a `SamplingResult` is split into its fields
//! without decoding the `InferenceResponse` inside, whose bytes go to Python
//! as they arrived.

use bytes::{Bytes, BytesMut};

use crate::rollout::config::{Policy, Source, Template};

// Wire types.
const VARINT: u32 = 0;
const FIXED64: u32 = 1;
const LEN: u32 = 2;

pub fn put_varint(out: &mut Vec<u8>, mut value: u64) {
    while value >= 0x80 {
        out.push((value as u8) | 0x80);
        value >>= 7;
    }
    out.push(value as u8);
}

fn put_key(out: &mut Vec<u8>, field: u32, wire_type: u32) {
    put_varint(out, u64::from((field << 3) | wire_type));
}

fn put_bytes(out: &mut Vec<u8>, field: u32, value: &[u8]) {
    put_key(out, field, LEN);
    put_varint(out, value.len() as u64);
    out.extend_from_slice(value);
}

/// A proto3 string with implicit presence: omitted when empty.
fn put_string(out: &mut Vec<u8>, field: u32, value: &str) {
    if !value.is_empty() {
        put_bytes(out, field, value.as_bytes());
    }
}

fn put_int(out: &mut Vec<u8>, field: u32, value: i64) {
    put_key(out, field, VARINT);
    // int64 and enums: two's complement, ten bytes when negative.
    put_varint(out, value as u64);
}

fn put_double(out: &mut Vec<u8>, field: u32, value: f64) {
    if value.to_bits() != 0 {
        put_key(out, field, FIXED64);
        out.extend_from_slice(&value.to_le_bytes());
    }
}

/// Appends token ids as packed `int64` varints, `input_ids`' encoding.
pub fn push_ids(wire: &mut Vec<u8>, ids: &[i32]) {
    wire.reserve(ids.len() * 3);
    for &id in ids {
        put_varint(wire, id as u64);
    }
}

/// One prompt of a submission.
pub struct Prompt<'a> {
    pub max_tokens: i64,
    pub seed: i64,
    /// The context as packed varints (`push_ids`).
    pub ids: &'a [u8],
    /// `routing_chunk`: absent, present without a start, or with one.
    pub routing_chunk: Option<Option<i64>>,
    /// Optional advisory routing key (trajectory ID) written to field 21.
    pub routing_key: &'a str,
}

/// Batch-level envelope fields.
pub struct Header<'a> {
    pub idempotency_key: &'a str,
    pub pinned_policy_id: &'a str,
    pub latest_snapshot: bool,
    /// One normalized UUID per prompt, with the batch's KV policy.
    pub retained_kv: Option<(&'a [String], KvPolicy<'a>)>,
}

pub struct KvPolicy<'a> {
    pub max_staleness: u32,
    pub anchor_policy_id: &'a str,
    pub refill_on_limit: bool,
    pub previous_policy_id: &'a str,
}

fn encode_prompt(out: &mut Vec<u8>, template: &Template, prompt: &Prompt<'_>) {
    // InferencePrompt, field order. `prompt` (1) stays empty for token input.
    if prompt.max_tokens != 0 {
        put_int(out, 2, prompt.max_tokens);
    }
    put_double(out, 3, template.temperature);
    put_double(out, 4, template.top_p);
    if template.top_k != 0 {
        put_int(out, 5, template.top_k);
    }
    for stop in &template.stop {
        // Repeated strings keep empty elements.
        put_bytes(out, 6, stop.as_bytes());
    }
    // `optional int64 seed`: explicit presence.
    put_int(out, 7, prompt.seed);
    if let Some(width) = template.logprobs {
        put_int(out, 8, width);
    }
    if template.return_expert_routing {
        put_int(out, 11, 1);
    }
    if !prompt.ids.is_empty() {
        put_bytes(out, 12, prompt.ids);
    }
    if template.logprobs.is_some() {
        // top_logprobs_format: the packed format, version 1.
        put_int(out, 18, 1);
    }
    if template.return_sampling_log_mass {
        put_int(out, 19, 1);
    }
    if let Some(start) = prompt.routing_chunk {
        // RoutingChunk { optional int64 start = 1 }: explicit presence, so a
        // start of zero is written and an absent one leaves the message empty.
        let mut chunk = Vec::new();
        if let Some(start) = start {
            put_int(&mut chunk, 1, start);
        }
        put_bytes(out, 20, &chunk);
    }
    put_string(out, 21, prompt.routing_key);
}

/// Encodes a `SubmitSamplingBatchRequest`.
pub fn encode_submission(
    source: &Source,
    template: &Template,
    header: &Header<'_>,
    prompts: &[Prompt<'_>],
) -> Bytes {
    let mut prompt_bytes: Vec<Vec<u8>> = Vec::with_capacity(prompts.len());
    for prompt in prompts {
        let mut out = Vec::with_capacity(prompt.ids.len() + 128);
        encode_prompt(&mut out, template, prompt);
        prompt_bytes.push(out);
    }
    let mut source_bytes =
        Vec::with_capacity(prompt_bytes.iter().map(|p| p.len() + 6).sum::<usize>() + 128);
    let (source_field, metrics_type) = match source {
        Source::Training {
            model_id,
            metrics_type,
        } => {
            put_string(&mut source_bytes, 1, model_id);
            (2, metrics_type)
        }
        Source::Base {
            base_model,
            metrics_type,
        } => {
            put_string(&mut source_bytes, 1, base_model);
            (3, metrics_type)
        }
        Source::Checkpoint {
            checkpoint_path,
            base_model,
            metrics_type,
        } => {
            put_string(&mut source_bytes, 1, checkpoint_path);
            put_string(&mut source_bytes, 2, base_model);
            (4, metrics_type)
        }
    };
    let prompts_field = if source_field == 4 { 3 } else { 2 };
    let metrics_field = prompts_field + 1;
    for prompt in &prompt_bytes {
        put_bytes(&mut source_bytes, prompts_field, prompt);
    }
    drop(prompt_bytes);
    put_string(&mut source_bytes, metrics_field, metrics_type);

    let mut out = Vec::with_capacity(source_bytes.len() + 256);
    put_string(&mut out, 1, header.idempotency_key);
    put_bytes(&mut out, source_field, &source_bytes);
    drop(source_bytes);
    put_string(&mut out, 5, header.pinned_policy_id);
    if let Some((groups, policy)) = &header.retained_kv {
        for group in *groups {
            put_bytes(&mut out, 6, group.as_bytes());
        }
        let mut kv = Vec::new();
        if policy.max_staleness != 0 {
            put_int(&mut kv, 1, i64::from(policy.max_staleness));
        }
        put_string(&mut kv, 2, policy.anchor_policy_id);
        if policy.refill_on_limit {
            put_int(&mut kv, 3, 1);
        }
        put_string(&mut kv, 4, policy.previous_policy_id);
        put_bytes(&mut out, 7, &kv);
    }
    if header.latest_snapshot {
        put_int(&mut out, 8, 1);
    }
    Bytes::from(out)
}

/// The envelope fields a policy and a batch's first request decide: a pinned
/// batch (a trajectory's pin, or a request pinned to a policy in either
/// sampling policy) sends `pinned_policy_id` and no policy selection.
pub fn header_policy<'a>(policy: &Policy, pin: &'a str) -> (&'a str, bool) {
    if policy.pins && !pin.is_empty() {
        (pin, false)
    } else {
        ("", policy.latest_snapshot)
    }
}

/// Encodes a `RetrieveSamplingResultsRequest`.
pub fn encode_retrieve(request_ids: &[&str], model_id: Option<&str>) -> Bytes {
    let mut out = Vec::with_capacity(request_ids.len() * 40 + 64);
    for id in request_ids {
        put_bytes(&mut out, 1, id.as_bytes());
    }
    if let Some(model_id) = model_id {
        // `optional string model_id`: explicit presence.
        put_bytes(&mut out, 2, model_id.as_bytes());
    }
    Bytes::from(out)
}

/// One field of an encoded message.
pub enum Field<'a> {
    Varint(u64),
    Len(&'a [u8]),
    Other,
}

/// Iterates the fields of an encoded message; None on malformed input.
pub fn fields(mut data: &[u8]) -> Option<Vec<(u32, Field<'_>)>> {
    let mut out = Vec::new();
    while !data.is_empty() {
        let (key, rest) = read_varint(data)?;
        data = rest;
        let field = (key >> 3) as u32;
        match (key & 7) as u32 {
            VARINT => {
                let (value, rest) = read_varint(data)?;
                data = rest;
                out.push((field, Field::Varint(value)));
            }
            FIXED64 => {
                data = data.get(8..)?;
                out.push((field, Field::Other));
            }
            LEN => {
                let (len, rest) = read_varint(data)?;
                let len = usize::try_from(len).ok()?;
                let value = rest.get(..len)?;
                data = &rest[len..];
                out.push((field, Field::Len(value)));
            }
            5 => {
                data = data.get(4..)?;
                out.push((field, Field::Other));
            }
            _ => return None,
        }
    }
    Some(out)
}

pub fn read_varint(data: &[u8]) -> Option<(u64, &[u8])> {
    let mut value = 0u64;
    for (index, &byte) in data.iter().enumerate().take(10) {
        value |= u64::from(byte & 0x7f) << (7 * index);
        if byte < 0x80 {
            return Some((value, &data[index + 1..]));
        }
    }
    None
}

/// A `SamplingResult`, its inference left encoded.
#[derive(Debug)]
pub enum Outcome {
    Pending,
    /// The encoded `InferenceResponse`, a view of the received frame.
    Inference(Bytes),
    Failed {
        category: String,
        message: String,
    },
    Error {
        code: i32,
        message: String,
    },
    Missing,
}

/// Splits an encoded `SamplingResult`; `frame` owns `data`'s bytes.
pub fn sampling_result(frame: &Bytes, data: &[u8]) -> Option<(String, Outcome)> {
    let mut request_id = String::new();
    let mut outcome = Outcome::Missing;
    for (field, value) in fields(data)? {
        match (field, value) {
            (1, Field::Len(id)) => request_id = std::str::from_utf8(id).ok()?.to_owned(),
            (2, Field::Varint(_)) => outcome = Outcome::Pending,
            (3, Field::Len(inference)) => outcome = Outcome::Inference(slice_of(frame, inference)),
            (4, Field::Len(failed)) => {
                let (mut category, mut message) = (String::new(), String::new());
                for (field, value) in fields(failed)? {
                    match (field, value) {
                        (1, Field::Len(v)) => category = String::from_utf8_lossy(v).into_owned(),
                        (2, Field::Len(v)) => message = String::from_utf8_lossy(v).into_owned(),
                        _ => {}
                    }
                }
                outcome = Outcome::Failed { category, message };
            }
            (5, Field::Len(error)) => {
                let (mut code, mut message) = (0, String::new());
                for (field, value) in fields(error)? {
                    match (field, value) {
                        (1, Field::Varint(v)) => code = v as i32,
                        (2, Field::Len(v)) => message = String::from_utf8_lossy(v).into_owned(),
                        _ => {}
                    }
                }
                outcome = Outcome::Error { code, message };
            }
            _ => {}
        }
    }
    Some((request_id, outcome))
}

/// `frame`'s bytes at `part`, which must lie inside it; shares the buffer.
pub fn slice_of(frame: &Bytes, part: &[u8]) -> Bytes {
    if part.is_empty() {
        return Bytes::new();
    }
    let start = part.as_ptr() as usize - frame.as_ptr() as usize;
    frame.slice(start..start + part.len())
}

/// Copies `data` into a `Bytes` the codec can hand out as a frame.
pub fn frame(data: &[u8]) -> Bytes {
    BytesMut::from(data).freeze()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::pb::river::api::v1 as pb;
    use prost::Message;

    fn template() -> Template {
        Template {
            temperature: 1.0,
            top_p: 1.0,
            top_k: -1,
            stop: vec!["<|observation|>".into(), "<|user|>".into()],
            logprobs: Some(32),
            return_expert_routing: true,
            return_sampling_log_mass: false,
        }
    }

    #[test]
    fn submissions_decode_to_the_requested_fields() {
        let contexts: Vec<Vec<i32>> = vec![vec![1, 300, 151_000, 0], (0..5000).collect()];
        let wires: Vec<Vec<u8>> = contexts
            .iter()
            .map(|ids| {
                let mut wire = Vec::new();
                push_ids(&mut wire, ids);
                wire
            })
            .collect();
        let prompts: Vec<Prompt<'_>> = wires
            .iter()
            .enumerate()
            .map(|(i, ids)| Prompt {
                max_tokens: 32_768,
                seed: 17 + i as i64,
                ids,
                routing_chunk: None,
                routing_key: "",
            })
            .collect();
        let groups = vec![
            "4f8a2a43-49b0-4d55-bd5a-5ed0f4a7f7ec".to_owned(),
            "5f8a2a43-49b0-4d55-bd5a-5ed0f4a7f7ec".to_owned(),
        ];
        let header = Header {
            idempotency_key: "k",
            pinned_policy_id: "",
            latest_snapshot: true,
            retained_kv: Some((
                &groups,
                KvPolicy {
                    max_staleness: 2,
                    anchor_policy_id: "a",
                    refill_on_limit: true,
                    previous_policy_id: "",
                },
            )),
        };
        let source = Source::Training {
            model_id: "s:model:0".into(),
            metrics_type: String::new(),
        };
        let bytes = encode_submission(&source, &template(), &header, &prompts);
        let request = pb::SubmitSamplingBatchRequest::decode(bytes).unwrap();
        assert_eq!(request.idempotency_key, "k");
        assert_eq!(request.retained_kv_groups, groups);
        let kv = request.kv_cache_policy.unwrap();
        assert_eq!(
            (
                kv.max_staleness,
                kv.anchor_policy_id.as_str(),
                kv.refill_on_limit
            ),
            (2, "a", true)
        );
        assert_eq!(request.policy_selection, 1);
        let Some(pb::submit_sampling_batch_request::Source::Training(training)) = request.source
        else {
            panic!("training source")
        };
        assert_eq!(training.model_id, "s:model:0");
        for (prompt, ids) in training.prompts.iter().zip(&contexts) {
            assert_eq!(
                prompt.input_ids,
                ids.iter().map(|&i| i64::from(i)).collect::<Vec<_>>()
            );
            assert_eq!(prompt.max_tokens, 32_768);
            assert_eq!(prompt.top_k, -1);
            assert_eq!(prompt.logprobs, Some(32));
            assert_eq!(prompt.top_logprobs_format, 1);
            assert!(prompt.return_expert_routing);
            assert_eq!(prompt.routing_chunk, None);
            assert_eq!(prompt.stop.len(), 2);
        }
        assert_eq!(training.prompts[1].seed, Some(18));
    }

    #[test]
    fn checkpoint_sources_place_prompts_after_the_base_model() {
        let mut wire = Vec::new();
        push_ids(&mut wire, &[5, 6]);
        let source = Source::Checkpoint {
            checkpoint_path: "river://run/step".into(),
            base_model: "m".into(),
            metrics_type: "t".into(),
        };
        let header = Header {
            idempotency_key: "k",
            pinned_policy_id: "p",
            latest_snapshot: false,
            retained_kv: None,
        };
        let bytes = encode_submission(
            &source,
            &template(),
            &header,
            &[Prompt {
                max_tokens: 4,
                seed: 0,
                ids: &wire,
                routing_chunk: None,
                routing_key: "",
            }],
        );
        let request = pb::SubmitSamplingBatchRequest::decode(bytes).unwrap();
        assert_eq!(request.pinned_policy_id, "p");
        let Some(pb::submit_sampling_batch_request::Source::Checkpoint(checkpoint)) =
            request.source
        else {
            panic!("checkpoint source")
        };
        assert_eq!(
            (
                checkpoint.base_model.as_str(),
                checkpoint.metrics_type.as_str()
            ),
            ("m", "t")
        );
        assert_eq!(checkpoint.prompts[0].input_ids, vec![5, 6]);
        assert_eq!(checkpoint.prompts[0].seed, Some(0));
    }

    #[test]
    fn routing_chunks_keep_an_explicit_start() {
        let mut wire = Vec::new();
        push_ids(&mut wire, &[5, 6]);
        let source = Source::Training {
            model_id: "s:model:0".into(),
            metrics_type: String::new(),
        };
        let header = Header {
            idempotency_key: "k",
            pinned_policy_id: "",
            latest_snapshot: false,
            retained_kv: None,
        };
        let chunks = [None, Some(None), Some(Some(0)), Some(Some(70_000))];
        let prompts: Vec<Prompt<'_>> = chunks
            .iter()
            .map(|&routing_chunk| Prompt {
                max_tokens: 4,
                seed: 0,
                ids: &wire,
                routing_chunk,
                routing_key: "traj-rust-wire-1",
            })
            .collect();
        let bytes = encode_submission(&source, &template(), &header, &prompts);
        let request = pb::SubmitSamplingBatchRequest::decode(bytes.clone()).unwrap();
        let Some(pb::submit_sampling_batch_request::Source::Training(training)) =
            request.source.clone()
        else {
            panic!("training source")
        };
        let decoded: Vec<Option<Option<i64>>> = training
            .prompts
            .iter()
            .map(|prompt| prompt.routing_chunk.as_ref().map(|chunk| chunk.start))
            .collect();
        assert_eq!(decoded, chunks);
        assert!(
            training
                .prompts
                .iter()
                .all(|prompt| prompt.routing_key == "traj-rust-wire-1")
        );
        // The same bytes as the message's own encoding, as for every field.
        assert_eq!(request.encode_to_vec(), bytes);
    }

    #[test]
    fn sampling_results_split_without_decoding_the_inference() {
        let inference = pb::InferenceResponse {
            results: vec![pb::InferenceResult {
                text: "A#".into(),
                token_ids: vec![65, 35],
                ..Default::default()
            }],
            ..Default::default()
        };
        let result = pb::SamplingResult {
            request_id: "op-1".into(),
            response: Some(pb::sampling_result::Response::Inference(inference.clone())),
        };
        let frame = Bytes::from(result.encode_to_vec());
        let (id, outcome) = sampling_result(&frame, &frame).unwrap();
        assert_eq!(id, "op-1");
        let Outcome::Inference(bytes) = outcome else {
            panic!("inference")
        };
        assert_eq!(pb::InferenceResponse::decode(bytes).unwrap(), inference);

        let error = pb::SamplingResult {
            request_id: "op-2".into(),
            response: Some(pb::sampling_result::Response::Error(
                pb::SamplingRetrievalError {
                    code: 14,
                    message: "later".into(),
                },
            )),
        };
        let frame = Bytes::from(error.encode_to_vec());
        let (_, outcome) = sampling_result(&frame, &frame).unwrap();
        assert!(matches!(outcome, Outcome::Error { code: 14, .. }));
        let pending = pb::SamplingResult {
            request_id: "op-3".into(),
            response: Some(pb::sampling_result::Response::Pending(true)),
        };
        let frame = Bytes::from(pending.encode_to_vec());
        assert!(matches!(
            sampling_result(&frame, &frame).unwrap().1,
            Outcome::Pending
        ));
    }

    #[test]
    fn a_pin_is_sent_in_either_sampling_policy_unless_the_checkpoint_is_fixed() {
        let policy = |pins, latest_snapshot| Policy {
            pins,
            latest_snapshot,
            retained_kv: None,
        };
        // A pinned batch: its pin, no policy selection, whatever the run's
        // sampling policy selects for unpinned batches.
        assert_eq!(header_policy(&policy(true, true), "p0"), ("p0", false));
        assert_eq!(header_policy(&policy(true, false), "p0"), ("p0", false));
        // Unpinned batches keep the run's selection.
        assert_eq!(header_policy(&policy(true, true), ""), ("", true));
        assert_eq!(header_policy(&policy(true, false), ""), ("", false));
        // A sampler bound to a fixed checkpoint ignores pins.
        assert_eq!(header_policy(&policy(false, false), "p0"), ("", false));
    }

    #[test]
    fn varints_round_trip() {
        for (value, len) in [(0u64, 1), (127, 1), (128, 2), (16_384, 3), (u64::MAX, 10)] {
            let mut out = Vec::new();
            put_varint(&mut out, value);
            assert_eq!(out.len(), len);
            assert_eq!(read_varint(&out).unwrap().0, value);
        }
    }
}
