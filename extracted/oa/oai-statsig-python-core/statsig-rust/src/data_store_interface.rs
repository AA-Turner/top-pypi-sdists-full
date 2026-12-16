use std::fmt::Display;

use async_trait::async_trait;
use serde::{Deserialize, Serialize};

use crate::{StatsigErr, StatsigOptions, hashing::HashUtil};

// Activate only after all readers sharing a data store support both codec keys and
// the data store returns promptly for a missing key when its sibling exists.
pub(crate) const ENABLE_DCS_ZSTD_DATASTORE_FLAG: &str = "enable_dcs_zstd_datastore";

pub enum RequestPath {
    RulesetsV2,
    RulesetsV1,
    IDListsV1,
    IDList,
}

impl Display for RequestPath {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let value = match self {
            RequestPath::IDListsV1 => "/v1/get_id_lists",
            RequestPath::IDList => "id_list",
            RequestPath::RulesetsV2 => "/v2/download_config_specs",
            RequestPath::RulesetsV1 => "/v1/download_config_specs",
        };
        write!(f, "{value}")
    }
}

pub enum CompressFormat {
    PlainText,
    Gzip,
    StatsigBr,
    StatsigZstd,
}

impl Display for CompressFormat {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let value = match self {
            CompressFormat::PlainText => "plain_text",
            CompressFormat::Gzip => "gzip",
            CompressFormat::StatsigBr => "statsig-br",
            CompressFormat::StatsigZstd => "statsig-zstd",
        };
        write!(f, "{value}")
    }
}

#[derive(Deserialize, Serialize)]
pub struct DataStoreResponse {
    pub result: Option<String>,
    pub time: Option<u64>,
    pub checksum: Option<String>,
    pub has_updates: Option<bool>,
}

#[derive(Deserialize, Serialize)]
pub struct DataStoreBytesResponse {
    pub result: Option<Vec<u8>>,
    pub time: Option<u64>,
    pub checksum: Option<String>,
    pub has_updates: Option<bool>,
}

#[derive(Clone, Debug)]
pub struct DataStoreGetBytesRequest {
    pub since_time: Option<u64>,
    pub checksum: Option<String>,
}

#[derive(Clone, Debug)]
pub(crate) struct DataStoreCacheKeys {
    pub plain_text: String,
    pub statsig_br: String,
    pub statsig_zstd: String,
}

impl DataStoreCacheKeys {
    pub(crate) fn from_selected_key(key: &str) -> Self {
        Self {
            plain_text: data_store_key_with_compress_format(key, CompressFormat::PlainText),
            statsig_br: data_store_key_with_compress_format(key, CompressFormat::StatsigBr),
            statsig_zstd: data_store_key_with_compress_format(key, CompressFormat::StatsigZstd),
        }
    }
}

// Only the SDK can call the fallible role check implemented by language bindings.
#[cfg(feature = "ffi-support")]
#[doc(hidden)]
pub struct RoleCheck(pub(crate) ());

#[async_trait]
pub trait DataStoreTrait: Send + Sync {
    /// Return `true` if this instance only reads cached config specs.
    /// The SDK skips preparing and writing specs for readers. ID-list writes
    /// are unaffected.
    ///
    /// With a preloaded snapshot, the worker checks this before
    /// [`Self::initialize`]. A reader must stay read-only while the SDK runs.
    fn is_read_only(&self) -> bool {
        false
    }

    #[cfg(feature = "ffi-support")]
    #[doc(hidden)]
    fn try_is_read_only(&self, _: RoleCheck) -> Option<bool> {
        Some(self.is_read_only())
    }

    /// Publish one config-spec snapshot successfully per SDK instance, retrying
    /// failed writes with the same prepared payload.
    /// Later responses skip cache preparation and writes. ID-list writes are unaffected.
    fn write_once(&self) -> bool {
        false
    }

    async fn initialize(&self) -> Result<(), StatsigErr>;
    async fn shutdown(&self) -> Result<(), StatsigErr>;
    async fn get(&self, key: &str) -> Result<DataStoreResponse, StatsigErr>;
    async fn set(&self, key: &str, value: &str, time: Option<u64>) -> Result<(), StatsigErr>;
    async fn set_bytes(
        &self,
        key: &str,
        value: &[u8],
        time: Option<u64>,
        checksum: Option<String>,
    ) -> Result<(), StatsigErr> {
        let _ = (key, value, time, checksum);
        Err(StatsigErr::BytesNotImplemented)
    }

    async fn get_bytes(
        &self,
        _key: &str,
        request: DataStoreGetBytesRequest,
    ) -> Result<DataStoreBytesResponse, StatsigErr> {
        let _ = request;
        Err(StatsigErr::BytesNotImplemented)
    }

    async fn support_polling_updates_for(&self, path: RequestPath) -> bool;
}

#[derive(Clone, Debug, Default)]
pub enum DataStoreKeyVersion {
    #[default]
    V2Hashed,
    V3HumanReadable,
}

impl From<&str> for DataStoreKeyVersion {
    fn from(level: &str) -> Self {
        match level.to_lowercase().as_str() {
            "v2" | "2" => DataStoreKeyVersion::V2Hashed,
            "v3" | "3" => DataStoreKeyVersion::V3HumanReadable,
            _ => DataStoreKeyVersion::default(),
        }
    }
}

#[must_use]
pub(crate) fn get_data_store_key(
    path: RequestPath,
    sdk_key: &str,
    hashing: &HashUtil,
    options: &StatsigOptions,
) -> String {
    let key = match options
        .data_store_key_schema_version
        .clone()
        .unwrap_or_default()
    {
        DataStoreKeyVersion::V3HumanReadable => {
            let mut key = sdk_key.to_string();
            key.truncate(20);
            key
        }
        DataStoreKeyVersion::V2Hashed => hashing.hash(sdk_key, &crate::HashAlgorithm::Sha256),
    };

    format!("statsig|{path}|{}|{key}", CompressFormat::PlainText)
}

fn data_store_key_with_compress_format(key: &str, compress_format: CompressFormat) -> String {
    let target = format!("|{compress_format}|");

    [
        CompressFormat::PlainText,
        CompressFormat::Gzip,
        CompressFormat::StatsigBr,
        CompressFormat::StatsigZstd,
    ]
    .into_iter()
    .map(|format| format!("|{format}|"))
    .find_map(|current| {
        key.contains(&current)
            .then(|| key.replacen(&current, &target, 1))
    })
    .unwrap_or_else(|| key.to_string())
}
