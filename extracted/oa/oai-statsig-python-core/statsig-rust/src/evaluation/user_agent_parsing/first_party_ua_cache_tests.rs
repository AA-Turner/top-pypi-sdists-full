use super::{CACHE_CAPACITY, FirstPartyUserAgentParser, UserAgentCache};
use std::thread;

#[test]
fn cached_fields_match_the_uncached_parser_for_every_alias() {
    let cache = UserAgentCache::default();
    for ua in [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18.0 Mobile Safari/604.1",
        "unrecognized",
        "",
    ] {
        for field in [
            "os_name",
            "osname",
            "os_version",
            "osversion",
            "browser_name",
            "browsername",
            "browser_version",
            "browserversion",
        ] {
            let expected = FirstPartyUserAgentParser::get_value_from_user_agent(field, ua).unwrap();
            let value = cache.get_or_load(field, ua).unwrap();
            assert_eq!(value.json_value, expected.json_value);
            assert_eq!(value.hash_value, expected.hash_value);
            assert_eq!(value.string_value, expected.string_value);
        }
    }
}

#[test]
fn a_new_key_at_capacity_clears_the_cache() {
    let cache = UserAgentCache::default();
    for n in 0..CACHE_CAPACITY {
        cache
            .get_or_load("os_name", &format!("client/{n}"))
            .unwrap();
    }
    assert_eq!(cache.entries.read().len(), CACHE_CAPACITY);
    cache.get_or_load("browser_version", "client/0").unwrap();
    assert!(cache.get_or_load("unsupported", "ignored").is_none());
    assert_eq!(cache.entries.read().len(), CACHE_CAPACITY);
    cache.get_or_load("os_name", "new UA").unwrap();
    let entries = cache.entries.read();
    assert_eq!(entries.len(), 1);
    assert!(entries.contains_key("new UA"));
}

#[test]
fn concurrent_readers_and_resets_preserve_results_and_capacity() {
    let cache = UserAgentCache::default();
    thread::scope(|scope| {
        for offset in 0..4 {
            let cache = &cache;
            scope.spawn(move || {
                for index in 0..100 {
                    let ua = format!(
                        "Mozilla/5.0 Firefox/123.0 client/{}",
                        (index + offset) % (CACHE_CAPACITY + 7)
                    );
                    let field = "browsername";
                    let expected =
                        FirstPartyUserAgentParser::get_value_from_user_agent(field, &ua).unwrap();
                    assert_eq!(
                        cache.get_or_load(field, &ua).unwrap().json_value,
                        expected.json_value
                    );
                    assert!(cache.entries.read().len() <= CACHE_CAPACITY);
                }
            });
        }
    });
}

#[test]
fn first_party_evaluations_share_only_their_sdk_cache() {
    use crate::evaluation::dynamic_string::DynamicString;
    use crate::evaluation::user_agent_parsing::UserAgentParser;
    use crate::user::StatsigUserInternal;
    use crate::{Statsig, StatsigOptions, StatsigUserBuilder};
    use std::sync::Arc;

    let make_sdk = || {
        Statsig::new(
            "secret-ua-cache-test",
            Some(Arc::new(StatsigOptions {
                disable_all_logging: Some(true),
                disable_network: Some(true),
                disable_disk_access: Some(true),
                ..Default::default()
            })),
        )
    };
    let sdk = make_sdk();
    let other = make_sdk();
    let field = Some(DynamicString::from("os_name".to_owned()));
    let read = |ua: &str, third_party: bool| {
        let user = StatsigUserBuilder::new_with_user_id("user")
            .user_agent(Some(ua.to_owned()))
            .build();
        UserAgentParser::get_value_from_user_agent(
            &StatsigUserInternal::new(&user, Some(&sdk)),
            &field,
            &mut None,
            third_party,
        )
    };

    let ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0";
    let _ = read(ua, true);
    assert!(read(&"x".repeat(1001), false).is_none());
    assert!(sdk.user_agent_cache.get().is_none());
    let expected = FirstPartyUserAgentParser::get_value_from_user_agent("os_name", ua).unwrap();
    for _ in 0..2 {
        assert_eq!(read(ua, false).unwrap().json_value, expected.json_value);
    }
    assert_eq!(sdk.user_agent_cache.get().unwrap().entries.read().len(), 1);
    assert!(other.user_agent_cache.get().is_none());
}
