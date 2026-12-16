use std::cell::Cell;

/// Optional behavior for parsing config-spec responses.
///
/// The default preserves the existing generic parse path. Callers that build
/// live client overlays can explicitly preserve `session_update_mode`.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct SpecsResponseParseOptions {
    preserve_session_update_mode: bool,
    skip_unhydrated_dynamic_configs_for_preload: bool,
    strict_full: bool,
    defer_lazy_dynamic_configs: bool,
}

impl Default for SpecsResponseParseOptions {
    fn default() -> Self {
        Self::DEFAULT
    }
}

impl SpecsResponseParseOptions {
    const DEFAULT: Self = Self {
        preserve_session_update_mode: false,
        skip_unhydrated_dynamic_configs_for_preload: false,
        strict_full: false,
        defer_lazy_dynamic_configs: false,
    };

    pub(crate) const fn with_lazy_dynamic_configs(mut self, enabled: bool) -> Self {
        self.defer_lazy_dynamic_configs = enabled;
        self
    }

    pub(crate) const fn should_defer_lazy_dynamic_configs(self) -> bool {
        self.defer_lazy_dynamic_configs
    }

    pub const fn preserving_session_update_mode() -> Self {
        Self {
            preserve_session_update_mode: true,
            ..Self::DEFAULT
        }
    }

    pub(crate) const fn for_store(preserve_session_update_mode: bool) -> Self {
        Self {
            preserve_session_update_mode,
            ..Self::DEFAULT
        }
    }

    /// Only the raw-byte shared preloader may omit remote-backed dynamic
    /// configs. Live SDK decoding still requires their values to be hydrated.
    pub(crate) fn for_shared_preload() -> Self {
        Self {
            skip_unhydrated_dynamic_configs_for_preload: true,
            ..Self::DEFAULT
        }
    }

    pub(crate) fn for_full_snapshot() -> Self {
        Self {
            strict_full: true,
            ..Self::preserving_session_update_mode()
        }
    }

    pub(crate) const fn is_strict_full(self) -> bool {
        self.strict_full
    }

    pub(crate) const fn should_preserve_session_update_mode(self) -> bool {
        self.preserve_session_update_mode
    }

    pub(crate) const fn should_skip_unhydrated_dynamic_configs_for_preload(self) -> bool {
        self.skip_unhydrated_dynamic_configs_for_preload
    }
}

thread_local! {
    static CURRENT_PARSE_OPTIONS: Cell<SpecsResponseParseOptions> =
        const { Cell::new(SpecsResponseParseOptions::DEFAULT) };
}

struct ParseOptionsGuard {
    previous: SpecsResponseParseOptions,
}

impl Drop for ParseOptionsGuard {
    fn drop(&mut self) {
        CURRENT_PARSE_OPTIONS.with(|options| options.set(self.previous));
    }
}

pub(crate) fn with_parse_options<T>(
    options: SpecsResponseParseOptions,
    callback: impl FnOnce() -> T,
) -> T {
    let previous = CURRENT_PARSE_OPTIONS.with(|current| current.replace(options));
    let _guard = ParseOptionsGuard { previous };
    callback()
}

pub(crate) fn should_defer_lazy_dynamic_configs() -> bool {
    CURRENT_PARSE_OPTIONS
        .with(Cell::get)
        .should_defer_lazy_dynamic_configs()
}

pub(crate) fn is_strict_full() -> bool {
    CURRENT_PARSE_OPTIONS.with(Cell::get).is_strict_full()
}

pub(crate) fn should_preserve_session_update_mode() -> bool {
    CURRENT_PARSE_OPTIONS
        .with(Cell::get)
        .should_preserve_session_update_mode()
}

pub(crate) fn should_skip_unhydrated_dynamic_configs_for_preload() -> bool {
    CURRENT_PARSE_OPTIONS
        .with(Cell::get)
        .should_skip_unhydrated_dynamic_configs_for_preload()
}

#[cfg(test)]
mod tests {
    use super::{
        SpecsResponseParseOptions, should_preserve_session_update_mode, with_parse_options,
    };

    #[test]
    fn scoped_options_restore_after_parse() {
        assert!(!should_preserve_session_update_mode());

        with_parse_options(
            SpecsResponseParseOptions::preserving_session_update_mode(),
            || {
                assert!(should_preserve_session_update_mode());
            },
        );

        assert!(!should_preserve_session_update_mode());
    }

    #[test]
    fn nested_scoped_options_restore_previous_value() {
        with_parse_options(
            SpecsResponseParseOptions::preserving_session_update_mode(),
            || {
                assert!(should_preserve_session_update_mode());

                with_parse_options(SpecsResponseParseOptions::default(), || {
                    assert!(!should_preserve_session_update_mode());
                });

                assert!(should_preserve_session_update_mode());
            },
        );

        assert!(!should_preserve_session_update_mode());
    }
}
