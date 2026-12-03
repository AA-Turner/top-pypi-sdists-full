use super::*;
use crate::observability::ops_stats::OpsStatsEvent;

#[test]
fn reports_remote_lookup_outcome() {
    let observer = Arc::new(OpsStatsForInstance::new());
    let mut events = observer.subscribe_for_test();
    let metrics = RemoteIdListMetrics {
        observer: Some(observer),
    };

    metrics.record("members", "cache_hit");
    let OpsStatsEvent::Observability(event) = events.try_recv().unwrap() else {
        panic!("expected a membership metric");
    };
    let tags = event.tags.unwrap();
    assert_eq!(tags["mode"], "remote");
    assert_eq!(tags["list"], "members");
    assert_eq!(tags["result"], "cache_hit");
    assert_eq!(event.value, 1.0);
}
