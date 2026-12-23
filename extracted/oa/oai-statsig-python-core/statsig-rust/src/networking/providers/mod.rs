pub use net_provider_global::NetworkProviderGlobal;

use super::NetworkProvider;
#[cfg(feature = "custom_network_provider")]
use net_provider_noop::NetworkProviderNoop;
use std::sync::{Arc, Weak};

#[cfg(not(feature = "custom_network_provider"))]
pub mod net_provider_reqwest;

mod net_provider_global;
#[cfg(feature = "custom_network_provider")]
mod net_provider_noop;
#[cfg(not(feature = "custom_network_provider"))]
mod pooled_transport_registry;

/// Scope of SDK-managed provider instances and their connection pools.
/// Custom providers remain caller-owned: both scopes use the registered provider,
/// which is responsible for its own pooling and compatibility with SDK runtimes.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum ProviderScope {
    Shared,
    Isolated,
}

pub(crate) enum NetworkProviderHandle {
    Shared(Weak<dyn NetworkProvider>),
    #[cfg(not(feature = "custom_network_provider"))]
    Owned(Arc<dyn NetworkProvider>),
}

impl NetworkProviderHandle {
    pub(crate) fn upgrade(&self) -> Option<Arc<dyn NetworkProvider>> {
        match self {
            Self::Shared(provider) => provider.upgrade(),
            #[cfg(not(feature = "custom_network_provider"))]
            Self::Owned(provider) => Some(Arc::clone(provider)),
        }
    }
}

pub(crate) fn get_network_provider_with_scope(scope: ProviderScope) -> NetworkProviderHandle {
    #[cfg(not(feature = "custom_network_provider"))]
    if scope == ProviderScope::Isolated {
        return NetworkProviderHandle::Owned(Arc::new(
            net_provider_reqwest::NetworkProviderReqwest::new(),
        ));
    }
    #[cfg(feature = "custom_network_provider")]
    let _ = scope;
    NetworkProviderHandle::Shared(get_network_provider())
}

#[cfg(feature = "custom_network_provider")]
lazy_static::lazy_static! {
    static ref NOOP_NETWORK_PROVIDER: Arc<dyn NetworkProvider> = Arc::new(NetworkProviderNoop {});
}

#[cfg(not(feature = "custom_network_provider"))]
lazy_static::lazy_static! {
    static ref REQWEST_NETWORK_PROVIDER: Arc<net_provider_reqwest::NetworkProviderReqwest> = Arc::new(net_provider_reqwest::NetworkProviderReqwest::new());
}

#[cfg(feature = "custom_network_provider")]
pub fn get_network_provider() -> Weak<dyn NetworkProvider> {
    NetworkProviderGlobal::try_get().unwrap_or_else(|| Arc::downgrade(&NOOP_NETWORK_PROVIDER))
}

#[cfg(not(feature = "custom_network_provider"))]
pub fn get_network_provider() -> Weak<dyn NetworkProvider> {
    get_reqwest_network_provider()
}

#[cfg(not(feature = "custom_network_provider"))]
pub(super) fn get_reqwest_network_provider() -> Weak<net_provider_reqwest::NetworkProviderReqwest> {
    Arc::downgrade(&REQWEST_NETWORK_PROVIDER)
}

#[cfg(not(feature = "custom_network_provider"))]
pub(super) fn get_pooled_transport() -> Arc<net_provider_reqwest::PooledTransport> {
    pooled_transport_registry::get()
}

#[cfg(not(feature = "custom_network_provider"))]
pub(crate) fn reset_pooled_transport(previous_global: &Arc<crate::statsig_global::StatsigGlobal>) {
    pooled_transport_registry::reset(previous_global);
}

#[cfg(test)]
#[path = "__tests__/provider_scope_tests.rs"]
mod scope_tests;
