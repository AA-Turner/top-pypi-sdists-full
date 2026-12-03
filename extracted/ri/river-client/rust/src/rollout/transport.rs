//! gRPC channels, a codec for pre-encoded messages, and errors as the Python
//! client reports them.

use std::marker::PhantomData;
use std::time::Duration;

use bytes::{Buf, BufMut, Bytes};
use tonic::codec::{Codec, CompressionEncoding, DecodeBuf, Decoder, EncodeBuf, Encoder};
use tonic::metadata::{AsciiMetadataKey, AsciiMetadataValue};
use tonic::transport::{Channel, ClientTlsConfig, Endpoint};
use tonic::{Code, Status};

use crate::rollout::config;

pub const SUBMIT_PATH: &str = "/river.api.v1.RiverService/SubmitSamplingBatch";
pub const RETRIEVE_PATH: &str = "/river.api.v1.RiverService/RetrieveSamplingResults";
pub const SUBSCRIBE_PATH: &str = "/river.api.v1.RiverService/SubscribeSamplingResults";
pub const CAPABILITIES_PATH: &str = "/river.api.v1.RiverService/GetServerCapabilities";

/// A new channel: its own HTTP/2 connection, opened on first use.
pub fn channel(endpoint: &config::Endpoint, stream_window: Option<u32>) -> Result<Channel, Error> {
    let scheme = if endpoint.tls { "https" } else { "http" };
    let mut builder =
        Endpoint::from_shared(format!("{scheme}://{}:{}", endpoint.host, endpoint.port))
            .map_err(|error| Error::invalid(format!("invalid River endpoint: {error}")))?
            .tcp_nodelay(true)
            .connect_timeout(Duration::from_secs(30));
    if let Some(window) = stream_window {
        builder = builder.initial_stream_window_size(window);
    }
    if endpoint.tls {
        builder = builder
            .tls_config(
                ClientTlsConfig::new()
                    .with_native_roots()
                    .domain_name(endpoint.host.clone()),
            )
            .map_err(|error| Error::invalid(format!("TLS setup failed: {error}")))?;
    }
    Ok(builder.connect_lazy())
}

/// A request with the client's authentication and attribution metadata.
pub fn request<T>(
    endpoint: &config::Endpoint,
    message: T,
    timeout: Option<Duration>,
) -> tonic::Request<T> {
    let mut request = tonic::Request::new(message);
    for (key, value) in &endpoint.metadata {
        if let (Ok(key), Ok(value)) = (
            AsciiMetadataKey::from_bytes(key.as_bytes()),
            AsciiMetadataValue::try_from(value.as_str()),
        ) {
            request.metadata_mut().insert(key, value);
        }
    }
    if let Some(timeout) = timeout {
        request.set_timeout(timeout);
    }
    request
}

pub fn grpc(
    channel: Channel,
    endpoint: &config::Endpoint,
    compress: bool,
) -> tonic::client::Grpc<Channel> {
    let mut grpc = tonic::client::Grpc::new(channel)
        .max_decoding_message_size(endpoint.max_message_bytes)
        .max_encoding_message_size(endpoint.max_message_bytes);
    if compress && endpoint.gzip {
        grpc = grpc.send_compressed(CompressionEncoding::Gzip);
    }
    grpc
}

/// Sends pre-encoded bytes; receives each response's raw bytes.
#[derive(Default, Clone, Copy)]
pub struct RawCodec;

pub struct RawEncoder;
pub struct RawDecoder;

impl Encoder for RawEncoder {
    type Item = Bytes;
    type Error = Status;

    fn encode(&mut self, item: Bytes, dst: &mut EncodeBuf<'_>) -> Result<(), Status> {
        dst.put(item);
        Ok(())
    }
}

impl Decoder for RawDecoder {
    type Item = Bytes;
    type Error = Status;

    fn decode(&mut self, src: &mut DecodeBuf<'_>) -> Result<Option<Bytes>, Status> {
        let len = src.remaining();
        Ok(Some(src.copy_to_bytes(len)))
    }
}

impl Codec for RawCodec {
    type Encode = Bytes;
    type Decode = Bytes;
    type Encoder = RawEncoder;
    type Decoder = RawDecoder;

    fn encoder(&mut self) -> RawEncoder {
        RawEncoder
    }

    fn decoder(&mut self) -> RawDecoder {
        RawDecoder
    }
}

/// Decodes responses with prost.
pub struct ProstCodec<D>(PhantomData<D>);

impl<D> Default for ProstCodec<D> {
    fn default() -> Self {
        Self(PhantomData)
    }
}

pub struct ProstDecoder<D>(PhantomData<D>);

impl<D: prost::Message + Default + Send + 'static> Decoder for ProstDecoder<D> {
    type Item = D;
    type Error = Status;

    fn decode(&mut self, src: &mut DecodeBuf<'_>) -> Result<Option<D>, Status> {
        D::decode(src)
            .map(Some)
            .map_err(|error| Status::internal(error.to_string()))
    }
}

impl<D: prost::Message + Default + Send + 'static> Codec for ProstCodec<D> {
    type Encode = Bytes;
    type Decode = D;
    type Encoder = RawEncoder;
    type Decoder = ProstDecoder<D>;

    fn encoder(&mut self) -> RawEncoder {
        RawEncoder
    }

    fn decoder(&mut self) -> ProstDecoder<D> {
        ProstDecoder(PhantomData)
    }
}

/// How Python raises a failure.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ErrorKind {
    /// `RiverConnectionError(message, status_code=..., details=...)`.
    Connection,
    /// `RiverTimeoutError(message, request_id=...)`.
    Timeout,
    /// `RiverError(message)`.
    River,
    /// `ValueError(message)`.
    Invalid,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Error {
    pub kind: ErrorKind,
    pub message: String,
    pub status: Option<String>,
    pub details: Option<String>,
}

impl Error {
    pub fn river(message: impl Into<String>) -> Self {
        Self {
            kind: ErrorKind::River,
            message: message.into(),
            status: None,
            details: None,
        }
    }

    pub fn timeout(message: impl Into<String>) -> Self {
        Self {
            kind: ErrorKind::Timeout,
            message: message.into(),
            status: None,
            details: None,
        }
    }

    pub fn invalid(message: impl Into<String>) -> Self {
        Self {
            kind: ErrorKind::Invalid,
            message: message.into(),
            status: None,
            details: None,
        }
    }

    /// As `RiverConnectionError.from_grpc_error(error, context)`.
    pub fn from_status(status: &Status, context: &str) -> Self {
        let code = status.code();
        let message = base_message(code).map_or_else(|| format!("{context} failed"), str::to_owned);
        let details = status.message();
        Self {
            kind: ErrorKind::Connection,
            message,
            status: Some(code_name(code).to_owned()),
            details: (!details.is_empty()).then(|| details.to_owned()),
        }
    }

    /// A per-handle retrieval error, as `sampling._retrieval_error`.
    pub fn retrieval(code: i32, message: String) -> Self {
        Self {
            kind: ErrorKind::Connection,
            message,
            status: Some(code_name(Code::from(code)).to_owned()),
            details: None,
        }
    }

    pub fn status_name(&self) -> Option<&str> {
        self.status.as_deref()
    }
}

/// Codes a retry cannot clear (`client._POLL_TERMINAL_STATUS_CODES`).
pub fn terminal(status: &str) -> bool {
    matches!(
        status,
        "UNAUTHENTICATED"
            | "PERMISSION_DENIED"
            | "NOT_FOUND"
            | "INVALID_ARGUMENT"
            | "FAILED_PRECONDITION"
            | "ALREADY_EXISTS"
            | "UNIMPLEMENTED"
            | "CANCELLED"
    )
}

/// Transport-level codes that do not count toward poll retries
/// (`client._TRANSIENT_GRPC_STATUS_CODES`).
pub fn transient(status: &str) -> bool {
    matches!(status, "UNAVAILABLE" | "DEADLINE_EXCEEDED")
}

/// Codes a submission retries with the same envelope. `DATA_LOSS` is an
/// acknowledgement that did not decode (`submit::acknowledgement`).
pub fn retry_submission(code: Code) -> bool {
    matches!(
        code,
        Code::Unavailable
            | Code::DeadlineExceeded
            | Code::Aborted
            | Code::ResourceExhausted
            | Code::DataLoss
    )
}

pub fn code_name(code: Code) -> &'static str {
    match code {
        Code::Ok => "OK",
        Code::Cancelled => "CANCELLED",
        Code::Unknown => "UNKNOWN",
        Code::InvalidArgument => "INVALID_ARGUMENT",
        Code::DeadlineExceeded => "DEADLINE_EXCEEDED",
        Code::NotFound => "NOT_FOUND",
        Code::AlreadyExists => "ALREADY_EXISTS",
        Code::PermissionDenied => "PERMISSION_DENIED",
        Code::ResourceExhausted => "RESOURCE_EXHAUSTED",
        Code::FailedPrecondition => "FAILED_PRECONDITION",
        Code::Aborted => "ABORTED",
        Code::OutOfRange => "OUT_OF_RANGE",
        Code::Unimplemented => "UNIMPLEMENTED",
        Code::Internal => "INTERNAL",
        Code::Unavailable => "UNAVAILABLE",
        Code::DataLoss => "DATA_LOSS",
        Code::Unauthenticated => "UNAUTHENTICATED",
    }
}

fn base_message(code: Code) -> Option<&'static str> {
    Some(match code {
        Code::Unavailable => "Server is unavailable. Check your network connection and endpoint.",
        Code::DeadlineExceeded => "Request timed out. The server may be overloaded.",
        Code::Unauthenticated => "Authentication failed. Check your API key.",
        Code::PermissionDenied => "Permission denied. You may not have access to this resource.",
        Code::NotFound => "Resource not found.",
        Code::AlreadyExists => "Resource already exists.",
        Code::ResourceExhausted => "Server capacity exceeded. Try again later.",
        Code::FailedPrecondition => "Operation failed due to invalid state.",
        Code::Aborted => "Operation was aborted.",
        Code::Internal => "Internal server error.",
        Code::Unknown => "An unknown error occurred.",
        Code::InvalidArgument => "Invalid request parameters.",
        Code::Cancelled => "Request was cancelled.",
        _ => return None,
    })
}
