use statsig_rust::StatsigOptions;

#[test]
fn lazy_dynamic_config_control_requires_explicit_local_opt_in() {
    for control in [None, Some(false), Some(true)] {
        let options = StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: control,
            ..Default::default()
        };
        assert_eq!(
            options.lazy_dynamic_configs_enabled(),
            control == Some(true)
        );
    }
}

#[test]
fn lazy_dynamic_config_options_builder_preserves_explicit_disable() {
    let options = StatsigOptions::builder()
        .enable_lazy_load_dc_to_lazy_load(Some(false))
        .build();
    assert!(!options.lazy_dynamic_configs_enabled());
    let serialized = serde_json::to_value(&options).unwrap();
    assert_eq!(serialized["enable_lazy_load_dc_to_lazy_load"], false);
}
