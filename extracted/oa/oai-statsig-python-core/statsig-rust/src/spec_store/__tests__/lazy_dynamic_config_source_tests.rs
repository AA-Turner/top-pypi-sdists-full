use super::DeferredConfig;

fn config(source: &str) -> DeferredConfig {
    let config = DeferredConfig::from_json(
        r#"{"type":"dynamic_config","entity":"dynamic_config","salt":"salt","enabled":true,"defaultValue":{},"rules":[],"idType":"userID","version":1}"#,
    ).unwrap();
    config.bind_source(source);
    config
}

#[test]
fn polling_query_changes_keep_the_same_lazy_revision() {
    let first = config("https://example.test/v2/download_config_specs/key.json?sinceTime=1");
    let next = config(
        "https://example.test/v2/download_config_specs/key.json?sinceTime=2&checksum=new&accept_deltas=true#cursor",
    );
    assert!(first.matches(&next));
    assert_eq!(
        next.source_url.get().unwrap().url,
        "https://example.test/v2/download_config_specs/key.json?sinceTime=2&checksum=new&accept_deltas=true#cursor"
    );
}

#[test]
fn unknown_routing_and_auth_queries_are_not_discarded() {
    let first = config("https://example.test/v2/key.json?auth=one%2Ftwo&route=blue&sinceTime=1");
    let next = config(
        "https://example.test/v2/key.json?auth=one%2Ftwo&route=blue&checksum=next&sinceTime=2",
    );
    assert!(first.matches(&next));
    for changed in [
        "https://example.test/v2/key.json?auth=other&route=blue&sinceTime=1",
        "https://example.test/v2/key.json?auth=one%2Ftwo&route=green&sinceTime=1",
        "https://example.test/v2/key.json?auth=one%2ftwo&route=blue&sinceTime=1",
    ] {
        assert!(!first.matches(&config(changed)), "{changed}");
    }
}

#[test]
fn source_origin_path_and_credentials_remain_part_of_the_identity() {
    let original = config("https://example.test/v2/download_config_specs/key.json?sinceTime=1");
    for changed in [
        "https://other.test/v2/download_config_specs/key.json",
        "https://example.test/another/path/key.json",
        "https://user:password@example.test/v2/download_config_specs/key.json",
    ] {
        assert!(!original.matches(&config(changed)), "{changed}");
    }
}
