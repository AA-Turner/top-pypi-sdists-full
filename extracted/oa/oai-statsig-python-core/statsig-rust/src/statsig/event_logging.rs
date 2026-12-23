//! Custom events, identity events, and layer exposure logging.

use super::{
    EnqueueLayerParamExpoOp, EnqueuePassthroughOp, ErrorBoundaryEvent, ExposureTrigger, HashMap,
    Layer, Statsig, StatsigErr, StatsigEventInternal, StatsigLogLineLevel, StatsigUser,
    StatsigUserInternal, TAG, Utc, Value, json, log_error_to_statsig_and_console,
};

impl Statsig {
    pub fn log_event(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);

        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
            ),
        });
    }

    pub fn log_event_with_number(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
            ),
        });
    }

    pub fn log_event_with_typed_metadata(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.log_event_with_typed_metadata_for_internal_user(
            &user_internal,
            event_name,
            value,
            metadata,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_typed_metadata_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.log_event_with_typed_metadata_and_timestamp_for_internal_user(
            user_internal,
            event_name,
            value,
            metadata,
            None,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_typed_metadata_and_timestamp_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
        timestamp_override: Option<u64>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event_with_typed_metadata_and_timestamp(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
                timestamp_override,
            ),
        });
    }

    pub fn log_event_with_number_and_typed_metadata(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.log_event_with_number_and_typed_metadata_for_internal_user(
            &user_internal,
            event_name,
            value,
            metadata,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_number_and_typed_metadata_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.log_event_with_number_and_typed_metadata_and_timestamp_for_internal_user(
            user_internal,
            event_name,
            value,
            metadata,
            None,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_number_and_typed_metadata_and_timestamp_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
        timestamp_override: Option<u64>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event_with_typed_metadata_and_timestamp(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
                timestamp_override,
            ),
        });
    }

    pub fn forward_log_line_event(
        &self,
        user: &StatsigUser,
        log_level: StatsigLogLineLevel,
        value: Option<String>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_statsig_log_line_event(
                user_internal.to_loggable(),
                log_level,
                value,
                metadata,
                None,
            ),
        });
    }

    pub fn log_layer_param_exposure_with_layer_json(
        &self,
        layer_json: String,
        parameter_name: String,
    ) {
        let _output_scope = self.output_policy.enter();
        let layer = match serde_json::from_str::<Layer>(&layer_json) {
            Ok(layer) => layer,
            Err(e) => {
                log_error_to_statsig_and_console!(
                    self.ops_stats.clone(),
                    TAG,
                    StatsigErr::ShutdownFailure(e.to_string())
                );
                return;
            }
        };

        self.log_layer_param_exposure_with_layer(layer, parameter_name);
    }

    pub fn log_layer_param_exposure_with_layer(&self, layer: Layer, parameter_name: String) {
        let _output_scope = self.output_policy.enter();
        if layer.__disable_exposure {
            self.event_logger.increment_non_exposure_checks(&layer.name);
            return;
        }

        if layer.__shared_control_exposures.is_empty() {
            self.event_logger
                .enqueue(EnqueueLayerParamExpoOp::LayerOwned(
                    Utc::now().timestamp_millis() as u64,
                    Box::new(layer),
                    parameter_name,
                    ExposureTrigger::Auto,
                ));
            return;
        }

        let exposure_time = Utc::now().timestamp_millis() as u64;
        self.event_logger.enqueue(EnqueueLayerParamExpoOp::LayerRef(
            exposure_time,
            &layer,
            parameter_name.as_str(),
            ExposureTrigger::Auto,
        ));
        for shared_control_exposure in &layer.__shared_control_exposures {
            if shared_control_exposure
                .explicit_parameters
                .contains(parameter_name.as_str())
            {
                self.event_logger
                    .enqueue(EnqueueLayerParamExpoOp::SharedControlRef(
                        exposure_time,
                        &layer,
                        parameter_name.as_str(),
                        shared_control_exposure,
                        ExposureTrigger::Auto,
                    ));
            }
        }
    }

    pub async fn flush_events(&self) {
        self.output_policy
            .scope(async {
                let _ = self.event_logger.flush_all_pending_events().await;
            })
            .await
    }

    pub fn identify(&self, user: &StatsigUser) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.identify_internal_user(&user_internal);
    }

    #[doc(hidden)]
    pub fn identify_internal_user(&self, user_internal: &StatsigUserInternal<'_, '_>) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                "statsig::identify".to_string(),
                None,
                None,
            ),
        });
    }
}
