//! Client initialization response formatting.

use super::{
    ClientInitResponseOptions, ErrorBoundaryEvent, GCIRFormatter, GCIRResponseFormat,
    InitializeEvaluationsResponse, InitializeResponse, InitializeV2Response, Serialize, Statsig,
    StatsigErr, StatsigUser, StatsigUserInternal, TAG, log_error_to_statsig_and_console,
};

impl Statsig {
    pub fn get_client_init_response(&self, user: &StatsigUser) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        self.get_client_init_response_with_options(user, &ClientInitResponseOptions::default())
    }

    pub fn get_client_init_response_with_options(
        &self,
        user: &StatsigUser,
        options: &ClientInitResponseOptions,
    ) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.get_client_init_response_with_options_for_internal_user(&user_internal, options)
    }

    #[doc(hidden)]
    pub fn get_client_init_response_with_options_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        options: &ClientInitResponseOptions,
    ) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        let data = self.spec_store.load_data();
        let plan = data.gcir_evaluation_plan(&self.hashing);

        let mut context = self.create_gcir_eval_context(user_internal, &data, options);
        // Capture freshness before a concurrent lazy load can finish after its
        // config was omitted from this response.
        let response_lcut = data.bootstrap_lcut();

        match GCIRFormatter::generate_v1_format_with_plan(&mut context, options, plan) {
            Ok(mut response) => {
                if response.has_updates {
                    response.time = response_lcut;
                }
                response
            }
            Err(e) => {
                log_error_to_statsig_and_console!(
                    &self.ops_stats,
                    TAG,
                    StatsigErr::GCIRError(e.to_string())
                );
                InitializeResponse::blank(user_internal.with_snapshot(&data.snapshot))
            }
        }
    }

    pub fn get_client_init_response_as_string(&self, user: &StatsigUser) -> String {
        let _output_scope = self.output_policy.enter();
        serde_json::to_string(&self.get_client_init_response(user)).unwrap_or_default()
    }

    pub fn get_client_init_response_with_options_as_string(
        &self,
        user: &StatsigUser,
        options: &ClientInitResponseOptions,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.get_client_init_response_with_options_as_string_for_internal_user(
            &user_internal,
            options,
        )
    }

    #[doc(hidden)]
    pub fn get_client_init_response_with_options_as_string_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        options: &ClientInitResponseOptions,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        let data = self.spec_store.load_data();

        let mut context = self.create_gcir_eval_context(user_internal, &data, options);
        let response_lcut = data.bootstrap_lcut();

        match options.response_format {
            Some(GCIRResponseFormat::InitializeWithSecondaryExposureMapping) => self
                .stringify_gcir_response(
                    GCIRFormatter::generate_v2_format(&mut context, options).map(|mut response| {
                        if response.has_updates {
                            response.time = response_lcut;
                        }
                        response
                    }),
                    || {
                        InitializeEvaluationsResponse::blank(
                            user_internal.with_snapshot(&data.snapshot),
                        )
                    },
                ),
            Some(GCIRResponseFormat::InitializeV2) => self.stringify_gcir_response(
                GCIRFormatter::generate_init_v2_format(&mut context, options).map(
                    |mut response| {
                        if response.has_updates {
                            response.time = response_lcut;
                        }
                        response
                    },
                ),
                || InitializeV2Response::blank(user_internal.with_snapshot(&data.snapshot)),
            ),
            _ => {
                let plan = data.gcir_evaluation_plan(&self.hashing);

                self.stringify_gcir_response(
                    GCIRFormatter::generate_v1_format_with_plan(&mut context, options, plan).map(
                        |mut response| {
                            if response.has_updates {
                                response.time = response_lcut;
                            }
                            response
                        },
                    ),
                    || InitializeResponse::blank(user_internal.with_snapshot(&data.snapshot)),
                )
            }
        }
    }

    pub(super) fn stringify_gcir_response<T: Serialize>(
        &self,
        input: Result<T, StatsigErr>,
        fallback: impl FnOnce() -> T,
    ) -> String {
        match input {
            Ok(value) => serde_json::to_string(&value).unwrap_or_default(),
            Err(e) => {
                log_error_to_statsig_and_console!(
                    &self.ops_stats,
                    TAG,
                    StatsigErr::GCIRError(e.to_string())
                );
                serde_json::to_string(&fallback()).unwrap_or_default()
            }
        }
    }
}
