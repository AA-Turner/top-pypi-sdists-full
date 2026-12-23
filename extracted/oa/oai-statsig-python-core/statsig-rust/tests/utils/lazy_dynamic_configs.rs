use prost::Message;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use statsig_rust::{
    StatsigOptions, networking::ResponseData, specs_response::statsig_config_specs as pb,
};
use std::{collections::HashMap, io::Write, sync::Arc, time::Duration};
use tokio::{
    io::{AsyncBufReadExt, AsyncWriteExt, BufReader},
    net::TcpListener,
    sync::oneshot,
    task::JoinHandle,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

pub const SDK_KEY: &str = "secret-lazy-dynamic-config-tests";
pub const CONFIG_NAME: &str = "lazy_config";

#[derive(Clone)]
pub struct Blob {
    pub body: Vec<u8>,
    pub sha: String,
    pub path: String,
}

impl Blob {
    pub fn new(value: Value) -> Self {
        let body = serde_json::to_vec(&value).unwrap();
        let sha = Sha256::digest(&body)
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        Self {
            body,
            path: format!("/v1/dynamic_config_value/{sha}"),
            sha,
        }
    }

    pub fn config(&self, mode: Option<&str>, version: u64) -> Value {
        let mut config = json!({
            "type": "dynamic_config", "entity": "dynamic_config", "salt": "salt", "enabled": true,
            "defaultValue": {"value": self.path},
            "remoteConfigMetadata": {"sha256": self.sha, "byteLength": self.body.len(), "contentType": "application/json", "compression": "none"},
            "rules": [], "idType": "userID", "version": version,
            "checksum": version.to_string()
        });
        if let Some(mode) = mode {
            config["loadMode"] = json!(mode);
        }
        config
    }

    pub async fn mount(&self, server: &MockServer, delay: Duration) {
        Mock::given(method("GET"))
            .and(path(self.path.clone()))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(self.body.clone())
                    .set_delay(delay),
            )
            .mount(server)
            .await;
    }

    pub async fn requests(&self, server: &MockServer) -> usize {
        server
            .received_requests()
            .await
            .unwrap()
            .iter()
            .filter(|request| request.url.path() == self.path)
            .count()
    }
}

pub fn options_for(server: &MockServer) -> Arc<StatsigOptions> {
    Arc::new(StatsigOptions {
        specs_url: Some(format!("{}/v2/download_config_specs", server.uri())),
        id_lists_url: Some(format!("{}/v1/get_id_lists", server.uri())),
        remote_config_value_source_url: Some(server.uri()),
        enable_lazy_load_dc_to_lazy_load: Some(true),
        disable_all_logging: Some(true),
        disable_disk_access: Some(true),
        ..Default::default()
    })
}

pub fn dcs(configs: impl IntoIterator<Item = (&'static str, Value)>, time: u64) -> Value {
    json!({"dynamic_configs": configs.into_iter().map(|(name, value)| (name.to_owned(), value)).collect::<serde_json::Map<String, Value>>(),
        "feature_gates": {}, "layer_configs": {}, "condition_map": {}, "experiment_to_layer": {},
        "has_updates": true, "time": time, "checksum": format!("snapshot-{time}"),
        "company_id": "lazy-test", "response_format": "dcs-v2"})
}

pub async fn mount_dcs(server: &MockServer, body: Value) {
    Mock::given(method("POST"))
        .and(path("/v1/get_id_lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(server)
        .await;
    Mock::given(method("GET"))
        .and(path("/v2/download_config_specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(body))
        .mount(server)
        .await;
}

pub fn protobuf_response(
    blob: &Blob,
    mode: Option<&str>,
    version: u64,
    delta: bool,
    zstd: bool,
) -> ResponseData {
    let spec = pb::Spec {
        enabled: true,
        salt: "salt".into(),
        entity: pb::EntityType::EntityDynamicConfig as i32,
        version: version as u32,
        load_mode: mode.map(|mode| match mode {
            "eager" => pb::LoadMode::Eager as i32,
            "lazy" => pb::LoadMode::Lazy as i32,
            _ => pb::LoadMode::Unspecified as i32,
        }),
        default_value: Some(pb::ReturnValue {
            value: Some(pb::return_value::Value::RawValue(
                serde_json::to_vec(&blob.path).unwrap(),
            )),
        }),
        remote_config_metadata: Some(pb::RemoteConfigValueMetadata {
            sha256: blob.sha.clone(),
            byte_length: blob.body.len() as u64,
            content_type: "application/json".into(),
            compression: "none".into(),
        }),
        ..Default::default()
    };
    let top = pb::SpecsTopLevel {
        has_updates: true,
        time: version,
        company_id: "lazy-test".into(),
        checksum: format!("snapshot-{version}"),
        response_format: "dcs-v2".into(),
        rest: br#"{"experiment_to_layer":{},"condition_map":{}}"#.to_vec(),
        may_have_remote_config_metadata: Some(true),
    };
    let mut frames = Vec::new();
    if delta {
        frames.push(pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
            ..Default::default()
        });
    }
    frames.push(pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::TopLevel as i32,
        data: Some(top.encode_to_vec()),
        ..Default::default()
    });
    frames.push(pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::DynamicConfig as i32,
        name: CONFIG_NAME.into(),
        checksum: version.to_string(),
        data: Some(spec.encode_to_vec()),
    });
    if delta {
        frames.push(pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Checksums as i32,
            data: Some(
                pb::RulesetsChecksums {
                    field_checksums: HashMap::from([
                        ("dynamic_configs".into(), version),
                        ("feature_gates".into(), 0),
                        ("layer_configs".into(), 0),
                        ("condition_map".into(), 0),
                        ("param_stores".into(), 0),
                    ]),
                }
                .encode_to_vec(),
            ),
            ..Default::default()
        });
    }
    frames.push(pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::Done as i32,
        ..Default::default()
    });
    let mut uncompressed = Vec::new();
    for frame in frames {
        frame.encode_length_delimited(&mut uncompressed).unwrap();
    }
    let body = if zstd {
        zstd::stream::encode_all(uncompressed.as_slice(), 3).unwrap()
    } else {
        let mut encoded = Vec::new();
        {
            let mut writer = brotli::CompressorWriter::new(&mut encoded, 4096, 3, 22);
            writer.write_all(&uncompressed).unwrap();
        }
        encoded
    };
    let mut headers = HashMap::from([
        ("content-type".into(), "application/octet-stream".into()),
        (
            "content-encoding".into(),
            if zstd { "statsig-zstd" } else { "statsig-br" }.into(),
        ),
    ]);
    if delta {
        headers.insert("x-deltas-used".into(), "true".into());
    }
    ResponseData::from_bytes_with_headers(body, Some(headers))
}

// Hold the response until the test publishes the next delta. A fixed HTTP delay
// would let a slow test runner finish the refresh before reaching that update.
pub struct HeldBlob {
    pub uri: String,
    started: Option<oneshot::Receiver<()>>,
    release: Option<oneshot::Sender<()>>,
    worker: JoinHandle<()>,
}

impl HeldBlob {
    pub async fn new(blob: &Blob) -> Self {
        Self::new_many(std::slice::from_ref(blob)).await
    }

    /// Wait for every expected request, then release all responses together.
    pub async fn new_many(blobs: &[Blob]) -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let uri = format!("http://{}", listener.local_addr().unwrap());
        let (started_tx, started) = oneshot::channel();
        let (release, release_rx) = oneshot::channel();
        let mut blobs: HashMap<_, _> = blobs
            .iter()
            .map(|blob| (blob.path.clone(), blob.body.clone()))
            .collect();
        let worker = tokio::spawn(async move {
            let mut responses = Vec::new();
            while !blobs.is_empty() {
                let (stream, _) = listener.accept().await.unwrap();
                let mut reader = BufReader::new(stream);
                let mut line = String::new();
                reader.read_line(&mut line).await.unwrap();
                let path = line.split_whitespace().nth(1).unwrap();
                let body = blobs.remove(path).expect("one request per expected blob");
                loop {
                    line.clear();
                    assert_ne!(reader.read_line(&mut line).await.unwrap(), 0);
                    if line == "\r\n" {
                        break;
                    }
                }
                responses.push((reader.into_inner(), body));
            }
            started_tx.send(()).unwrap();
            release_rx.await.unwrap();
            for (mut stream, body) in responses {
                let headers = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                stream.write_all(headers.as_bytes()).await.unwrap();
                stream.write_all(&body).await.unwrap();
                stream.shutdown().await.unwrap();
            }
        });
        Self {
            uri,
            started: Some(started),
            release: Some(release),
            worker,
        }
    }

    pub async fn wait_for_request(&mut self) {
        tokio::time::timeout(Duration::from_secs(5), self.started.take().unwrap())
            .await
            .expect("the pending lazy revision starts downloading")
            .unwrap();
    }

    pub async fn finish(&mut self) {
        self.release.take().unwrap().send(()).unwrap();
        tokio::time::timeout(Duration::from_secs(5), &mut self.worker)
            .await
            .expect("the held response is sent")
            .unwrap();
    }
}

impl Drop for HeldBlob {
    fn drop(&mut self) {
        self.worker.abort();
    }
}
