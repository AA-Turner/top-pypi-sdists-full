use serde::Serialize;
pub use specs_adapter_trait::*;

use crate::log_w;
pub(crate) use scoped_source_specs_adapter::{
    ScopedConfigMetadata, ScopedConfigSource, ScopedSourceSpecsAdapter,
};
pub use statsig_bootstrap_specs_adapter::StatsigBootstrapSpecsAdapter;
pub use statsig_customized_specs_adapter::StatsigCustomizedSpecsAdapter;
#[cfg(feature = "with_grpc")]
pub use statsig_grpc_specs_adapter::StatsigGrpcSpecsAdapter;
pub(crate) use statsig_http_specs_adapter::SpecsBody;
pub use statsig_http_specs_adapter::{SpecsSyncTrigger, StatsigHttpSpecsAdapter};
pub use statsig_local_file_specs_adapter::StatsigLocalFileSpecsAdapter;

mod config_spec_background_sync_metrics;
#[cfg(all(test, feature = "with_grpc"))]
pub(crate) mod grpc_delta_apply;
#[cfg(all(test, feature = "with_grpc"))]
mod grpc_delta_payload;
pub(crate) mod remote_config_value_hydrator;
mod response_format;
mod scoped_source_specs_adapter;
mod statsig_bootstrap_specs_adapter;
mod statsig_customized_specs_adapter;
mod statsig_data_store_specs_adapter;
#[cfg(feature = "with_grpc")]
mod statsig_grpc_specs_adapter;
mod statsig_http_specs_adapter;
mod statsig_local_file_specs_adapter;

mod specs_adapter_trait;

pub const DEFAULT_INIT_TIMEOUT_MS: u64 = 3000;

const TAG: &str = "SpecAdapterConfig";

#[derive(Debug, Clone, Serialize)]
pub struct SpecAdapterConfig {
    pub adapter_type: SpecsAdapterType,
    pub init_timeout_ms: u64,

    pub specs_url: Option<String>,

    pub authentication_mode: Option<String>,
    pub ca_cert_path: Option<String>,
    pub client_cert_path: Option<String>,
    pub client_key_path: Option<String>,
    pub domain_name: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub enum SpecsAdapterType {
    NetworkGrpcWebsocket,
    NetworkHttp,
    DataStore,
}

impl From<String> for SpecsAdapterType {
    fn from(val: String) -> Self {
        match val.to_lowercase().as_str() {
            "network_grpc_websocket" => SpecsAdapterType::NetworkGrpcWebsocket,
            "network_http" => SpecsAdapterType::NetworkHttp,
            "data_store" => SpecsAdapterType::DataStore,
            _ => {
                log_w!(
                    TAG,
                    "Invalid specs adapter type: {}. Defaulting to NetworkHttp",
                    val
                );
                SpecsAdapterType::NetworkHttp
            }
        }
    }
}
