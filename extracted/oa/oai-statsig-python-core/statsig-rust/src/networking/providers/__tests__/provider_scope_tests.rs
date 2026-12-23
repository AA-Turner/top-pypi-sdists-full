use super::*;
#[cfg(feature = "custom_network_provider")]
use rusty_fork::rusty_fork_test;

#[cfg(not(feature = "custom_network_provider"))]
#[test]
fn shared_providers_reuse_pools_and_isolated_providers_have_independent_ownership() {
    let shared = get_network_provider_with_scope(ProviderScope::Shared)
        .upgrade()
        .unwrap();
    let shared_again = get_network_provider_with_scope(ProviderScope::Shared)
        .upgrade()
        .unwrap();
    assert!(Arc::ptr_eq(&shared, &shared_again));

    let isolated = get_network_provider_with_scope(ProviderScope::Isolated);
    let first = isolated.upgrade().unwrap();
    let second = get_network_provider_with_scope(ProviderScope::Isolated)
        .upgrade()
        .unwrap();
    assert!(!Arc::ptr_eq(&shared, &first));
    assert!(!Arc::ptr_eq(&first, &second));
    let weak = Arc::downgrade(&first);
    drop(first);
    assert!(
        weak.upgrade().is_some(),
        "the scoped handle owns its provider"
    );
    drop(isolated);
    assert!(weak.upgrade().is_none());
}

#[cfg(feature = "custom_network_provider")]
rusty_fork_test! {
    #[test]
    fn both_scopes_preserve_the_caller_owned_custom_provider() {
        // Provider registration changes process-wide state, so isolate this test.
        let custom: Arc<dyn NetworkProvider> = Arc::new(NetworkProviderNoop {});
        NetworkProviderGlobal::set(&custom);
        let shared = get_network_provider_with_scope(ProviderScope::Shared);
        let isolated = get_network_provider_with_scope(ProviderScope::Isolated);
        assert!(Arc::ptr_eq(&custom, &shared.upgrade().unwrap()));
        assert!(Arc::ptr_eq(&custom, &isolated.upgrade().unwrap()));
        drop(custom);
        assert!(shared.upgrade().is_none());
        assert!(isolated.upgrade().is_none());
    }
}
