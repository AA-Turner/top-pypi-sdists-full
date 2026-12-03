//! One training datum: where its arrays are, and its encoding.
//!
//! A `SpanDatum` is one run of a trajectory, as `Trajectory._data` builds it
//! and `TrainingBatch` finishes it. Python resolves everything that does not
//! need the arrays (which spans, how many of each generated span's tokens
//! train, the advantage and its normalizer) and names each array's bytes: a
//! place in an open file, or bytes it copied. The encoder reads each array
//! once, into its final place in the payload.
//!
//! For a built-in loss the payload is the dict `_flat_wire_datum` encodes,
//! in its key order: `old_logprobs`, `advantages`, `sampling_log_masses`
//! (when the spans have them), `input_ids`, `attention_mask`,
//! `expert_routing_handle` (unless dropped), `loss_mask` (when asked for),
//! then `sampler_topk_ids` and `sampler_topk_logprobs` (score centering's
//! top-K metadata). For a custom loss with the default RL inputs it is the
//! dict `_encode_custom_datum` makes: `input_ids`, `expert_routing_handle`,
//! one `__river_loss_column_<i>` per declared input in name order,
//! `__river_loss_position`, `attention_mask` and the captured graph.
//!
//! An `Encoded` datum is a payload Python built itself, for datums whose
//! arrays Python code must compute (a custom loss's input adapter, a
//! proximal-policy correction, images); Rust only places it in the body.

use std::collections::HashMap;
use std::collections::hash_map::Entry;
use std::fs::File;
use std::os::unix::fs::FileExt;
use std::path::Path;
use std::sync::Arc;

use super::Error;
use super::nested::{DType, Layout};

/// A file an array is in.
#[derive(Clone, Debug)]
pub enum FileRef {
    /// A descriptor the batch owns: a file with no name left (a spool of
    /// Python-built payloads).
    Open(Arc<File>),
    /// A segment or arrival record file, opened only while a datum reading
    /// it is encoded, so a batch waiting to be sent holds no descriptor.
    /// Its records never change once written.
    Path(Arc<Path>),
}

/// Files opened while one datum is encoded; closed when it is dropped.
#[derive(Default)]
pub struct Opened(HashMap<Arc<Path>, File>);

impl Opened {
    fn read(&mut self, file: &FileRef, out: &mut [u8], offset: u64) -> Result<(), Error> {
        let file = match file {
            FileRef::Open(file) => file.as_ref(),
            FileRef::Path(path) => match self.0.entry(path.clone()) {
                Entry::Occupied(entry) => entry.into_mut(),
                Entry::Vacant(entry) => entry.insert(File::open(path).map_err(|error| {
                    Error::Build(format!("cannot open {}: {error}", path.display()))
                })?),
            },
        };
        file.read_exact_at(out, offset)
            .map_err(|error| Error::Build(format!("cannot read span data: {error}")))
    }
}

/// Where an array's bytes are.
#[derive(Clone, Debug)]
pub enum Source {
    /// `len` bytes at `offset` in a file.
    File {
        file: FileRef,
        offset: u64,
        len: usize,
    },
    /// Bytes copied from an array held in memory.
    Memory(Arc<[u8]>),
}

impl Source {
    pub fn len(&self) -> usize {
        match self {
            Source::File { len, .. } => *len,
            Source::Memory(bytes) => bytes.len(),
        }
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Reads all of it into `out`, which is exactly as long, opening its
    /// file through `opened`.
    pub fn read_into(&self, out: &mut [u8], opened: &mut Opened) -> Result<(), Error> {
        if out.len() != self.len() {
            return Err(Error::Build(format!(
                "array is {} bytes, its place {}",
                self.len(),
                out.len()
            )));
        }
        match self {
            Source::File { file, offset, .. } => opened.read(file, out, *offset),
            Source::Memory(bytes) => {
                out.copy_from_slice(bytes);
                Ok(())
            }
        }
    }
}

/// What a generated span adds to its datum.
#[derive(Clone, Debug)]
pub struct Generated {
    /// Leading tokens that train (get the advantage and the loss mask).
    pub keep: usize,
    /// float32 per token.
    pub logprobs: Source,
    /// float32 per token, when the datum carries sampling log masses.
    pub masses: Option<Source>,
    /// int32 and float32 `[tokens, K]`, when the datum carries top-K.
    pub topk: Option<(Source, Source)>,
}

#[derive(Clone, Debug)]
pub struct Span {
    /// Tokens in the span.
    pub len: usize,
    /// int32 token ids, chunk by chunk; together `len` of them.
    pub tokens: Vec<Source>,
    pub generated: Option<Generated>,
}

/// A custom loss's default RL input column (`rl.custom_loss._INPUTS`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Column {
    /// int64: the next token at each position, 0 at the last.
    Targets,
    OldLogprobs,
    Advantages,
    /// float32: the loss mask.
    Mask,
}

/// A custom loss whose inputs are the default RL columns.
#[derive(Clone, Debug)]
pub struct Custom {
    /// The declared inputs, in name order.
    pub columns: Vec<Column>,
    /// The captured graph, sent with every datum.
    pub graph: Arc<[u8]>,
}

#[derive(Clone, Debug)]
pub struct SpanDatum {
    pub spans: Vec<Span>,
    /// The advantage generated tokens train with, before normalization.
    pub advantage: f64,
    /// Each advantage is divided by this in float64 and rounded once.
    pub denominator: f64,
    /// `expert_routing_handle`'s UTF-8 bytes; None sends no routing.
    pub routing_handle: Option<Arc<[u8]>>,
    pub masses: bool,
    pub loss_mask: bool,
    /// The top-K width, when the datum carries score centering's metadata.
    pub topk: Option<usize>,
    pub custom: Option<Custom>,
}

/// What fills an array of the payload.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Role {
    OldLogprobs,
    Advantages,
    Masses,
    InputIds,
    Ones,
    Handle,
    LossMask,
    TopkIds,
    TopkLogprobs,
    Targets,
    Graph,
}

impl SpanDatum {
    pub fn tokens(&self) -> usize {
        self.spans.iter().map(|span| span.len).sum()
    }

    /// Checks what Python's builder checks before reading: every source
    /// has its array's size and every generated span follows a prefix.
    pub fn validate(&self) -> Result<(), Error> {
        if self.custom.is_some() && (self.masses || self.topk.is_some()) {
            return Err(Error::Invalid(
                "custom loss datums carry only their declared inputs".into(),
            ));
        }
        let mut offset = 0usize;
        for span in &self.spans {
            let tokens: usize = span.tokens.iter().map(Source::len).sum();
            if tokens != span.len * 4 || span.len == 0 {
                return Err(Error::Invalid(
                    "span token ids do not match its length".into(),
                ));
            }
            if let Some(generated) = &span.generated {
                if offset == 0 {
                    return Err(Error::Invalid(
                        "generated tokens need a conditioning prefix".into(),
                    ));
                }
                if generated.keep > span.len || generated.logprobs.len() != span.len * 4 {
                    return Err(Error::Invalid("generated span arrays do not match".into()));
                }
                if self.masses != generated.masses.is_some()
                    || generated
                        .masses
                        .as_ref()
                        .is_some_and(|masses| masses.len() != span.len * 4)
                {
                    return Err(Error::Invalid(
                        "sampling log masses must cover every generated span or none".into(),
                    ));
                }
                match (&generated.topk, self.topk) {
                    (None, None) => {}
                    (Some((ids, logprobs)), Some(width))
                        if ids.len() == span.len * width * 4
                            && logprobs.len() == span.len * width * 4 => {}
                    _ => {
                        return Err(Error::Invalid(
                            "every generated span must carry the required top-K width".into(),
                        ));
                    }
                }
            }
            offset += span.len;
        }
        if offset == 0 {
            return Err(Error::Invalid("a datum needs tokens".into()));
        }
        Ok(())
    }

    /// The payload's arrays, in order: key, role, dtype and shape.
    fn fields(&self, routing: bool) -> Vec<(String, Role, DType, Vec<u64>)> {
        let n = self.tokens() as u64;
        let handle = self.routing_handle.as_ref().filter(|_| routing);
        let field = |key: &str, role, dtype, shape: Vec<u64>| (key.to_owned(), role, dtype, shape);
        let mut fields = Vec::new();
        if let Some(custom) = &self.custom {
            fields.push(field("input_ids", Role::InputIds, DType::I64, vec![n]));
            if let Some(handle) = handle {
                let len = handle.len() as u64;
                fields.push(field(
                    "expert_routing_handle",
                    Role::Handle,
                    DType::U8,
                    vec![len],
                ));
            }
            for (index, column) in custom.columns.iter().enumerate() {
                let (role, dtype) = match column {
                    Column::Targets => (Role::Targets, DType::I64),
                    Column::OldLogprobs => (Role::OldLogprobs, DType::F32),
                    Column::Advantages => (Role::Advantages, DType::F32),
                    Column::Mask => (Role::LossMask, DType::F32),
                };
                let key = format!("__river_loss_column_{index}");
                fields.push(field(&key, role, dtype, vec![n]));
            }
            fields.push(field(
                "__river_loss_position",
                Role::Ones,
                DType::I64,
                vec![n],
            ));
            fields.push(field("attention_mask", Role::Ones, DType::I64, vec![n]));
            let graph = custom.graph.len() as u64;
            fields.push(field(
                "__river_loss_graph_v1",
                Role::Graph,
                DType::U8,
                vec![graph],
            ));
            return fields;
        }
        fields.push(field(
            "old_logprobs",
            Role::OldLogprobs,
            DType::F32,
            vec![n],
        ));
        fields.push(field("advantages", Role::Advantages, DType::F32, vec![n]));
        if self.masses {
            fields.push(field(
                "sampling_log_masses",
                Role::Masses,
                DType::F32,
                vec![n],
            ));
        }
        fields.push(field("input_ids", Role::InputIds, DType::I64, vec![n]));
        fields.push(field("attention_mask", Role::Ones, DType::I64, vec![n]));
        if let Some(handle) = handle {
            let len = handle.len() as u64;
            fields.push(field(
                "expert_routing_handle",
                Role::Handle,
                DType::U8,
                vec![len],
            ));
        }
        if self.loss_mask {
            fields.push(field("loss_mask", Role::LossMask, DType::F32, vec![n]));
        }
        if let Some(width) = self.topk {
            let shape = vec![n, width as u64];
            fields.push(field(
                "sampler_topk_ids",
                Role::TopkIds,
                DType::I32,
                shape.clone(),
            ));
            fields.push(field(
                "sampler_topk_logprobs",
                Role::TopkLogprobs,
                DType::F32,
                shape,
            ));
        }
        fields
    }

    fn layout(&self, routing: bool) -> (Layout, Vec<Role>) {
        let fields = self.fields(routing);
        let layout = Layout::new(
            &fields
                .iter()
                .map(|(key, _, dtype, shape)| (key.as_str(), *dtype, shape.as_slice()))
                .collect::<Vec<_>>(),
        );
        (
            layout,
            fields.into_iter().map(|(_, role, _, _)| role).collect(),
        )
    }

    fn encode_into(&self, routing: bool, out: &mut [u8]) -> Result<(), Error> {
        let (layout, roles) = self.layout(routing);
        if layout.size != out.len() {
            return Err(Error::Build("datum size changed".into()));
        }
        layout.write_frame(out);
        let region = |role: Role| {
            roles
                .iter()
                .position(|&r| r == role)
                .map(|index| layout.entries[index].range())
        };
        let width = self.topk.unwrap_or(0);

        // Zero what generated spans leave untouched, then read each span's
        // arrays into their rows, one position before the span (a token's
        // logprob is predicted at the position before it).
        let old = region(Role::OldLogprobs);
        let masses = region(Role::Masses);
        let topk = region(Role::TopkIds).zip(region(Role::TopkLogprobs));
        for range in [&old, &masses].into_iter().flatten() {
            out[range.clone()].fill(0);
        }
        if let Some((ids, logprobs)) = &topk {
            out[ids.clone()].fill(0);
            out[logprobs.clone()].fill(0);
        }
        let ids = region(Role::InputIds).expect("every datum has input ids");
        let mut opened = Opened::default();
        let mut scratch = Vec::new();
        let mut offset = 0usize;
        // Trained positions, as [start, end) runs.
        let mut trained = Vec::new();
        for span in &self.spans {
            // Token ids: int32 on disk, int64 on the wire.
            let mut at = ids.start + offset * 8;
            for chunk in &span.tokens {
                scratch.resize(chunk.len(), 0);
                chunk.read_into(&mut scratch, &mut opened)?;
                for id in scratch.chunks_exact(4) {
                    let id = i32::from_le_bytes(id.try_into().unwrap()) as i64;
                    out[at..at + 8].copy_from_slice(&id.to_le_bytes());
                    at += 8;
                }
            }
            if let Some(generated) = &span.generated {
                let row = offset - 1;
                let place = |range: &std::ops::Range<usize>, item: usize| {
                    range.start + row * item..range.start + (row + span.len) * item
                };
                if let Some(old) = &old {
                    generated
                        .logprobs
                        .read_into(&mut out[place(old, 4)], &mut opened)?;
                }
                if let (Some(range), Some(source)) = (&masses, &generated.masses) {
                    source.read_into(&mut out[place(range, 4)], &mut opened)?;
                }
                if let (Some((ids, logprobs)), Some((id_source, logprob_source))) =
                    (&topk, &generated.topk)
                {
                    id_source.read_into(&mut out[place(ids, 4 * width)], &mut opened)?;
                    logprob_source.read_into(&mut out[place(logprobs, 4 * width)], &mut opened)?;
                }
                if generated.keep > 0 {
                    trained.push((row, row + generated.keep));
                }
            }
            offset += span.len;
        }

        // Advantages: the float32 advantage at trained positions, then
        // divided in float64 and rounded once, as `TrainingBatch` does.
        let advantage = self.advantage as f32;
        let zero = (0.0f64 / self.denominator) as f32;
        let normalized = (advantage as f64 / self.denominator) as f32;
        let fill_runs = |out: &mut [u8], range: std::ops::Range<usize>, off: f32, on: f32| {
            for value in out[range.clone()].chunks_exact_mut(4) {
                value.copy_from_slice(&off.to_le_bytes());
            }
            for &(start, end) in &trained {
                for value in out[range.start + start * 4..range.start + end * 4].chunks_exact_mut(4)
                {
                    value.copy_from_slice(&on.to_le_bytes());
                }
            }
        };
        if let Some(range) = region(Role::Advantages) {
            fill_runs(out, range, zero, normalized);
        }
        if let Some(range) = region(Role::LossMask) {
            fill_runs(out, range, 0.0, 1.0);
        }
        for (index, role) in roles.iter().enumerate() {
            let range = layout.entries[index].range();
            match role {
                Role::Ones => {
                    for value in out[range].chunks_exact_mut(8) {
                        value.copy_from_slice(&1i64.to_le_bytes());
                    }
                }
                Role::Handle => {
                    out[range].copy_from_slice(self.routing_handle.as_deref().expect("laid out"))
                }
                Role::Graph => {
                    out[range].copy_from_slice(&self.custom.as_ref().expect("laid out").graph)
                }
                Role::Targets => {
                    // `np.append(ids[1:], 0)`.
                    let len = range.len();
                    out.copy_within(ids.start + 8..ids.end, range.start);
                    out[range.start + len - 8..range.end].fill(0);
                }
                _ => {}
            }
        }
        if let Some((ids, _)) = &topk {
            // The native loss gathers every id, including zero-weight rows.
            if out[ids.clone()]
                .chunks_exact(4)
                .any(|id| i32::from_le_bytes(id.try_into().unwrap()) < 0)
            {
                return Err(Error::Invalid(
                    "score centering requires complete top-K rows without padding".into(),
                ));
            }
        }
        if self.custom.is_some() {
            // `_encode_custom_datum` refuses non-finite columns.
            for role in [Role::OldLogprobs, Role::Advantages, Role::LossMask] {
                if let Some(range) = region(role)
                    && out[range]
                        .chunks_exact(4)
                        .any(|v| !f32::from_le_bytes(v.try_into().unwrap()).is_finite())
                {
                    return Err(Error::Invalid("custom loss inputs must be finite".into()));
                }
            }
        }
        layout.seal(out);
        Ok(())
    }
}

/// A datum of a request.
#[derive(Clone, Debug)]
pub enum Datum {
    /// Built here from its spans.
    Spans(SpanDatum),
    /// Encoded by Python; `without_routing` is the payload without
    /// `expert_routing_handle`, when the two differ.
    Encoded {
        payload: Source,
        without_routing: Option<Source>,
    },
}

impl Datum {
    pub fn validate(&self) -> Result<(), Error> {
        match self {
            Datum::Spans(datum) => datum.validate(),
            Datum::Encoded { .. } => Ok(()),
        }
    }

    fn encoded(payload: &Source, without_routing: &Option<Source>, routing: bool) -> Source {
        match without_routing {
            Some(stripped) if !routing => stripped.clone(),
            _ => payload.clone(),
        }
    }

    /// The Nested payload's size; `routing` false drops the routing handle.
    pub fn payload_size(&self, routing: bool) -> usize {
        match self {
            Datum::Spans(datum) => datum.layout(routing).0.size,
            Datum::Encoded {
                payload,
                without_routing,
            } => Self::encoded(payload, without_routing, routing).len(),
        }
    }

    /// Writes the payload into `out`, which is `payload_size` long.
    pub fn encode_into(&self, routing: bool, out: &mut [u8]) -> Result<(), Error> {
        match self {
            Datum::Spans(datum) => datum.encode_into(routing, out),
            Datum::Encoded {
                payload,
                without_routing,
            } => Self::encoded(payload, without_routing, routing)
                .read_into(out, &mut Opened::default()),
        }
    }

    /// The whole payload.
    pub fn encode(&self, routing: bool) -> Result<Vec<u8>, Error> {
        let mut out = vec![0u8; self.payload_size(routing)];
        self.encode_into(routing, &mut out)?;
        Ok(out)
    }
}
