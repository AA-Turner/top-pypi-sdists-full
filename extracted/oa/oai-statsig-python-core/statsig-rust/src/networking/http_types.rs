use crate::StatsigErr;
use crate::networking::proxy_config::ProxyConfig;
use crate::sdk_diagnostics::marker::KeyType;
use crate::specs_response::proto_compression::ProtobufBody;
use async_trait::async_trait;
use chrono::Utc;
use serde::de::DeserializeOwned;
use std::io::Cursor;
use std::{
    collections::HashMap,
    sync::{Arc, atomic::AtomicBool},
};

pub(crate) const ACCEPT_NO_UPDATE_204: &str = "accept_no_update_204";

#[derive(Clone)]
pub struct RequestArgs {
    pub url: String,
    pub body: Option<Vec<u8>>,
    pub retries: u32, // 1 initial + N 'retries'
    pub headers: Option<HashMap<String, String>>,
    pub query_params: Option<HashMap<String, String>>,
    pub id_list_file_id: Option<String>, // for logging
    pub deltas_enabled: bool,
    pub accept_gzip_response: bool,
    pub timeout_ms: u64,
    pub is_shutdown: Option<Arc<AtomicBool>>,
    pub diagnostics_key: Option<KeyType>,
    pub proxy_config: Option<ProxyConfig>,
    pub ca_cert_pem: Option<Vec<u8>>,
    pub disable_file_streaming: Option<bool>,
    /// Whether this request may reuse a connection. The provider decides which client to use.
    pub log_event_connection_reuse: bool,
}

impl Default for RequestArgs {
    fn default() -> Self {
        Self::new()
    }
}

impl RequestArgs {
    pub(crate) fn timeout(&self) -> std::time::Duration {
        if self.timeout_ms == 0 {
            std::time::Duration::from_secs(10)
        } else {
            std::time::Duration::from_millis(self.timeout_ms)
        }
    }

    #[must_use]
    pub fn new() -> Self {
        RequestArgs {
            url: String::new(),
            body: None,
            retries: 0,
            headers: None,
            query_params: None,
            id_list_file_id: None,
            deltas_enabled: false,
            accept_gzip_response: false,
            timeout_ms: 0,
            is_shutdown: None,
            diagnostics_key: None,
            proxy_config: None,
            ca_cert_pem: None,
            disable_file_streaming: None,
            log_event_connection_reuse: false,
        }
    }

    pub(crate) fn accepts_no_update_204(&self) -> bool {
        self.query_params
            .as_ref()
            .and_then(|params| params.get(ACCEPT_NO_UPDATE_204))
            .is_some_and(|value| value == "true")
    }

    // SFP caches negotiated polls and direct deltas by raw query. Keep sinceTime first, as on SFP's own polls.
    pub(crate) fn ordered_poll_params(&self) -> Option<Vec<(&String, &String)>> {
        let params = self.query_params.as_ref()?;
        let direct_delta = self.deltas_enabled && !params.contains_key("accept_deltas");
        if !self.accepts_no_update_204() && !direct_delta {
            return None;
        }
        let mut params: Vec<_> = params.iter().collect();
        params.sort_unstable_by_key(|(key, _)| (key.as_str() != "sinceTime", *key));
        Some(params)
    }

    pub fn get_fully_qualified_url(&self) -> String {
        let mut url = self.url.clone();
        let params = self
            .ordered_poll_params()
            .unwrap_or_else(|| self.query_params.iter().flatten().collect());
        let mut separator = '?';
        for (key, value) in params {
            url.push(separator);
            url.push_str(key);
            url.push('=');
            url.push_str(value);
            separator = '&';
        }
        url
    }

    pub fn populate_headers(&mut self, extra_headers: HashMap<String, String>) {
        let mut headers = extra_headers;

        headers.insert(
            "STATSIG-CLIENT-TIME".into(),
            Utc::now().timestamp_millis().to_string(),
        );

        if let Some(my_headers) = &mut self.headers {
            my_headers.extend(headers);
        } else {
            self.headers = Some(headers);
        }
    }
}

pub struct Response {
    pub status_code: Option<u16>,
    pub data: Option<ResponseData>,
    pub error: Option<String>,
}

pub enum ResponseLimitOutcome {
    Response(Response),
    SizeLimitExceeded(Response),
    Unsupported(Response),
}

impl ResponseLimitOutcome {
    pub(crate) fn into_parts(self) -> (Response, bool, bool) {
        match self {
            Self::Response(response) => (response, false, false),
            Self::SizeLimitExceeded(response) => (response, true, false),
            Self::Unsupported(response) => (response, false, true),
        }
    }
}

#[derive(PartialEq, Clone)]
pub enum HttpMethod {
    GET,
    POST,
}

/// The transport requirements for one network attempt.
#[derive(Clone, Copy)]
pub(crate) struct NetworkRequest<'a> {
    pub method: &'a HttpMethod,
    pub args: &'a RequestArgs,
    pub prefer_http2: bool,
    pub max_response_bytes: Option<u64>,
    pub disable_redirects: bool,
}

#[cfg(not(feature = "custom_network_provider"))]
impl<'a> NetworkRequest<'a> {
    pub fn new(method: &'a HttpMethod, args: &'a RequestArgs) -> Self {
        Self {
            method,
            args,
            prefer_http2: false,
            max_response_bytes: None,
            disable_redirects: false,
        }
    }

    pub fn redirects_disabled(self) -> bool {
        self.disable_redirects || self.max_response_bytes.is_some()
    }
}

#[async_trait]
pub trait NetworkProvider: Sync + Send {
    async fn send(&self, method: &HttpMethod, args: &RequestArgs) -> Response;

    /// Return true only if every send method returns the response to the requested URL
    /// without following redirects. This lets a caller observing retry headers trust
    /// their source even when the provider cannot expose the final URL.
    fn does_not_follow_redirects(&self) -> bool {
        false
    }

    /// Prefers HTTP/2 while allowing the provider's existing HTTP/1 transport.
    /// Fallback must preserve response limits and redirect policy, and must not replay a
    /// potentially delivered request just because HTTP/2 failed.
    #[doc(hidden)]
    async fn send_http2_preferred(
        &self,
        method: &HttpMethod,
        args: &RequestArgs,
        max_response_bytes: Option<u64>,
        disable_redirects: bool,
    ) -> ResponseLimitOutcome {
        match (max_response_bytes, disable_redirects) {
            (Some(limit), _) => self.send_with_response_limit(method, args, limit).await,
            (None, true) => {
                ResponseLimitOutcome::Response(self.send_without_redirects(method, args).await)
            }
            (None, false) => ResponseLimitOutcome::Response(self.send(method, args).await),
        }
    }

    /// Sends a request without following redirects. Providers that cannot enforce this
    /// must return an error without sending; delegating to `send` could leak credentials.
    async fn send_without_redirects(&self, _method: &HttpMethod, _args: &RequestArgs) -> Response {
        Response {
            status_code: None,
            data: None,
            error: Some("NetworkProvider does not support requests without redirects".to_string()),
        }
    }

    /// Whether redirect-free requests preserve the wire body and response headers,
    /// including content encoding and repeated header values.
    fn supports_wire_responses_without_redirects(&self) -> bool {
        false
    }

    /// Return true if the provider disables redirects and preserves headers, including
    /// repeated values. After decoding, drop the stale Content-Length and report only
    /// encodings still applied to the body.
    fn supports_response_headers_without_redirects(&self) -> bool {
        self.supports_wire_responses_without_redirects()
    }

    /// For ID-list membership, return a byte-backed response (`ResponseData::from_bytes`
    /// or `from_shared_bytes_with_headers`) before the request deadline.
    async fn send_with_response_limit(
        &self,
        _method: &HttpMethod,
        _args: &RequestArgs,
        _max_response_bytes: u64,
    ) -> ResponseLimitOutcome {
        // Blob downloads require provider-level size and redirect enforcement.
        // Falling back to send() would silently bypass both protections.
        ResponseLimitOutcome::Unsupported(Response {
            status_code: None,
            data: None,
            error: Some("NetworkProvider does not support response-limited requests".to_string()),
        })
    }
}

pub trait ResponseDataStream:
    std::io::Read + std::io::Seek + std::fmt::Debug + Send + Sync
{
}

impl<T: std::io::Read + std::io::Seek + std::fmt::Debug + Send + Sync> ResponseDataStream for T {}

#[cfg(not(feature = "custom_network_provider"))]
struct BufferedSnapshot {
    cursor: Cursor<Vec<u8>>,
    digest: Option<[u8; 32]>,
    _reservation: tokio::sync::SemaphorePermit<'static>,
}

#[cfg(not(feature = "custom_network_provider"))]
struct SpilledSnapshot {
    file: std::fs::File,
    length: usize,
    digest: Option<[u8; 32]>,
}

#[cfg(not(feature = "custom_network_provider"))]
fn read_snapshot_file(file: &mut std::fs::File, length: usize) -> std::io::Result<Vec<u8>> {
    use std::io::{Read, Seek};
    file.rewind()?;
    let mut bytes = Vec::new();
    bytes.try_reserve_exact(length)?;
    file.take(length as u64).read_to_end(&mut bytes)?;
    if bytes.len() != length {
        return Err(std::io::ErrorKind::UnexpectedEof.into());
    }
    Ok(bytes)
}

enum ResponseBody {
    Stream(Box<dyn ResponseDataStream>),
    #[cfg(not(feature = "custom_network_provider"))]
    BufferedSnapshot(Box<BufferedSnapshot>),
    #[cfg(not(feature = "custom_network_provider"))]
    SpilledSnapshot(Box<SpilledSnapshot>),
}

pub struct ResponseData {
    stream: ResponseBody,
    is_buffered: bool,
    pub(crate) confirmed_no_update: bool,
    headers: Option<HashMap<String, String>>,
    repeated_headers: Vec<(String, String)>,
    shared_bytes: Option<Arc<[u8]>>,
    pub(crate) dcs_protobuf: Option<ProtobufBody>,
    prepared_protobuf_stream: Option<Arc<Vec<u8>>>,
    // The parser keeps the original stream for normal response semantics but
    // may attach a hydrated compressed copy for durable datastore writes.
    data_store_protobuf_bytes: Option<Vec<u8>>,
}

const TAG: &str = "ResponseData";

impl ResponseData {
    pub fn from_bytes(bytes: Vec<u8>) -> Self {
        Self::from_bytes_with_headers(bytes, None)
    }

    pub fn from_bytes_with_headers(
        bytes: Vec<u8>,
        headers: Option<HashMap<String, String>>,
    ) -> Self {
        Self::from_body(
            ResponseBody::Stream(Box::new(Cursor::new(bytes))),
            headers,
            true,
        )
    }

    #[cfg(not(feature = "custom_network_provider"))]
    pub(super) fn buffered_snapshot(
        bytes: Vec<u8>,
        digest: [u8; 32],
        reservation: tokio::sync::SemaphorePermit<'static>,
    ) -> Self {
        let body = ResponseBody::BufferedSnapshot(Box::new(BufferedSnapshot {
            cursor: Cursor::new(bytes),
            digest: Some(digest),
            _reservation: reservation,
        }));
        Self::from_body(body, None, true)
    }

    #[cfg(not(feature = "custom_network_provider"))]
    pub(super) fn spilled_snapshot(file: std::fs::File, length: usize, digest: [u8; 32]) -> Self {
        let body = ResponseBody::SpilledSnapshot(Box::new(SpilledSnapshot {
            file,
            length,
            digest: Some(digest),
        }));
        Self::from_body(body, None, false)
    }

    #[cfg(not(feature = "custom_network_provider"))]
    pub(crate) fn take_verified_snapshot(
        &mut self,
        check_digest: impl FnOnce([u8; 32]) -> std::io::Result<()>,
    ) -> Option<std::io::Result<Vec<u8>>> {
        match &mut self.stream {
            ResponseBody::Stream(_) => None,
            ResponseBody::BufferedSnapshot(snapshot) => {
                let checked = check_digest(snapshot.digest.take()?);
                Some(checked.map(|()| std::mem::take(&mut snapshot.cursor).into_inner()))
            }
            ResponseBody::SpilledSnapshot(snapshot) => {
                let checked = check_digest(snapshot.digest.take()?);
                Some(checked.and_then(|()| read_snapshot_file(&mut snapshot.file, snapshot.length)))
            }
        }
    }

    pub fn from_shared_bytes_with_headers(
        bytes: Arc<[u8]>,
        headers: Option<HashMap<String, String>>,
    ) -> Self {
        let stream = ResponseBody::Stream(Box::new(Cursor::new(Arc::clone(&bytes))));
        Self {
            shared_bytes: Some(bytes),
            ..Self::from_body(stream, headers, true)
        }
    }

    pub fn from_stream(stream: Box<dyn ResponseDataStream>) -> Self {
        Self::from_stream_with_headers(stream, None)
    }

    pub fn from_stream_with_headers(
        stream: Box<dyn ResponseDataStream>,
        headers: Option<HashMap<String, String>>,
    ) -> Self {
        Self::from_body(ResponseBody::Stream(stream), headers, false)
    }

    fn from_body(
        stream: ResponseBody,
        headers: Option<HashMap<String, String>>,
        is_buffered: bool,
    ) -> Self {
        Self {
            stream,
            is_buffered,
            confirmed_no_update: false,
            headers,
            repeated_headers: Vec::new(),
            shared_bytes: None,
            dcs_protobuf: None,
            prepared_protobuf_stream: None,
            data_store_protobuf_bytes: None,
        }
    }

    pub fn get_stream_ref(&self) -> &dyn ResponseDataStream {
        match &self.stream {
            ResponseBody::Stream(stream) => stream.as_ref(),
            #[cfg(not(feature = "custom_network_provider"))]
            ResponseBody::BufferedSnapshot(snapshot) => &snapshot.cursor,
            #[cfg(not(feature = "custom_network_provider"))]
            ResponseBody::SpilledSnapshot(snapshot) => &snapshot.file,
        }
    }

    pub fn get_stream_mut(&mut self) -> &mut dyn ResponseDataStream {
        match &mut self.stream {
            ResponseBody::Stream(stream) => stream.as_mut(),
            #[cfg(not(feature = "custom_network_provider"))]
            ResponseBody::BufferedSnapshot(snapshot) => &mut snapshot.cursor,
            #[cfg(not(feature = "custom_network_provider"))]
            ResponseBody::SpilledSnapshot(snapshot) => &mut snapshot.file,
        }
    }

    /// Only byte-backed responses can be read synchronously without doing I/O.
    pub(crate) fn buffered_stream(&mut self) -> Option<&mut dyn ResponseDataStream> {
        self.is_buffered.then(|| self.get_stream_mut())
    }

    pub(crate) fn shared_bytes(&self) -> Option<&[u8]> {
        self.shared_bytes.as_deref()
    }

    /// Append a response header, preserving repeated values for protocol validation.
    pub fn append_header(&mut self, name: String, value: String) {
        use std::collections::hash_map::Entry;
        match self.headers.get_or_insert_with(HashMap::new).entry(name) {
            Entry::Vacant(entry) => {
                entry.insert(value);
            }
            Entry::Occupied(mut entry) => {
                let previous = entry.insert(value);
                self.repeated_headers.push((entry.key().clone(), previous));
            }
        }
    }

    pub(crate) fn header_values<'a>(&'a self, key: &'a str) -> impl Iterator<Item = &'a str> {
        self.headers
            .iter()
            .flatten()
            .chain(
                self.repeated_headers
                    .iter()
                    .map(|(name, value)| (name, value)),
            )
            .filter(move |(name, _)| name.eq_ignore_ascii_case(key))
            .map(|(_, value)| value.as_str())
    }

    pub fn get_header_ref(&self, key: &str) -> Option<&String> {
        self.headers.as_ref().and_then(|h| h.get(key))
    }

    pub(crate) fn get_header_ignore_ascii_case(&self, key: &str) -> Option<&String> {
        let headers = self.headers.as_ref()?;
        headers.get(key).or_else(|| {
            headers
                .iter()
                .find(|(name, _)| name.eq_ignore_ascii_case(key))
                .map(|(_, value)| value)
        })
    }

    pub(crate) fn set_scoped_expected_checksum(&mut self, checksum: &str) {
        self.headers.get_or_insert_with(HashMap::new).insert(
            "x-statsig-scoped-expected-checksum".to_string(),
            checksum.to_string(),
        );
    }

    pub(crate) fn scoped_expected_checksum(&self) -> Option<&str> {
        self.get_header_ref("x-statsig-scoped-expected-checksum")
            .map(String::as_str)
    }

    pub(crate) fn set_scoped_expected_lcut(&mut self, lcut: u64) {
        self.headers.get_or_insert_with(HashMap::new).insert(
            "x-statsig-scoped-expected-lcut".to_string(),
            lcut.to_string(),
        );
    }

    pub(crate) fn scoped_expected_lcut(&self) -> Option<u64> {
        self.get_header_ref("x-statsig-scoped-expected-lcut")
            .and_then(|lcut| lcut.parse().ok())
    }

    pub(crate) fn replace_bytes(&mut self, bytes: Vec<u8>) {
        self.stream = ResponseBody::Stream(Box::new(Cursor::new(bytes)));
        self.is_buffered = true;
        self.confirmed_no_update = false;
        self.shared_bytes = None;
        self.prepared_protobuf_stream = None;
        self.dcs_protobuf = None;
        self.data_store_protobuf_bytes = None;
    }

    pub(crate) fn set_prepared_protobuf_stream(&mut self, bytes: Vec<u8>) {
        self.prepared_protobuf_stream = Some(Arc::new(bytes));
    }

    pub(crate) fn get_prepared_protobuf_stream(&self) -> Option<Arc<Vec<u8>>> {
        self.prepared_protobuf_stream.clone()
    }

    pub(crate) fn set_data_store_protobuf_bytes(&mut self, bytes: Vec<u8>) {
        self.data_store_protobuf_bytes = Some(bytes);
    }

    pub(crate) fn take_data_store_protobuf_bytes(&mut self) -> Option<Vec<u8>> {
        self.data_store_protobuf_bytes.take()
    }

    pub fn deserialize_into<T: DeserializeOwned>(&mut self) -> Result<T, StatsigErr> {
        self.rewind()?;

        let result = match &self.shared_bytes {
            Some(bytes) => serde_json::from_slice(bytes.as_ref()),
            None => serde_json::from_reader(self.get_stream_mut()),
        }
        .map_err(|e| {
            if e.is_io() {
                StatsigErr::SerializationError(e.to_string())
            } else {
                StatsigErr::JsonParseError(TAG.to_string(), e.to_string())
            }
        })?;

        Ok(result)
    }

    pub fn deserialize_in_place<T: DeserializeOwned>(
        &mut self,
        place: &mut T,
    ) -> Result<(), StatsigErr> {
        self.rewind()?;

        let result = match &self.shared_bytes {
            Some(bytes) => {
                let mut deserializer = serde_json::Deserializer::from_slice(bytes.as_ref());
                T::deserialize_in_place(&mut deserializer, place)
            }
            None => {
                let mut deserializer = serde_json::Deserializer::from_reader(self.get_stream_mut());
                T::deserialize_in_place(&mut deserializer, place)
            }
        };

        result.map_err(|e| {
            if e.is_io() {
                StatsigErr::SerializationError(e.to_string())
            } else {
                StatsigErr::JsonParseError(TAG.to_string(), e.to_string())
            }
        })
    }

    pub fn read_to_string(&mut self) -> Result<String, StatsigErr> {
        let buf = self.read_to_bytes()?;

        String::from_utf8(buf)
            .map_err(|e| StatsigErr::JsonParseError(TAG.to_string(), e.to_string()))
    }

    pub fn read_to_bytes(&mut self) -> Result<Vec<u8>, StatsigErr> {
        self.rewind()?;

        let mut buf = Vec::new();

        self.get_stream_mut()
            .read_to_end(&mut buf)
            .map_err(|e| StatsigErr::SerializationError(e.to_string()))?;

        Ok(buf)
    }

    pub(crate) fn rewind(&mut self) -> Result<(), StatsigErr> {
        self.get_stream_mut()
            .rewind()
            .map_err(|e| StatsigErr::SerializationError(e.to_string()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};

    struct SendOnlyProvider {
        send_calls: AtomicUsize,
    }

    #[test]
    fn shared_bytes_support_repeated_slice_deserialization_and_stream_reads() {
        let bytes: Arc<[u8]> = Arc::from(br#"{"value":"shared"}"#.as_slice());
        let mut response = ResponseData::from_shared_bytes_with_headers(
            Arc::clone(&bytes),
            Some(HashMap::from([("format".to_string(), "json".to_string())])),
        );

        assert!(Arc::ptr_eq(
            response.shared_bytes.as_ref().expect("shared bytes"),
            &bytes
        ));
        assert_eq!(response.get_header_ref("format"), Some(&"json".to_string()));
        assert_eq!(
            response
                .deserialize_into::<serde_json::Value>()
                .expect("shared JSON should deserialize"),
            serde_json::json!({ "value": "shared" })
        );

        let mut value = serde_json::Value::Null;
        response
            .deserialize_in_place(&mut value)
            .expect("shared JSON should deserialize in place");
        assert_eq!(value, serde_json::json!({ "value": "shared" }));
        assert_eq!(
            response.read_to_bytes().expect("stream should rewind"),
            &*bytes
        );
    }

    #[test]
    fn shared_bytes_can_retry_after_failed_deserialization() {
        let mut response =
            ResponseData::from_shared_bytes_with_headers(Arc::from(b"false".as_slice()), None);

        assert!(response.deserialize_into::<String>().is_err());
        assert!(!response.deserialize_into::<bool>().expect("boolean JSON"));
    }

    #[test]
    fn replacing_shared_bytes_deserializes_the_replacement() {
        let mut response = ResponseData::from_shared_bytes_with_headers(
            Arc::from(br#"{"value":"original"}"#.as_slice()),
            None,
        );
        response.set_scoped_expected_checksum("expected");
        response.set_scoped_expected_lcut(123);
        response.replace_bytes(br#"{"value":"hydrated"}"#.to_vec());

        assert_eq!(
            response
                .deserialize_into::<serde_json::Value>()
                .expect("replacement JSON should deserialize"),
            serde_json::json!({ "value": "hydrated" })
        );
        let mut value = serde_json::Value::Null;
        response
            .deserialize_in_place(&mut value)
            .expect("replacement JSON should deserialize in place");
        assert_eq!(value, serde_json::json!({ "value": "hydrated" }));
        assert_eq!(response.scoped_expected_checksum(), Some("expected"));
        assert_eq!(response.scoped_expected_lcut(), Some(123));
    }

    #[async_trait]
    impl NetworkProvider for SendOnlyProvider {
        async fn send(&self, _method: &HttpMethod, _args: &RequestArgs) -> Response {
            self.send_calls.fetch_add(1, Ordering::SeqCst);
            Response {
                status_code: Some(200),
                data: Some(ResponseData::from_bytes(b"unbounded".to_vec())),
                error: None,
            }
        }
    }

    #[tokio::test]
    async fn default_requests_without_redirects_fail_closed_without_sending() {
        let provider = SendOnlyProvider {
            send_calls: AtomicUsize::new(0),
        };
        let response = provider
            .send_without_redirects(&HttpMethod::GET, &RequestArgs::new())
            .await;

        assert_eq!(provider.send_calls.load(Ordering::SeqCst), 0);
        assert!(response.status_code.is_none());
        assert!(response.data.is_none());
        assert_eq!(
            response.error.as_deref(),
            Some("NetworkProvider does not support requests without redirects")
        );
    }

    #[tokio::test]
    async fn default_response_limited_requests_fail_closed_without_sending() {
        let provider = SendOnlyProvider {
            send_calls: AtomicUsize::new(0),
        };

        let response = match provider
            .send_with_response_limit(&HttpMethod::GET, &RequestArgs::new(), 1)
            .await
        {
            ResponseLimitOutcome::Unsupported(response) => response,
            ResponseLimitOutcome::Response(_) | ResponseLimitOutcome::SizeLimitExceeded(_) => {
                panic!("send-only providers must not fall back to unbounded requests")
            }
        };

        assert_eq!(provider.send_calls.load(Ordering::SeqCst), 0);
        assert!(response.data.is_none());
        assert_eq!(
            response.error.as_deref(),
            Some("NetworkProvider does not support response-limited requests")
        );
    }
}
