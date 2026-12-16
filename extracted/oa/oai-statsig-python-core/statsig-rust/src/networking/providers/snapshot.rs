use super::{ReqwestTransport, with_response_headers};
use crate::StatsigErr;
use crate::id_list_snapshot::{MAX_IMAGE_BYTES, MEDIA_TYPE, V1_COUNT_BYTES};
use crate::networking::{HttpMethod, NetworkRequest, ResponseData};
use sha2::{Digest, Sha256};
use std::io::{self, Seek, Write};
use tokio::sync::Semaphore;

// Share room for one maximum-size image across active downloads. Spill on
// contention without queuing a getter behind another list.
pub(super) static BUFFER_BUDGET: Semaphore = Semaphore::const_new(MAX_IMAGE_BYTES);

pub(super) fn snapshot_length(
    request: NetworkRequest<'_>,
    status: reqwest::StatusCode,
    headers: &reqwest::header::HeaderMap,
) -> Option<usize> {
    if !request.disable_redirects
        || *request.method != HttpMethod::GET
        || request.args.headers.as_ref()?.get("Accept")? != MEDIA_TYPE
    {
        return None;
    }
    response_length(status, headers)
}

fn response_length(
    status: reqwest::StatusCode,
    headers: &reqwest::header::HeaderMap,
) -> Option<usize> {
    use reqwest::header::*;
    let mut types = headers.get_all(CONTENT_TYPE).iter();
    let mut encodings = headers.get_all(CONTENT_ENCODING).iter();
    if status != reqwest::StatusCode::OK
        || types.next()? != MEDIA_TYPE
        || types.next().is_some()
        || encodings
            .next()
            .is_some_and(|value| !value.as_bytes().eq_ignore_ascii_case(b"identity"))
        || encodings.next().is_some()
        || headers.contains_key(CONTENT_RANGE)
        || headers.contains_key(TRANSFER_ENCODING)
    {
        return None;
    }
    let mut lengths = headers.get_all(CONTENT_LENGTH).iter();
    let value = lengths.next()?.to_str().ok()?;
    if lengths.next().is_some() || !value.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let length = value.parse().ok()?;
    (V1_COUNT_BYTES..=MAX_IMAGE_BYTES)
        .contains(&length)
        .then_some(length)
}

pub(super) async fn collect_snapshot(
    mut response: reqwest::Response,
    length: usize,
    budget: &'static Semaphore,
    can_spill: bool,
) -> Result<ResponseData, StatsigErr> {
    let snapshot = if let Ok(reservation) = budget.try_acquire_many(length as u32) {
        let mut bytes = Vec::new();
        bytes
            .try_reserve_exact(length)
            .map_err(|err| StatsigErr::SerializationError(err.to_string()))?;
        let digest = hash_into(&mut response, length, &mut bytes).await?;
        ResponseData::buffered_snapshot(bytes, digest, reservation)
    } else if can_spill {
        let mut file = tempfile::tempfile().map_err(file_error)?;
        let digest = hash_into(&mut response, length, &mut file).await?;
        file.rewind().map_err(file_error)?;
        ResponseData::spilled_snapshot(file, length, digest)
    } else {
        return ReqwestTransport::write_unlimited_response_to_in_memory_buffer(response).await;
    };
    Ok(with_response_headers(
        snapshot,
        std::mem::take(response.headers_mut()),
    ))
}

fn file_error(err: io::Error) -> StatsigErr {
    StatsigErr::FileError(err.to_string())
}

async fn hash_into(
    response: &mut reqwest::Response,
    mut remaining: usize,
    writer: &mut impl Write,
) -> Result<[u8; 32], StatsigErr> {
    let mismatch = || StatsigErr::SerializationError("Invalid EF snapshot length".into());
    let mut hash = Sha256::new();
    while let Some(chunk) = response
        .chunk()
        .await
        .map_err(|e| StatsigErr::SerializationError(e.to_string()))?
    {
        remaining = remaining.checked_sub(chunk.len()).ok_or_else(mismatch)?;
        hash.update(&chunk);
        writer.write_all(&chunk).map_err(file_error)?;
    }
    if remaining != 0 {
        return Err(mismatch());
    }
    Ok(hash.finalize().into())
}

#[cfg(test)]
#[path = "../__tests__/snapshot_buffer_tests.rs"]
mod tests;
