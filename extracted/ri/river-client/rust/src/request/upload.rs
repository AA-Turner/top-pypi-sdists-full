//! Uploading a request body's chunks to an upload session.
//!
//! Python opens the session (`CreateUpload`, which decides the chunk size and
//! count and the server's parallelism ceiling) and sends the thin
//! `ForwardBackward` that names it afterwards; this module streams the body
//! into its chunks and sends them, as `Session._maybe_upload_request` does:
//! each chunk is one `UploadChunk` call with up to `retries` attempts, a
//! `timeout` each and a growing pause between them, and an `UNIMPLEMENTED`
//! answer is not retried. Chunks go out on `parallelism` connections with
//! two calls on each, so one chunk's transfer overlaps the last one's
//! server-side write.
//!
//! The connections belong to the `Uploader` and outlive one request, so
//! later uploads skip connection setup and TCP slow start. Chunks are built
//! in order while earlier ones are in flight; `chunk_budget` caps the chunk
//! buffers alive across every upload at once.

use std::sync::Arc;
use std::sync::Mutex;
use std::time::Duration;

use bytes::{BufMut, Bytes, BytesMut};
use futures::StreamExt;
use tokio::sync::{Semaphore, mpsc};
use tonic::codec::{Codec, CompressionEncoding, DecodeBuf, Decoder, EncodeBuf, Encoder};
use tonic::metadata::{AsciiMetadataKey, AsciiMetadataValue};
use tonic::transport::{Channel, ClientTlsConfig, Endpoint as TonicEndpoint};
use tonic::{Code, Status};

use super::Error;
use super::body::{Body, put_varint};

const UPLOAD_CHUNK_PATH: &str = "/river.api.v1.RiverService/UploadChunk";

/// Where uploads go and how they authenticate.
#[derive(Clone, Debug)]
pub struct Endpoint {
    pub host: String,
    pub port: u16,
    pub tls: bool,
    pub gzip: bool,
}

/// One upload session's shape, as Python computed it.
#[derive(Clone, Debug)]
pub struct Plan {
    /// The body's size the session was opened for.
    pub total_size: usize,
    pub upload_id: String,
    pub chunk_bytes: usize,
    pub chunk_count: usize,
    pub parallelism: usize,
    pub retries: usize,
    pub timeout: Duration,
    pub metadata: Vec<(String, String)>,
}

/// Sends pre-encoded messages; reads responses' bytes.
#[derive(Default, Clone, Copy)]
struct RawCodec;
struct RawEncoder;
struct RawDecoder;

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
        use bytes::Buf;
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

/// gRPC's name for a status code, as Python's `grpc.StatusCode` spells it.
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

/// The `UploadChunkRequest` fields before `data`'s bytes.
fn chunk_prefix(upload_id: &str, index: usize, len: usize) -> Vec<u8> {
    let mut prefix = Vec::with_capacity(upload_id.len() + 24);
    if !upload_id.is_empty() {
        prefix.push((1 << 3) | 2);
        put_varint(&mut prefix, upload_id.len() as u64);
        prefix.extend_from_slice(upload_id.as_bytes());
    }
    if index != 0 {
        prefix.push(2 << 3);
        put_varint(&mut prefix, index as u64);
    }
    if len != 0 {
        prefix.push((3 << 3) | 2);
        put_varint(&mut prefix, len as u64);
    }
    prefix
}

pub struct Uploader {
    endpoint: Endpoint,
    channels: Mutex<Vec<Channel>>,
    /// Bytes of chunk buffers that may be alive at once, across uploads.
    chunk_budget: Arc<Semaphore>,
    budget_bytes: usize,
    /// Datums encoded ahead of the one an upload is sending.
    pub window: usize,
    /// Blocking threads encoding datums at once, across uploads.
    pub threads: Arc<Semaphore>,
    /// Pause before the second attempt; it grows by this much per attempt.
    pub retry_pause: Duration,
}

impl Uploader {
    pub fn new(endpoint: Endpoint, threads: usize, window: usize, budget_bytes: usize) -> Self {
        Uploader {
            endpoint,
            channels: Mutex::new(Vec::new()),
            chunk_budget: Arc::new(Semaphore::new(budget_bytes.min(Semaphore::MAX_PERMITS))),
            budget_bytes,
            window,
            threads: Arc::new(Semaphore::new(threads.max(1))),
            retry_pause: Duration::from_secs(2),
        }
    }

    fn channel(&self, index: usize) -> Result<Channel, Error> {
        let mut channels = self.channels.lock().unwrap();
        while channels.len() <= index {
            let scheme = if self.endpoint.tls { "https" } else { "http" };
            let mut builder = TonicEndpoint::from_shared(format!(
                "{scheme}://{}:{}",
                self.endpoint.host, self.endpoint.port
            ))
            .map_err(|error| Error::Invalid(format!("invalid River endpoint: {error}")))?
            .tcp_nodelay(true)
            .connect_timeout(Duration::from_secs(30))
            // Large chunks: let a stream use the connection's whole window.
            .initial_stream_window_size(Some(16 << 20))
            .initial_connection_window_size(Some(64 << 20));
            if self.endpoint.tls {
                builder = builder
                    .tls_config(
                        ClientTlsConfig::new()
                            .with_native_roots()
                            .domain_name(self.endpoint.host.clone()),
                    )
                    .map_err(|error| Error::Invalid(format!("TLS setup failed: {error}")))?;
            }
            channels.push(builder.connect_lazy());
        }
        Ok(channels[index].clone())
    }

    async fn send_chunk(
        &self,
        plan: &Plan,
        channel: Channel,
        index: usize,
        message: Bytes,
    ) -> Result<(), Error> {
        let mut attempt = 0;
        loop {
            let mut grpc = tonic::client::Grpc::new(channel.clone())
                .max_decoding_message_size(usize::MAX)
                .max_encoding_message_size(usize::MAX);
            if self.endpoint.gzip {
                grpc = grpc.send_compressed(CompressionEncoding::Gzip);
            }
            let mut request = tonic::Request::new(message.clone());
            for (key, value) in &plan.metadata {
                if let (Ok(key), Ok(value)) = (
                    AsciiMetadataKey::from_bytes(key.as_bytes()),
                    AsciiMetadataValue::try_from(value.as_str()),
                ) {
                    request.metadata_mut().insert(key, value);
                }
            }
            request.set_timeout(plan.timeout);
            let result = async {
                grpc.ready()
                    .await
                    .map_err(|error| Status::unavailable(error.to_string()))?;
                grpc.unary(
                    request,
                    http::uri::PathAndQuery::from_static(UPLOAD_CHUNK_PATH),
                    RawCodec,
                )
                .await
            };
            let status = match tokio::time::timeout(plan.timeout, result).await {
                Ok(Ok(_)) => return Ok(()),
                Ok(Err(status)) => status,
                Err(_) => Status::deadline_exceeded("Deadline Exceeded"),
            };
            attempt += 1;
            if status.code() == Code::Unimplemented || attempt >= plan.retries {
                return Err(Error::Connection {
                    code: code_name(status.code()),
                    details: status.message().to_owned(),
                    context: format!("Uploading chunk {index}"),
                });
            }
            let pause = (self.retry_pause * attempt as u32).min(self.retry_pause * 4);
            tokio::time::sleep(pause).await;
        }
    }

    /// Streams `body` into `plan`'s chunks and sends every one; returns once
    /// each is acknowledged, or with the first chunk that fails for good.
    pub async fn upload(self: Arc<Self>, body: Arc<Body>, plan: Plan) -> Result<(), Error> {
        let size = body.size();
        if size != plan.total_size {
            return Err(Error::Build(format!(
                "request body is {size} bytes; the upload session expects {}",
                plan.total_size
            )));
        }
        if plan.chunk_count == 0
            || plan.chunk_bytes == 0
            || size.div_ceil(plan.chunk_bytes) != plan.chunk_count
        {
            return Err(Error::Invalid(format!(
                "{} chunks of {} bytes do not cover a {size}-byte body",
                plan.chunk_count, plan.chunk_bytes
            )));
        }
        if plan.chunk_bytes > self.budget_bytes {
            return Err(Error::Invalid(
                "chunk larger than the upload memory budget".into(),
            ));
        }
        let plan = Arc::new(plan);
        let parallelism = plan.parallelism.clamp(1, plan.chunk_count);
        let channels = (0..parallelism)
            .map(|index| self.channel(index))
            .collect::<Result<Vec<_>, _>>()?;
        let senders = (2 * parallelism).min(plan.chunk_count);
        let (queue, receiver) =
            mpsc::channel::<(usize, Bytes, tokio::sync::OwnedSemaphorePermit)>(senders);
        let receiver = Arc::new(tokio::sync::Mutex::new(receiver));
        let mut workers = tokio::task::JoinSet::new();
        for _ in 0..senders {
            let receiver = receiver.clone();
            let this = self.clone();
            let plan = plan.clone();
            let channels = channels.clone();
            workers.spawn(async move {
                loop {
                    let next = receiver.lock().await.recv().await;
                    let Some((index, message, permit)) = next else {
                        return Ok(());
                    };
                    let channel = channels[index % channels.len()].clone();
                    let sent = this.send_chunk(&plan, channel, index, message).await;
                    drop(permit);
                    if sent.is_err() {
                        // Stop the producer and the other senders.
                        receiver.lock().await.close();
                    }
                    sent?;
                }
            });
        }

        let producer = {
            let this = self.clone();
            let plan = plan.clone();
            async move {
                let mut parts = std::pin::pin!(body.parts(this.window, this.threads.clone()));
                let mut index = 0usize;
                let mut remaining = size;
                // The chunk being filled: its message, data length, data
                // bytes so far, and its share of the memory budget.
                let mut current: Option<(
                    BytesMut,
                    usize,
                    usize,
                    tokio::sync::OwnedSemaphorePermit,
                )> = None;
                while let Some(part) = parts.next().await {
                    let mut part = part?;
                    while !part.is_empty() {
                        if current.is_none() {
                            let len = plan.chunk_bytes.min(remaining);
                            let permit = this
                                .chunk_budget
                                .clone()
                                .acquire_many_owned(len as u32)
                                .await
                                .expect("never closed");
                            let prefix = chunk_prefix(&plan.upload_id, index, len);
                            let mut buffer = BytesMut::with_capacity(prefix.len() + len);
                            buffer.put_slice(&prefix);
                            current = Some((buffer, len, 0, permit));
                        }
                        let (buffer, len, filled, _) = current.as_mut().unwrap();
                        let take = (*len - *filled).min(part.len());
                        buffer.put_slice(&part.split_to(take));
                        *filled += take;
                        if *filled == *len {
                            let (buffer, len, _, permit) = current.take().unwrap();
                            remaining -= len;
                            if queue.send((index, buffer.freeze(), permit)).await.is_err() {
                                // A sender failed and closed the queue; its
                                // error is the result.
                                return Ok(());
                            }
                            index += 1;
                        }
                    }
                }
                if current.is_some() || remaining != 0 || index != plan.chunk_count {
                    return Err(Error::Build("request body ended before its size".into()));
                }
                Ok::<(), Error>(())
            }
        };
        let produced = producer.await;
        // Senders finish the queue, or stop at the first failure.
        let mut sent = Ok(());
        while let Some(joined) = workers.join_next().await {
            let result = joined
                .map_err(|error| Error::Build(format!("upload task failed: {error}")))
                .and_then(|result| result);
            if let (Ok(()), Err(error)) = (&sent, result) {
                sent = Err(error);
                workers.abort_all();
            }
        }
        // A sender's failure explains a producer that stopped early.
        sent?;
        produced
    }
}
