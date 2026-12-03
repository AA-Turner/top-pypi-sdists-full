//! A serialized `ForwardBackwardRequest`, produced in order, part by part.
//!
//! The body is what `_ForwardBackwardPiece.serialize` writes: the request's
//! fields numbered below `forward_backward_input` (`head`), that field's tag
//! and length, one `ForwardBackwardInput.data` entry per datum (a `Datum`
//! whose `data` is the Nested payload), the input's other fields (`input`),
//! then the request's later fields (`tail`). Python serializes `head`,
//! `input` and `tail` with its protobuf runtime, so the settings are encoded
//! exactly as an inline request's are; this module only adds the datums.
//!
//! Datums are encoded on blocking threads, several ahead of the one being
//! emitted, and emitted in order; nothing holds more than that window.

use std::sync::Arc;

use bytes::Bytes;
use futures::stream::{self, Stream, StreamExt};
use tokio::sync::Semaphore;

use super::Error;
use super::datum::Datum;

const INPUT_FIELD_TAG: u8 = (3 << 3) | 2;
const DATA_FIELD_TAG: u8 = (1 << 3) | 2;

pub fn varint_size(mut value: u64) -> usize {
    let mut size = 1;
    while value >= 0x80 {
        value >>= 7;
        size += 1;
    }
    size
}

pub fn put_varint(out: &mut Vec<u8>, mut value: u64) {
    while value >= 0x80 {
        out.push((value as u8) | 0x80);
        value >>= 7;
    }
    out.push(value as u8);
}

fn delimited_size(payload: usize) -> usize {
    1 + varint_size(payload as u64) + payload
}

/// The `ForwardBackwardInput.data` entry's size for a payload this long.
pub fn datum_field_size(payload: usize) -> usize {
    delimited_size(delimited_size(payload))
}

/// The datums of one request, with their settings for this request.
#[derive(Clone)]
pub struct Batch {
    pub datums: Arc<[Datum]>,
    pub start: usize,
    pub stop: usize,
    /// False strips `expert_routing_handle` (`_ForwardBackwardPiece.without_routing`).
    pub routing: bool,
    /// Payload sizes, computed from shapes alone.
    pub payload_sizes: Arc<[usize]>,
}

impl Batch {
    pub fn new(datums: Vec<Datum>, routing: bool) -> Result<Self, Error> {
        for datum in &datums {
            datum.validate()?;
        }
        let payload_sizes = datums.iter().map(|d| d.payload_size(routing)).collect();
        let stop = datums.len();
        Ok(Batch {
            datums: datums.into(),
            start: 0,
            stop,
            routing,
            payload_sizes,
        })
    }

    pub fn len(&self) -> usize {
        self.stop - self.start
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    pub fn slice(&self, start: usize, stop: usize) -> Result<Self, Error> {
        if start > stop || stop > self.len() {
            return Err(Error::Invalid("batch slice out of range".into()));
        }
        Ok(Batch {
            datums: self.datums.clone(),
            start: self.start + start,
            stop: self.start + stop,
            routing: self.routing,
            payload_sizes: self.payload_sizes.clone(),
        })
    }

    /// The same datums without their routing handles.
    pub fn without_routing(&self) -> Self {
        let payload_sizes = self.datums.iter().map(|d| d.payload_size(false)).collect();
        Batch {
            datums: self.datums.clone(),
            start: self.start,
            stop: self.stop,
            routing: false,
            payload_sizes,
        }
    }

    pub fn payload_size(&self, index: usize) -> usize {
        self.payload_sizes[self.start + index]
    }

    /// Each datum's `ForwardBackwardInput.data` entry size.
    pub fn field_sizes(&self) -> Vec<usize> {
        (0..self.len())
            .map(|index| datum_field_size(self.payload_size(index)))
            .collect()
    }

    pub fn datum(&self, index: usize) -> &Datum {
        &self.datums[self.start + index]
    }
}

/// The parts of a request's settings Python serialized.
#[derive(Clone)]
pub struct Envelope {
    pub head: Bytes,
    pub input: Bytes,
    pub tail: Bytes,
}

pub struct Body {
    pub batch: Batch,
    pub envelope: Envelope,
}

impl Body {
    fn input_size(&self) -> usize {
        self.batch.field_sizes().iter().sum::<usize>() + self.envelope.input.len()
    }

    pub fn size(&self) -> usize {
        let input = self.input_size();
        self.envelope.head.len() + delimited_size(input) + self.envelope.tail.len()
    }

    fn prefix(&self) -> Bytes {
        let mut prefix = Vec::with_capacity(self.envelope.head.len() + 11);
        prefix.extend_from_slice(&self.envelope.head);
        prefix.push(INPUT_FIELD_TAG);
        put_varint(&mut prefix, self.input_size() as u64);
        prefix.into()
    }

    /// The body's bytes in order. `window` datums are encoded ahead, each
    /// on a blocking thread holding one of `threads`' permits.
    pub fn parts(
        self: Arc<Self>,
        window: usize,
        threads: Arc<Semaphore>,
    ) -> impl Stream<Item = Result<Bytes, Error>> + Send + 'static {
        let head = stream::iter([Ok(self.prefix())]);
        let body = self.clone();
        let datums = stream::iter(0..self.batch.len())
            .map(move |index| {
                let body = body.clone();
                let threads = threads.clone();
                async move {
                    let _permit = threads.acquire_owned().await.expect("never closed");
                    tokio::task::spawn_blocking(move || {
                        let payload = body.batch.payload_size(index);
                        let mut out = Vec::with_capacity(datum_field_size(payload));
                        out.push(DATA_FIELD_TAG);
                        put_varint(&mut out, delimited_size(payload) as u64);
                        out.push(DATA_FIELD_TAG);
                        put_varint(&mut out, payload as u64);
                        let start = out.len();
                        out.resize(start + payload, 0);
                        let datum = body.batch.datum(index);
                        datum.encode_into(body.batch.routing, &mut out[start..])?;
                        Ok(Bytes::from(out))
                    })
                    .await
                    .map_err(|error| Error::Build(format!("datum encoder panicked: {error}")))?
                }
            })
            .buffered(window.max(1));
        let mut tail = Vec::with_capacity(self.envelope.input.len() + self.envelope.tail.len());
        tail.extend_from_slice(&self.envelope.input);
        tail.extend_from_slice(&self.envelope.tail);
        head.chain(datums)
            .chain(stream::iter([Ok(Bytes::from(tail))]))
    }

    /// The whole body in memory: inline requests and tests.
    pub async fn encode(
        self: Arc<Self>,
        window: usize,
        threads: Arc<Semaphore>,
    ) -> Result<Vec<u8>, Error> {
        let size = self.size();
        let mut out = Vec::with_capacity(size);
        let mut parts = std::pin::pin!(self.parts(window, threads));
        while let Some(part) = parts.next().await {
            out.extend_from_slice(&part?);
        }
        if out.len() != size {
            return Err(Error::Build(format!(
                "request body is {} bytes, planned {size}",
                out.len()
            )));
        }
        Ok(out)
    }
}
