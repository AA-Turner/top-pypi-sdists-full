//! Try adapters in order at startup. The first adapter that can schedule
//! background sync handles subsequent polls.
//! Check mmap eligibility before attaching an archive. A store that writes
//! specs needs the ordinary full response to populate its cache for readers.

use std::sync::atomic::{AtomicBool, Ordering};
use std::{sync::Arc, time::Duration};

use super::StatsigHttpSpecsAdapter;
use super::remote_config_value_hydrator::init_failures;
use super::statsig_data_store_specs_adapter::StatsigDataStoreSpecsAdapter;
use super::{SpecAdapterConfig, SpecsAdapterType};
use crate::data_store_interface::DataStoreTrait;
use crate::spec_store::SpecStore;
use crate::{SpecsAdapter, SpecsUpdateListener, StatsigOptions, log_i, log_w};
use crate::{StatsigErr, StatsigRuntime};
use async_trait::async_trait;

#[cfg(feature = "with_grpc")]
use super::statsig_grpc_specs_adapter::StatsigGrpcSpecsAdapter;

#[cfg(not(feature = "with_grpc"))]
use crate::log_e;

const TAG: &str = stringify!(StatsigCustomizedSpecsAdapter);

// HTTP needs the concrete store for refresh checksums. Register each listener
// once so a concurrent poll cannot observe a temporary generic listener.
trait ConfiguredAdapter: SpecsAdapter {
    fn initialize_store(&self, store: Arc<SpecStore>) {
        self.initialize(store);
    }
}

impl ConfiguredAdapter for StatsigHttpSpecsAdapter {
    fn initialize_store(&self, store: Arc<SpecStore>) {
        self.initialize_spec_store(store);
    }
}

impl ConfiguredAdapter for StatsigDataStoreSpecsAdapter {
    fn initialize_store(&self, store: Arc<SpecStore>) {
        if store.has_mmap_bootstrap() {
            self.prepare_mmap_refresh();
        }
        self.initialize(store);
    }
}

#[cfg(feature = "with_grpc")]
impl ConfiguredAdapter for StatsigGrpcSpecsAdapter {}

pub struct StatsigCustomizedSpecsAdapter {
    adapters: Vec<Arc<dyn ConfiguredAdapter>>,
    retries_failed_start: AtomicBool,
}

impl StatsigCustomizedSpecsAdapter {
    pub(crate) fn check_mmap_bootstrap(options: &StatsigOptions) -> Result<(), &'static str> {
        let Some(configs) = &options.spec_adapters_config else {
            return Ok(());
        };
        let mut has_http = false;
        for config in configs {
            match config.adapter_type {
                SpecsAdapterType::NetworkHttp => has_http = true,
                SpecsAdapterType::DataStore => (),
                SpecsAdapterType::NetworkGrpcWebsocket => return Err("grpc_adapter"),
            }
        }
        if !has_http {
            return Err("http_adapter_missing");
        }
        Ok(())
    }

    fn configured_http_specs_url(configs: &[SpecAdapterConfig]) -> Option<&str> {
        configs.iter().find_map(|config| match config.adapter_type {
            SpecsAdapterType::NetworkHttp => config.specs_url.as_deref(),
            _ => None,
        })
    }

    pub(crate) fn initialize_spec_store(&self, store: Arc<SpecStore>) {
        for adapter in &self.adapters {
            adapter.initialize_store(store.clone());
        }
    }

    pub fn new_from_config(
        sdk_key: &str,
        data_store_key: &str,
        configs: Vec<SpecAdapterConfig>,
        options: &StatsigOptions,
    ) -> Self {
        let mut adapters: Vec<Arc<dyn ConfiguredAdapter>> = Vec::new();
        // DataStore can replay raw protobuf written by a configured HTTP
        // adapter. Prefer its own source, then the first configured HTTP
        // source, instead of silently falling back to global options.
        let configured_http_specs_url = Self::configured_http_specs_url(&configs);
        for config in &configs {
            match config.adapter_type {
                SpecsAdapterType::NetworkGrpcWebsocket => {
                    if let Some(adapter) = Self::create_grpc_adapter(sdk_key, config, options) {
                        adapters.push(adapter);
                    }
                }
                SpecsAdapterType::NetworkHttp => {
                    let adapter = Arc::new(StatsigHttpSpecsAdapter::new(
                        sdk_key,
                        Some(options),
                        config.specs_url.clone(),
                    ));
                    adapters.push(adapter);
                }
                SpecsAdapterType::DataStore => match options.data_store.clone() {
                    Some(data_store) => {
                        let hydration_specs_url =
                            config.specs_url.as_deref().or(configured_http_specs_url);
                        let adapter = Arc::new(StatsigDataStoreSpecsAdapter::new(
                            sdk_key,
                            data_store_key,
                            data_store,
                            Some(options),
                            hydration_specs_url,
                        ));
                        adapters.push(adapter);
                    }
                    None => log_w!(TAG, "Datastore is not present for syncing spec"),
                },
            }
        }

        Self {
            adapters,
            retries_failed_start: AtomicBool::new(false),
        }
    }

    pub fn new_from_data_store(
        sdk_key: &str,
        data_store_key: &str,
        data_store: Arc<dyn DataStoreTrait>,
        options: &StatsigOptions,
    ) -> Self {
        let data_store_spec_adapter = Arc::new(StatsigDataStoreSpecsAdapter::new(
            sdk_key,
            data_store_key,
            data_store,
            Some(options),
            None,
        ));
        let http_adapter = Arc::new(StatsigHttpSpecsAdapter::new(sdk_key, Some(options), None));
        Self {
            adapters: vec![data_store_spec_adapter, http_adapter],
            retries_failed_start: AtomicBool::new(false),
        }
    }

    #[cfg(feature = "with_grpc")]
    fn create_grpc_adapter(
        sdk_key: &str,
        config: &SpecAdapterConfig,
        options: &StatsigOptions,
    ) -> Option<Arc<dyn ConfiguredAdapter>> {
        Some(Arc::new(StatsigGrpcSpecsAdapter::new(
            sdk_key,
            config,
            Some(options),
        )))
    }

    #[cfg(not(feature = "with_grpc"))]
    fn create_grpc_adapter(
        _sdk_key: &str,
        _config: &SpecAdapterConfig,
        _options: &StatsigOptions,
    ) -> Option<Arc<dyn ConfiguredAdapter>> {
        log_e!(
            TAG,
            "Trying to use grpc websocket adapter but with grpc feature is not enabled"
        );
        None
    }
}

#[async_trait]
impl SpecsAdapter for StatsigCustomizedSpecsAdapter {
    async fn start(
        self: Arc<Self>,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        for adapter in &self.adapters {
            init_failures::begin_source();
            match adapter.to_owned().start(statsig_runtime).await {
                Ok(()) => {
                    return Ok(());
                }
                Err(e) => {
                    init_failures::record_error(&e);
                    log_w!(
                        TAG,
                        "Failed to initialize from {} adapter: {e}",
                        adapter.get_type_name(),
                    );
                    // Carry on
                }
            }
        }
        return Err(StatsigErr::UnstartedAdapter(
            "Failed to start any adapters".to_string(),
        ));
    }

    fn initialize(&self, listener: Arc<dyn SpecsUpdateListener>) {
        for adapter in &self.adapters {
            adapter.initialize(listener.clone());
        }
    }

    async fn schedule_background_sync(
        self: Arc<Self>,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        for adapter in &self.adapters {
            if adapter
                .clone()
                .schedule_background_sync(statsig_runtime)
                .await
                .is_ok()
            {
                self.retries_failed_start
                    .store(adapter.retries_failed_start(), Ordering::Relaxed);
                return Ok(());
            }
            log_i!(
                TAG,
                "Skipping schedule bg sync for {}",
                adapter.get_type_name()
            );
        }
        Ok(())
    }

    fn retries_failed_start(&self) -> bool {
        self.retries_failed_start.load(Ordering::Relaxed)
    }

    async fn shutdown(
        &self,
        timeout: Duration,
        statsig_runtime: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        let timeout_for_each = timeout
            .checked_div(self.adapters.len() as u32)
            .unwrap_or(timeout);
        for adapter in &self.adapters {
            let _ = adapter.shutdown(timeout_for_each, statsig_runtime).await;
        }
        Ok(())
    }

    fn is_local_only(&self) -> bool {
        self.adapters.iter().all(|adapter| adapter.is_local_only())
    }

    fn get_type_name(&self) -> String {
        stringify!(StatsigCustomizedSpecsAdapter).to_string()
    }
}
