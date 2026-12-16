use super::{
    NetworkResponse, SpecsInfo, SpecsRequestKind, SpecsSyncTrigger, StatsigHttpSpecsAdapter,
    config_specs_url,
};
use crate::StatsigErr;
use crate::networking::retry::{PrimaryOutcome, RetryDecision};
use crate::networking::{HttpMethod, NetworkError, ReadKind, RequestArgs, Response, api_from_url};
use std::future::Future;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum GrpcRecoveryKind {
    DeltaOnly,
    Compatibility,
}

pub(crate) enum GrpcRecoveryResponse {
    Data(Box<NetworkResponse>),
    TemporaryUnavailable,
    ResyncRequired,
}

impl StatsigHttpSpecsAdapter {
    /// Reading and installing the initial snapshot share one startup retry budget.
    pub(crate) async fn bootstrap_full<T, F>(
        &self,
        limit: u64,
        install: impl Fn(NetworkResponse) -> F,
    ) -> Result<T, StatsigErr>
    where
        F: Future<Output = Result<T, StatsigErr>>,
    {
        let attempt = |fallback: bool, index| {
            let install = &install;
            async move {
                let mut args = self
                    .build_request_args(
                        &SpecsInfo::empty(),
                        SpecsSyncTrigger::Initial,
                        true,
                        SpecsRequestKind::Full,
                    )
                    .expect("a full request does not require a cursor");
                if fallback {
                    self.network.log_fallback("config_specs", true);
                    args.url = config_specs_url(self.fallback_url.as_deref().unwrap());
                }
                let (url, response) = self
                    .bounded_get(args, limit, ReadKind::Specs, index)
                    .await?;
                install(recovery_data(url, response, false)?).await
            }
        };
        let policy = self.foreground_retry_policy;
        let executor = self.network.retry_executor(policy);
        self.output_policy
            .scope(executor.run(
                attempt,
                |error| self.network.read_retry_decision(error, policy.attempts),
                |outcome| outcome == PrimaryOutcome::Exhausted && self.fallback_url.is_some(),
                || StatsigErr::NetworkError(NetworkError::ShutdownError(self.specs_url.clone())),
            ))
            .await
    }

    pub(crate) async fn fetch_recovery_once(
        &self,
        basis: &SpecsInfo,
        kind: GrpcRecoveryKind,
        limit: u64,
    ) -> Result<GrpcRecoveryResponse, StatsigErr> {
        let direct = kind == GrpcRecoveryKind::DeltaOnly;
        if direct
            && (basis.lcut.unwrap_or(0) == 0 || basis.checksum.as_deref().is_none_or(str::is_empty))
        {
            return Err(recovery_error(
                "Delta recovery requires a committed LCUT and checksum",
            ));
        }
        let request = if direct {
            SpecsRequestKind::DeltaOnly
        } else {
            SpecsRequestKind::Full
        };
        let Some(mut args) =
            self.build_request_args(basis, SpecsSyncTrigger::Background, true, request)
        else {
            return Ok(GrpcRecoveryResponse::ResyncRequired);
        };
        // The stream loop owns retries. Report a terminal error on this attempt.
        args.retries = 0;
        let executor = self.network.retry_executor(self.background_retry_policy);
        let (url, response) = self
            .output_policy
            .scope(executor.run(
                |_, index| self.bounded_get(args.clone(), limit, ReadKind::SpecsRecovery, index),
                |_| RetryDecision::Stop,
                |_| false,
                || StatsigErr::NetworkError(NetworkError::ShutdownError(self.specs_url.clone())),
            ))
            .await?;
        match response.status_code {
            Some(204) => Ok(GrpcRecoveryResponse::TemporaryUnavailable),
            Some(410) if direct => Ok(GrpcRecoveryResponse::ResyncRequired),
            _ => Ok(GrpcRecoveryResponse::Data(Box::new(recovery_data(
                url, response, direct,
            )?))),
        }
    }

    async fn bounded_get(
        &self,
        mut args: RequestArgs,
        limit: u64,
        kind: ReadKind,
        index: u32,
    ) -> Result<(String, Response), StatsigErr> {
        if limit == 0 {
            return Err(recovery_error("Recovery response limit must be positive"));
        }
        args.url = recovery_url(&args.url, args.deltas_enabled)?;
        let url = args.url.clone();
        let response = self
            .network
            .request_once(HttpMethod::GET, args, Some(limit), true, kind, index)
            .await
            .map_err(StatsigErr::NetworkError)?;
        Ok((url, response))
    }
}

fn recovery_data(
    request_url: String,
    response: Response,
    requested_deltas: bool,
) -> Result<NetworkResponse, StatsigErr> {
    if response.status_code == Some(204) {
        return Err(StatsigErr::NetworkError(NetworkError::RequestFailed(
            request_url,
            response.status_code,
            "HTTP bootstrap requires a snapshot".into(),
        )));
    }
    if response.status_code != Some(200) {
        return Err(StatsigErr::NetworkError(NetworkError::RequestNotRetryable(
            request_url,
            response.status_code,
            "Unexpected recovery response status".to_string(),
        )));
    }
    let data = response.data.ok_or_else(|| {
        StatsigErr::NetworkError(NetworkError::RequestFailed(
            request_url.clone(),
            response.status_code,
            "No data in recovery response".to_string(),
        ))
    })?;
    Ok(NetworkResponse {
        data,
        loggable_api: api_from_url(&request_url),
        requested_deltas,
        request_url,
    })
}

fn recovery_error(message: &str) -> StatsigErr {
    StatsigErr::GrpcError(message.to_string())
}

fn recovery_url(configured_url: &str, direct: bool) -> Result<String, StatsigErr> {
    let mut url = url::Url::parse(configured_url)
        .map_err(|_| recovery_error("Invalid configured recovery URL"))?;
    if !matches!(url.scheme(), "http" | "https")
        || !url.username().is_empty()
        || url.password().is_some()
        || url.query().is_some()
        || url.fragment().is_some()
    {
        return Err(recovery_error("Unsupported configured recovery URL"));
    }
    if !direct {
        return Ok(url.to_string());
    }

    let mut segments: Vec<_> = url.path().split('/').collect();
    let Some(index) = segments
        .iter()
        .position(|&segment| segment == "download_config_specs")
    else {
        return Err(recovery_error(
            "Delta recovery requires a configured DCS endpoint",
        ));
    };
    if index == 0 || !matches!(segments[index - 1], "v1" | "v2") {
        return Err(recovery_error(
            "Delta recovery requires a versioned DCS endpoint",
        ));
    }
    segments[index - 1] = "v2";
    segments[index] = "download_config_specs_deltas";
    let path = segments.join("/");
    url.set_path(&path);
    Ok(url.to_string())
}

#[cfg(test)]
#[path = "__tests__/grpc_delta_http_tests.rs"]
mod tests;
