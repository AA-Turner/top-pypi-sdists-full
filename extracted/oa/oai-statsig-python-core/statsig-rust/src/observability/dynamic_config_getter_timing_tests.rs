use super::*;
use crate::observability::ops_stats::OpsStatsEvent;
use std::collections::HashSet;
use tokio::sync::broadcast::{Receiver, error::TryRecvError};

fn details(reason: &str) -> EvaluationDetails {
    EvaluationDetails {
        reason: reason.to_owned(),
        lcut: None,
        received_at: None,
        version: None,
        served_version: None,
    }
}

fn enabled_timing(lazy: Option<bool>) -> DynamicConfigGetterTiming {
    DynamicConfigGetterTiming::from_options(&StatsigOptions {
        experimental_flags: Some(HashSet::from([ENABLE_TIMINGS.to_owned()])),
        enable_lazy_load_dc_to_lazy_load: lazy,
        ..Default::default()
    })
}

fn receive(receiver: &mut Receiver<OpsStatsEvent>) -> ObservabilityEvent {
    let OpsStatsEvent::Observability(event) = receiver.try_recv().unwrap() else {
        panic!("expected an observability event");
    };
    assert!(matches!(event.metric_type, MetricType::Dist));
    assert_eq!(event.metric_name, GETTER_METRIC);
    assert!(event.value.is_finite() && event.value >= 0.0);
    assert_eq!(event.tags.as_ref().unwrap().len(), 3);
    assert!(matches!(receiver.try_recv(), Err(TryRecvError::Empty)));
    event
}

#[test]
fn flags_require_exact_enable_and_explicit_disable_wins() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    for flags in [
        None,
        Some(Vec::<&str>::new()),
        Some(vec!["enable_lazy_dynamic_config_load_timings=true"]),
        Some(vec![DISABLE_TIMINGS]),
        Some(vec![ENABLE_TIMINGS, DISABLE_TIMINGS]),
    ] {
        let options = StatsigOptions {
            experimental_flags: flags.map(|flags| flags.into_iter().map(str::to_owned).collect()),
            enable_lazy_load_dc_to_lazy_load: Some(true),
            ..Default::default()
        };
        assert!(
            DynamicConfigGetterTiming::from_options(&options)
                .start(&ops)
                .is_none()
        );
    }
    assert!(matches!(events.try_recv(), Err(TryRecvError::Empty)));
}

#[test]
fn cached_collection_control_is_independent_of_loading_opt_in() {
    for (lazy, mode) in [
        (None, "eager"),
        (Some(false), "eager"),
        (Some(true), "lazy"),
    ] {
        let ops = OpsStatsForInstance::new();
        let mut events = ops.subscribe_for_test();
        let mut options = StatsigOptions {
            experimental_flags: Some(HashSet::from([ENABLE_TIMINGS.to_owned()])),
            enable_lazy_load_dc_to_lazy_load: lazy,
            ..Default::default()
        };
        let timing = DynamicConfigGetterTiming::from_options(&options);
        options
            .experimental_flags
            .as_mut()
            .unwrap()
            .insert(DISABLE_TIMINGS.to_owned());
        let timer = timing
            .start(&ops)
            .expect("construction cached the enabled setting");
        drop(timer);
        let event = receive(&mut events);
        assert_eq!(event.tags.as_ref().unwrap().get("mode").unwrap(), mode);
        assert!(
            DynamicConfigGetterTiming::from_options(&options)
                .start(&ops)
                .is_none()
        );
    }
}

#[test]
fn evaluation_outcomes_do_not_turn_defaults_or_errors_into_success() {
    for (reason, expected) in [
        ("Network:Recognized", "success"),
        ("Bootstrap:Recognized", "success"),
        ("Adapter(Custom:Source):Recognized", "success"),
        ("LocalOverride:Recognized", "success"),
        ("Network:Unavailable", "unavailable"),
        ("Error:Unavailable", "unavailable"),
        ("Network:Unrecognized", "unrecognized"),
        ("Network:Unsupported", "unsupported"),
        ("Uninitialized", "uninitialized"),
        ("NoValues", "uninitialized"),
        ("Loading", "uninitialized"),
        (
            "NoValues:PartialEvaluation:IdListLoadTimeout",
            "uninitialized",
        ),
        (
            "Network:Recognized:PartialEvaluation:IdListLoadTimeout",
            "partial",
        ),
        ("CountryLookupNotLoaded:Recognized", "partial"),
        ("UAParserNotLoaded:Recognized", "partial"),
        ("Error:unknown failure", "error"),
        ("Error:caller text:Recognized", "error"),
        (
            "Error:caller text:PartialEvaluation:IdListLoadTimeout",
            "error",
        ),
        ("Error:caller text:Unavailable", "error"),
        ("Network:FutureReason", "error"),
        ("", "error"),
    ] {
        assert_eq!(evaluation_outcome(&details(reason)), expected, "{reason}");
    }
}

#[test]
fn completed_timer_emits_one_unsampled_millisecond_distribution() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    let timing = enabled_timing(Some(true));
    let mut timer = timing.start(&ops).unwrap();
    timer.started = Instant::now() - Duration::from_secs(1);
    timer.mark_waited();
    timer.set_evaluation_details(&details("Network:Recognized"));
    timer.complete();
    let elapsed = timer.completed.unwrap();
    // Completing twice or delaying destruction must not lengthen or duplicate
    // the completed operation's metric.
    timer.started -= Duration::from_secs(10);
    timer.complete();
    assert!(matches!(events.try_recv(), Err(TryRecvError::Empty)));
    drop(timer);
    let event = receive(&mut events);
    assert_eq!(event.value, elapsed.as_secs_f64() * 1000.0);
    assert!(event.value >= 1_000.0);
    assert_eq!(
        event.tags.unwrap(),
        HashMap::from([
            ("mode".to_owned(), "lazy".to_owned()),
            ("path".to_owned(), "waited".to_owned()),
            ("outcome".to_owned(), "success".to_owned()),
        ])
    );
}

#[test]
fn dropping_an_incomplete_timer_records_cancellation_despite_selected_result() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    let mut timer = enabled_timing(None).start(&ops).unwrap();
    timer.set_evaluation_details(&details("Network:Recognized"));
    drop(timer);
    let event = receive(&mut events);
    let tags = event.tags.unwrap();
    assert_eq!(tags["mode"], "eager");
    assert_eq!(tags["path"], "ready");
    assert_eq!(tags["outcome"], "cancelled");
}

#[test]
fn conversion_unwind_records_error_instead_of_selected_success() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        let mut timer = enabled_timing(Some(true)).start(&ops).unwrap();
        timer.set_evaluation_details(&details("Network:Recognized"));
        panic!("conversion failure");
    }));
    assert!(result.is_err());
    assert_eq!(receive(&mut events).tags.unwrap()["outcome"], "error");
}

#[test]
fn completion_without_evaluation_details_is_conservatively_an_error() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    let mut timer = enabled_timing(Some(true)).start(&ops).unwrap();
    timer.complete();
    drop(timer);
    assert_eq!(receive(&mut events).tags.unwrap()["outcome"], "error");
}

#[test]
fn suppressing_diagnostics_disables_collection_even_when_explicitly_enabled() {
    let ops = OpsStatsForInstance::new();
    let mut events = ops.subscribe_for_test();
    let options = StatsigOptions {
        experimental_flags: Some(HashSet::from([ENABLE_TIMINGS.to_owned()])),
        enable_lazy_load_dc_to_lazy_load: Some(true),
        ..Default::default()
    }
    .suppress_diagnostic_output(true);
    let timing = DynamicConfigGetterTiming::from_options(&options);
    assert!(timing.start(&ops).is_none());
    assert!(matches!(events.try_recv(), Err(TryRecvError::Empty)));
}
