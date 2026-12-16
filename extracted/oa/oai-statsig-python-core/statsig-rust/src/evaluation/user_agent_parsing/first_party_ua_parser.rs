use std::collections::HashMap;

use parking_lot::RwLock;

use crate::{DynamicValue, dyn_value, log_w};

use super::statsig_uaparser::{ParserResult, UaParser};

const TAG: &str = "FirstPartyUserAgentParser";
const CACHE_CAPACITY: usize = 50;

#[derive(Clone, Copy)]
enum Field {
    OsName,
    OsVersion,
    BrowserName,
    BrowserVersion,
}

impl Field {
    fn from_name(name: &str) -> Option<Self> {
        match name {
            "os_name" | "osname" => Some(Self::OsName),
            "os_version" | "osversion" => Some(Self::OsVersion),
            "browser_name" | "browsername" => Some(Self::BrowserName),
            "browser_version" | "browserversion" => Some(Self::BrowserVersion),
            _ => {
                log_w!(TAG, "Unsupported field: {}", name);
                None
            }
        }
    }

    fn parse(self, user_agent: &str) -> DynamicValue {
        let parsed = match self {
            Self::OsName | Self::OsVersion => UaParser::parse_os(user_agent),
            Self::BrowserName | Self::BrowserVersion => UaParser::parse_browser(user_agent),
        };
        self.value(&parsed)
    }

    fn value(self, parsed: &ParserResult<'_>) -> DynamicValue {
        match self {
            Self::OsName | Self::BrowserName => dyn_value!(parsed.name),
            Self::OsVersion | Self::BrowserVersion => dyn_value!(
                parsed
                    .version
                    .get_version_string()
                    .unwrap_or_else(|| "0.0.0".to_owned())
            ),
        }
    }
}

pub struct FirstPartyUserAgentParser;

impl FirstPartyUserAgentParser {
    pub fn get_value_from_user_agent(field: &str, user_agent: &str) -> Option<DynamicValue> {
        Some(Field::from_name(field)?.parse(user_agent))
    }
}

type CachedFields = [Option<Box<DynamicValue>>; 4];

#[derive(Default)]
pub(crate) struct UserAgentCache {
    entries: RwLock<HashMap<Box<str>, CachedFields>>,
}

impl UserAgentCache {
    pub(crate) fn get_or_load(&self, field: &str, user_agent: &str) -> Option<DynamicValue> {
        let field = Field::from_name(field)?;
        let slot = field as usize;
        if let Some(value) = self
            .entries
            .read()
            .get(user_agent)
            .and_then(|fields| fields[slot].as_deref())
        {
            return Some(value.clone());
        }

        // Parse outside the write lock. Another reader may fill the same slot in the meantime.
        let result = field.parse(user_agent);
        let cached = Some(Box::new(result.clone()));
        let mut entries = self.entries.write();
        if let Some(fields) = entries.get_mut(user_agent) {
            fields[slot] = cached;
        } else {
            if entries.len() == CACHE_CAPACITY {
                entries.clear();
            }
            let mut fields = [None, None, None, None];
            fields[slot] = cached;
            entries.insert(user_agent.into(), fields);
        }
        Some(result)
    }
}

#[cfg(test)]
#[path = "first_party_ua_cache_tests.rs"]
mod cache_tests;
