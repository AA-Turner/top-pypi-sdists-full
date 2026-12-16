use super::*;

#[test]
fn mmap_sibling_fills_only_skipped_diagnostics() {
    let shared = GlobalConfigs::get_instance("mmap-sibling-skipped-diagnostics");
    let archive = SpecsResponseFull {
        diagnostics: Some(HashMap::from([("initialize".into(), 0.0)])),
        sdk_flags: Some(HashMap::from([("example".into(), true)])),
        ..Default::default()
    };
    let live = SpecsResponseFull {
        diagnostics: Some(HashMap::from([("initialize".into(), 37.0)])),
        sdk_flags: Some(HashMap::from([("example".into(), false)])),
        ..Default::default()
    };
    let rate = || shared.use_diagnostics_sampling_rate("initialize", |value| value.copied());
    let attach = |disabled| {
        shared.apply_specs(
            &archive,
            10,
            false,
            SharedConfigUpdate::MmapAttachment,
            disabled,
        )
    };

    attach(true);
    shared.apply_specs(&live, 9, true, SharedConfigUpdate::Ordinary, true);
    assert_eq!(rate(), Some(MAX_SAMPLING_RATE));
    attach(false);
    assert_eq!(rate(), Some(0.0));
    assert!(!shared.get_sdk_flag_value("example"));

    shared.apply_specs(&live, 10, true, SharedConfigUpdate::MmapRefresh, false);
    attach(false);
    assert_eq!(rate(), Some(37.0));
}
