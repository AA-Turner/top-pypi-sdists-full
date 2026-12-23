use std::io::{BufReader, Read};
use std::sync::Arc;

use crate::specs_response::statsig_config_specs as pb;
use crate::{
    StatsigErr,
    networking::{ResponseData, ResponseDataStream},
    specs_response::proto_compression::{ProtoCompression, ProtobufBody},
};
use brotli::Decompressor;
use bytes::BytesMut;
use prost::Message;
use zstd::stream::read::Decoder as ZstdDecoder;

// Configuration responses expand to several megabytes. Keeping the decoder's
// input and output buffers at 32 KiB avoids resuming it for every 4 KiB.
pub const BUFFER_SIZE: usize = 32 * 1024;
// A frame is one envelope (e.g., one rule set), *not* the complete snapshot.
// Allow large individual entities while bounding the buffer for an untrusted delimiter.
const MAX_DECODED_DCS_FRAME_BYTES: usize = 64 * 1024 * 1024;

#[derive(Clone, PartialEq, prost::Message)]
pub(crate) struct ProtobufSnapshotCursor {
    #[prost(uint64, tag = "2")]
    pub(crate) lcut: u64,
    #[prost(string, tag = "5")]
    pub(crate) checksum: String,
}

#[derive(Clone, PartialEq, prost::Message)]
struct SnapshotEnvelope {
    #[prost(int32, tag = "1")]
    kind: i32,
    #[prost(bytes = "bytes", optional, tag = "4")]
    data: Option<bytes::Bytes>,
}

pub(crate) fn read_snapshot_cursor(mut reader: impl Read) -> Option<ProtobufSnapshotCursor> {
    let mut delimiter = [0_u8; 10];
    let mut delimiter_len = 0;
    loop {
        reader
            .read_exact(&mut delimiter[delimiter_len..delimiter_len + 1])
            .ok()?;
        delimiter_len += 1;
        if delimiter[delimiter_len - 1] & 0x80 == 0 {
            break;
        }
        if delimiter_len == delimiter.len() {
            return None;
        }
    }

    let envelope_len = prost::decode_length_delimiter(&delimiter[..delimiter_len]).ok()?;
    let mut encoded_envelope = Vec::new();
    reader
        .take(u64::try_from(envelope_len).ok()?)
        .read_to_end(&mut encoded_envelope)
        .ok()?;
    if encoded_envelope.len() != envelope_len {
        return None;
    }

    let envelope = SnapshotEnvelope::decode(bytes::Bytes::from(encoded_envelope)).ok()?;
    if pb::SpecsEnvelopeKind::try_from(envelope.kind).ok()? != pb::SpecsEnvelopeKind::TopLevel {
        return None;
    }
    let cursor = ProtobufSnapshotCursor::decode(envelope.data?).ok()?;
    (cursor.lcut > 0).then_some(cursor)
}

pub struct ProtoStreamReader<'a, R: Read = std::io::Empty> {
    source: ProtoStreamSource<'a, R>,
    // Readers survive hydration awaits. Keep their scratch bytes out of the
    // inline future state and the native stack used to construct or move it.
    scratch: Box<[u8]>,
    buf: BytesMut,
}

impl<'a> ProtoStreamReader<'a> {
    pub fn new(data: &'a mut ResponseData) -> Self {
        if let Some(bytes) = data.get_prepared_protobuf_stream() {
            return Self::from_prepared_stream(bytes);
        }

        Self::new_brotli(data)
    }

    pub(crate) fn new_for_response(data: &'a mut ResponseData) -> Result<Self, StatsigErr> {
        if let Some(bytes) = data.get_prepared_protobuf_stream() {
            return Ok(Self::from_prepared_stream(bytes));
        }

        match ProtobufBody::from_response(data) {
            Some(ProtobufBody::Decoded { delta }) => {
                Ok(Self::from_source(ProtoStreamSource::Decoded {
                    first_kind: Some(if delta {
                        pb::SpecsEnvelopeKind::CopyPrev
                    } else {
                        pb::SpecsEnvelopeKind::TopLevel
                    }),
                    stream: data.get_stream_mut(),
                }))
            }
            Some(ProtobufBody::Compressed {
                wire: ProtoCompression::Zstd,
                ..
            }) => {
                let zstd = ZstdDecoder::new(data.get_stream_mut())
                    .map_err(|e| read_error("ZstdDecompressorInit", e))?;
                Ok(Self::from_source(ProtoStreamSource::Zstd(Box::new(zstd))))
            }
            // Direct decoder callers and datastore hydration also pass headerless Brotli.
            Some(ProtobufBody::Compressed {
                wire: ProtoCompression::Brotli,
                ..
            })
            | None => Ok(Self::new_brotli(data)),
        }
    }

    fn new_brotli(data: &'a mut ResponseData) -> Self {
        let decoder = Decompressor::new(data.get_stream_mut(), BUFFER_SIZE);
        Self::from_source(ProtoStreamSource::Brotli(Box::new(decoder)))
    }

    fn from_prepared_stream(bytes: Arc<Vec<u8>>) -> Self {
        Self::from_source(ProtoStreamSource::Prepared(PreparedStreamReader {
            bytes,
            position: 0,
        }))
    }
}

impl<'a, R: Read> ProtoStreamReader<'a, R> {
    pub(crate) fn from_reader(reader: R) -> Self {
        Self::from_source(ProtoStreamSource::Reader(reader))
    }

    fn from_source(source: ProtoStreamSource<'a, R>) -> Self {
        Self {
            source,
            scratch: vec![0u8; BUFFER_SIZE].into_boxed_slice(),
            buf: BytesMut::new(),
        }
    }

    pub fn read_next_delimited_proto(&mut self) -> Result<BytesMut, StatsigErr> {
        let required_len = self.read_length_delimiter()?;

        // Bound a single decoded frame even when the response is spooled to disk.
        // Do not apply a new size limit to existing custom-codec readers.
        if matches!(self.source, ProtoStreamSource::Decoded { .. })
            && required_len > MAX_DECODED_DCS_FRAME_BYTES
        {
            return Err(StatsigErr::ProtobufParseError(
                "DecodeLengthDelimiter".to_string(),
                "decoded DCS protobuf frame exceeds 64 MiB".to_string(),
            ));
        }

        while self.buf.len() < required_len {
            let read_error_label = self.source.read_error_label();
            match self.source.read(&mut self.scratch) {
                Ok(0) => {
                    return Err(StatsigErr::ProtobufParseError(
                        read_error_label.to_string(),
                        "unexpected EOF while reading protobuf frame".to_string(),
                    ));
                }
                Ok(n) => {
                    self.buf.extend_from_slice(&self.scratch[..n]);
                }
                Err(e) => {
                    return Err(read_error(read_error_label, e));
                }
            }
        }

        let frame = self.buf.split_to(required_len);
        if let ProtoStreamSource::Decoded { first_kind, .. } = &mut self.source {
            if let Some(expected) = first_kind.take() {
                #[derive(Clone, PartialEq, prost::Message)]
                struct EnvelopeKindOnly {
                    #[prost(int32, tag = "1")]
                    kind: i32,
                }
                let kind = EnvelopeKindOnly::decode_length_delimited(frame.as_ref())
                    .map_err(|err| {
                        StatsigErr::ProtobufParseError("SpecsEnvelope".into(), err.to_string())
                    })?
                    .kind;
                if kind != expected as i32 {
                    return Err(StatsigErr::ChecksumFailure(
                        "DCS protobuf first frame does not match x-deltas-used".into(),
                    ));
                }
            }
        }
        Ok(frame)
    }

    pub(crate) fn validate_eof(&mut self) -> Result<(), StatsigErr> {
        if !self.buf.is_empty()
            || self
                .source
                .has_trailing_bytes()
                .map_err(|e| read_error(self.source.read_error_label(), e))?
        {
            return Err(StatsigErr::ProtobufParseError(
                "SpecsEnvelope".into(),
                "Trailing bytes after Done".into(),
            ));
        }
        Ok(())
    }

    pub fn sample_current_buf(&self) -> String {
        let len = std::cmp::min(self.buf.len(), 100);
        let slice = &self.buf.as_ref()[..len];
        String::from_utf8(slice.to_vec()).unwrap_or_default()
    }

    fn read_length_delimiter(&mut self) -> Result<usize, StatsigErr> {
        loop {
            match prost::decode_length_delimiter(self.buf.as_ref()) {
                Ok(data_len) => {
                    return prost::length_delimiter_len(data_len)
                        .checked_add(data_len)
                        .ok_or_else(|| {
                            StatsigErr::ProtobufParseError(
                                "DecodeLengthDelimiter".to_string(),
                                "protobuf frame length overflow".to_string(),
                            )
                        });
                }
                Err(e) if self.buf.len() >= 10 => {
                    return Err(StatsigErr::ProtobufParseError(
                        "DecodeLengthDelimiter".to_string(),
                        e.to_string(),
                    ));
                }
                Err(_) => {
                    let read_len = self
                        .source
                        .read(&mut self.scratch)
                        .map_err(|e| read_error("ReadLengthDelimiter", e))?;

                    if read_len == 0 {
                        return Err(StatsigErr::ProtobufParseError(
                            "ReadLengthDelimiter".to_string(),
                            "unexpected EOF while reading length delimiter".to_string(),
                        ));
                    }

                    self.buf.extend_from_slice(&self.scratch[..read_len]);
                }
            }
        }
    }
}

enum ProtoStreamSource<'a, R: Read> {
    Reader(R),
    Decoded {
        stream: &'a mut dyn ResponseDataStream,
        first_kind: Option<pb::SpecsEnvelopeKind>,
    },
    Brotli(Box<Decompressor<&'a mut dyn ResponseDataStream>>),
    Zstd(Box<ZstdDecoder<'static, BufReader<&'a mut dyn ResponseDataStream>>>),
    Prepared(PreparedStreamReader),
}

impl<R: Read> ProtoStreamSource<'_, R> {
    fn has_trailing_bytes(&mut self) -> std::io::Result<bool> {
        fn has_byte(reader: &mut impl Read) -> std::io::Result<bool> {
            read_retrying_interrupts(reader, &mut [0]).map(|n| n != 0)
        }

        if has_byte(self)? {
            return Ok(true);
        }
        let Self::Brotli(reader) = self else {
            return Ok(false);
        };
        // Brotli reports unused buffered input on the read *after* its first
        // EOF. The response can also have bytes the decoder never buffered.
        Ok(has_byte(reader)? || has_byte(reader.get_mut())?)
    }

    const fn read_error_label(&self) -> &'static str {
        match self {
            Self::Reader(_) | Self::Decoded { .. } => "ProtobufReaderRead",
            Self::Brotli(_) => "BrotliDecompressorRead",
            Self::Zstd(_) => "ZstdDecompressorRead",
            // Preserve the pre-zstd error label for the existing prepared path.
            Self::Prepared(_) => "BrotliDecompressorRead",
        }
    }
}

impl<R: Read> Read for ProtoStreamSource<'_, R> {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        match self {
            Self::Reader(reader) => read_retrying_interrupts(reader, buf),
            Self::Decoded { stream, .. } => read_retrying_interrupts(stream, buf),
            Self::Brotli(reader) => read_retrying_interrupts(reader, buf),
            Self::Zstd(reader) => read_retrying_interrupts(reader, buf),
            Self::Prepared(reader) => read_retrying_interrupts(reader, buf),
        }
    }
}

fn read_retrying_interrupts(reader: &mut impl Read, buf: &mut [u8]) -> std::io::Result<usize> {
    loop {
        match reader.read(buf) {
            Err(error) if error.kind() == std::io::ErrorKind::Interrupted => continue,
            result => return result,
        }
    }
}

struct PreparedStreamReader {
    bytes: Arc<Vec<u8>>,
    position: usize,
}

impl Read for PreparedStreamReader {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        let remaining = &self.bytes[self.position..];
        let read_len = remaining.len().min(buf.len());
        buf[..read_len].copy_from_slice(&remaining[..read_len]);
        self.position += read_len;
        Ok(read_len)
    }
}

fn read_error(label: &str, error: std::io::Error) -> StatsigErr {
    use std::io::ErrorKind;
    match error.kind() {
        ErrorKind::ConnectionReset
        | ErrorKind::ConnectionAborted
        | ErrorKind::NotConnected
        | ErrorKind::BrokenPipe
        | ErrorKind::TimedOut
        | ErrorKind::WouldBlock => StatsigErr::SerializationError(error.to_string()),
        _ => StatsigErr::ProtobufParseError(label.to_string(), error.to_string()),
    }
}
