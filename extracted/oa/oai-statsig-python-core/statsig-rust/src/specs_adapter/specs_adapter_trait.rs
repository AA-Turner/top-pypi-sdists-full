use crate::StatsigRuntime;
use crate::networking::ResponseData;
use crate::statsig_err::StatsigErr;
use async_trait::async_trait;
use serde::Deserialize;
use serde::Serialize;
use std::borrow::Cow;
use std::fmt::{self, Debug};
use std::sync::Arc;
use std::time::Duration;

use super::SpecsSyncTrigger;
use super::remote_config_value_hydrator::RemoteConfigValueHydrator;

#[repr(u8)]
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum SpecsSource {
    Uninitialized = 0,
    NoValues,
    Error,
    Loading,
    Bootstrap,
    Adapter(String),
    Network,
}

const DEFAULT_CONFIG_COMPRESSION_MODE: ConfigCompressionMode = ConfigCompressionMode::Gzip;

#[derive(Clone)]
pub enum ConfigCompressionMode {
    Gzip,
    Dictionary,
}

impl From<&str> for ConfigCompressionMode {
    fn from(s: &str) -> Self {
        match s.to_lowercase().as_str() {
            "gzip" => ConfigCompressionMode::Gzip,
            "dictionary" => ConfigCompressionMode::Dictionary,
            _ => DEFAULT_CONFIG_COMPRESSION_MODE,
        }
    }
}

impl SpecsSource {
    pub fn new_from_string(s: &str) -> Self {
        if s.starts_with("Adapter(") {
            let name = s
                .strip_prefix("Adapter(")
                .and_then(|s| s.strip_suffix(")"))
                .unwrap_or("");
            return SpecsSource::Adapter(name.to_string());
        }

        match s {
            "Uninitialized" => SpecsSource::Uninitialized,
            "NoValues" => SpecsSource::NoValues,
            "Error" => SpecsSource::Error,
            "Loading" => SpecsSource::Loading,
            "Bootstrap" => SpecsSource::Bootstrap,
            "Network" => SpecsSource::Network,
            _ => SpecsSource::Error,
        }
    }

    pub(crate) fn label(&self) -> Cow<'static, str> {
        Cow::Borrowed(match self {
            Self::Adapter(name) => return Cow::Owned(format!("Adapter({name})")),
            Self::Uninitialized => "Uninitialized",
            Self::NoValues => "NoValues",
            Self::Error => "Error",
            Self::Loading => "Loading",
            Self::Network => "Network",
            Self::Bootstrap => "Bootstrap",
        })
    }
}

impl fmt::Display for SpecsSource {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str(&self.label())
    }
}

#[async_trait]
pub trait SpecsAdapter: Send + Sync {
    fn initialize(&self, listener: Arc<dyn SpecsUpdateListener>);

    async fn start(
        self: Arc<Self>,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr>;

    async fn shutdown(
        &self,
        timeout: Duration,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr>;

    async fn schedule_background_sync(
        self: Arc<Self>,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr>;

    /// After successful background setup, will this adapter retry a failed first fetch?
    /// Return true only if it scheduled further specs checks. One-shot adapters
    /// can complete setup successfully without scheduling any work.
    fn retries_failed_start(&self) -> bool {
        false
    }

    /// Local-only specs skip the default ID-list endpoint. An explicit manifest URL
    /// still allows downloads unless networking is disabled.
    fn is_local_only(&self) -> bool {
        false
    }

    fn get_type_name(&self) -> String;
}

pub enum SpecsFormat {
    Json,
    Protobuf,
}

impl From<&SpecsFormat> for &str {
    fn from(val: &SpecsFormat) -> Self {
        match val {
            SpecsFormat::Json => "JSON",
            SpecsFormat::Protobuf => "Protobuf",
        }
    }
}

pub struct SpecsUpdate {
    pub data: ResponseData,
    pub source: SpecsSource,
    pub received_at: u64,
    pub source_api: Option<String>,
    pub has_updates: Option<bool>,
}

/// Internal context used by async adapters that can hydrate remote dynamic
/// config values before publishing an update. The public shape keeps
/// SpecsUpdateListener backwards compatible for custom listener
/// implementations while letting SpecStore fold protobuf hydration into its
/// parser.
#[doc(hidden)]
pub struct SpecsUpdateHydration {
    pub(crate) hydrator: Arc<RemoteConfigValueHydrator>,
    pub(crate) source_url: String,
    pub(crate) sync_trigger: Option<SpecsSyncTrigger>,
}

impl SpecsUpdateHydration {
    pub(crate) fn new(hydrator: Arc<RemoteConfigValueHydrator>, source_url: String) -> Self {
        Self {
            hydrator,
            source_url,
            sync_trigger: None,
        }
    }

    pub(crate) fn with_sync_trigger(mut self, trigger: SpecsSyncTrigger) -> Self {
        self.sync_trigger = Some(trigger);
        self
    }
}

/// Advances the sync cursor when an adapter proves the semantic payload checksum is unchanged.
#[doc(hidden)]
pub struct SpecsCursorUpdate {
    pub lcut: u64,
    pub checksum: String,
    pub source: SpecsSource,
    pub source_api: Option<String>,
}

#[repr(C)]
#[derive(Serialize, Deserialize, Debug, Clone)]
pub struct SpecsInfo {
    pub lcut: Option<u64>,
    pub checksum: Option<String>,
    pub source: SpecsSource,
    pub source_api: Option<String>,
}

impl SpecsInfo {
    #[must_use]
    pub fn empty() -> Self {
        Self {
            lcut: None,
            checksum: None,
            source: SpecsSource::NoValues,
            source_api: None,
        }
    }

    #[must_use]
    pub fn error() -> Self {
        Self {
            lcut: None,
            checksum: None,
            source: SpecsSource::Error,
            source_api: None,
        }
    }
}

#[async_trait]
pub trait SpecsUpdateListener: Send + Sync {
    fn did_receive_specs_update(&self, update: SpecsUpdate) -> Result<(), StatsigErr>;

    /// Whether this listener can handle an empty body with `has_updates: Some(false)`.
    #[doc(hidden)]
    fn supports_bodyless_no_update(&self) -> bool {
        false
    }

    /// Async adapters use this entry point when they have enough context to
    /// hydrate remote values. Existing/custom listeners keep their synchronous
    /// behavior through this default implementation.
    async fn did_receive_specs_update_async(
        &self,
        mut update: SpecsUpdate,
        hydration: Option<SpecsUpdateHydration>,
    ) -> Result<(), StatsigErr> {
        if update.has_updates == Some(false) && self.supports_bodyless_no_update() {
            return self.did_receive_specs_update(update);
        }
        if let Some(hydration) = hydration {
            hydration
                .hydrator
                .hydrate_response_with_trigger(
                    &mut update.data,
                    &hydration.source_url,
                    hydration.sync_trigger,
                )
                .await?;
        }

        self.did_receive_specs_update(update)
    }

    /// Existing listeners may ignore cursor-only updates. The SDK SpecStore uses this to avoid
    /// re-reading an unchanged payload when only the upstream LCUT advances.
    fn did_advance_specs_cursor(&self, _update: SpecsCursorUpdate) -> Result<(), StatsigErr> {
        Ok(())
    }

    fn get_current_specs_info(&self) -> SpecsInfo;

    /// Metadata of the accepted payload, which may differ from the request
    /// cursor while missing remote values are being repaired.
    fn get_published_specs_info(&self) -> SpecsInfo {
        self.get_current_specs_info()
    }

    /// True while the store needs full specs to repair a partial snapshot.
    /// A validated delta with its own pending definitions keeps its producer cursor.
    #[doc(hidden)]
    fn needs_blob_hydration_repair(&self) -> bool {
        false
    }
}

impl fmt::Debug for dyn SpecsAdapter {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.get_type_name())
    }
}
