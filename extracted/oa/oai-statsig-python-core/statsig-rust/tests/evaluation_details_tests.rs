mod utils;

use crate::utils::mock_event_logging_adapter::MockEventLoggingAdapter;
use crate::utils::mock_specs_adapter::MockSpecsAdapter;
use statsig_rust::{EvaluationDetails, SpecsSource, Statsig, StatsigOptions, StatsigUser};
use std::sync::Arc;

#[test]
fn evaluation_reasons_preserve_source_labels_and_missing_data() {
    for (source, label, reason) in [
        (SpecsSource::Uninitialized, "Uninitialized", "Uninitialized"),
        (SpecsSource::NoValues, "NoValues", "NoValues"),
        (SpecsSource::Network, "Network", "Network:Recognized"),
        (SpecsSource::Bootstrap, "Bootstrap", "Bootstrap:Recognized"),
        (SpecsSource::Loading, "Loading", "Loading:Recognized"),
        (SpecsSource::Error, "Error", "Error:Recognized"),
        (
            SpecsSource::Adapter("store:v2".into()),
            "Adapter(store:v2)",
            "Adapter(store:v2):Recognized",
        ),
    ] {
        assert_eq!(source.to_string(), label);
        let details = EvaluationDetails::recognized_without_eval_result(&source, 42, None);
        assert_eq!(details.reason, reason);
    }
}

async fn setup() -> Statsig {
    let mut options = StatsigOptions::new();
    options.specs_adapter = Some(Arc::new(MockSpecsAdapter::with_data(
        "tests/data/big_number_dcs.json",
    )));
    options.event_logging_adapter = Some(Arc::new(MockEventLoggingAdapter::new()));

    let statsig = Statsig::new("secret-key", Some(Arc::new(options)));
    statsig.initialize().await.unwrap();
    statsig
}

#[tokio::test]
async fn test_dynamic_config_getters() {
    let statsig = setup().await;
    let user = StatsigUser::with_user_id("a_user_id");

    let config = statsig.get_dynamic_config(&user, "big_number");
    let evaluation_details = config.details;

    assert_eq!(evaluation_details.version, Some(9));
    assert_eq!(evaluation_details.lcut, Some(1724303781428));
}
