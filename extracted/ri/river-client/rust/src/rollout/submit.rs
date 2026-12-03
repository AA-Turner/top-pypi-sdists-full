//! Connections and call slots for SubmitSamplingBatch.
//!
//! Calls past a connection's HTTP/2 stream limit (200 on River's api-server)
//! would wait inside the channel, and that wait would count against their
//! deadline; the server's own capacity is its database pool, which more calls
//! only queue on. So each connection carries at most `PER_CONNECTION` calls,
//! and a submission waits for a slot before its attempt's deadline starts.
//! Each connection is its own TCP connection, which a ClusterIP service gives
//! to one api-server replica, so `CONNECTIONS` reach both replicas of a
//! two-replica service.

use std::sync::Arc;
use std::sync::OnceLock;
use std::sync::atomic::AtomicBool;

use bytes::Bytes;
use parking_lot::Mutex;
use prost::Message;
use tokio::sync::{OwnedSemaphorePermit, Semaphore};
use tonic::Status;

use crate::pb::river::api::v1 as pb;
use crate::rollout::config;
use crate::rollout::transport::{self, Error};

pub const PER_CONNECTION: usize = 32;
pub const CONNECTIONS: usize = 2;

/// One submission connection: its channel, opened on first use, and whether
/// its server advertised latest-snapshot sampling.
#[derive(Default)]
pub struct Connection {
    channel: OnceLock<tonic::transport::Channel>,
    pub latest_snapshot_capable: AtomicBool,
}

impl Connection {
    pub fn channel(&self, endpoint: &config::Endpoint) -> Result<tonic::transport::Channel, Error> {
        if let Some(channel) = self.channel.get() {
            return Ok(channel.clone());
        }
        let channel = transport::channel(endpoint, None)?;
        Ok(self.channel.get_or_init(|| channel).clone())
    }
}

pub struct Pool {
    connections: Vec<Connection>,
    calls: Mutex<Vec<usize>>,
    permits: Arc<Semaphore>,
}

/// A call slot on one connection, released when dropped.
pub struct Slot<'a> {
    pool: &'a Pool,
    pub index: usize,
    _permit: OwnedSemaphorePermit,
}

impl Pool {
    pub fn new(connections: usize, per_connection: usize) -> Self {
        Self {
            connections: (0..connections).map(|_| Connection::default()).collect(),
            calls: Mutex::new(vec![0; connections]),
            permits: Arc::new(Semaphore::new(connections * per_connection)),
        }
    }

    /// A slot on the least busy connection, waiting while every one is full.
    /// With as many permits as slots, the least busy connection always has a
    /// free one.
    pub async fn acquire(&self) -> Slot<'_> {
        let permit = self
            .permits
            .clone()
            .acquire_owned()
            .await
            .expect("the submission semaphore is never closed");
        let mut calls = self.calls.lock();
        let index = (0..calls.len())
            .min_by_key(|&index| calls[index])
            .expect("at least one connection");
        calls[index] += 1;
        Slot {
            pool: self,
            index,
            _permit: permit,
        }
    }

    pub fn connection(&self, index: usize) -> &Connection {
        &self.connections[index]
    }

    #[cfg(test)]
    fn calls(&self) -> Vec<usize> {
        self.calls.lock().clone()
    }
}

impl Drop for Slot<'_> {
    fn drop(&mut self) {
        self.pool.calls.lock()[self.index] -= 1;
    }
}

/// The request IDs a SubmitSamplingBatch reply acknowledges. A reply that
/// does not decode is a lost acknowledgement (`DATA_LOSS`): the server may
/// have admitted the batch, so the same envelope is sent again under its
/// idempotency key, as after a deadline.
pub fn acknowledgement(reply: Bytes) -> Result<Vec<String>, Status> {
    pb::SubmitSamplingBatchResponse::decode(reply)
        .map(|response| response.request_ids)
        .map_err(|error| Status::data_loss(format!("undecodable acknowledgement: {error}")))
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use super::*;

    #[tokio::test]
    async fn calls_spread_over_connections_and_wait_for_a_free_slot() {
        let pool = Arc::new(Pool::new(2, 3));
        let mut held = Vec::new();
        for _ in 0..6 {
            held.push(pool.acquire().await);
        }
        assert_eq!(pool.calls(), vec![3, 3]);
        let waiting = {
            let pool = pool.clone();
            tokio::spawn(async move {
                let slot = pool.acquire().await;
                slot.index
            })
        };
        tokio::time::sleep(Duration::from_millis(50)).await;
        assert!(
            !waiting.is_finished(),
            "a full pool must not hand out a slot"
        );
        let released = held.iter().position(|slot| slot.index == 1).unwrap();
        held.remove(released);
        let index = tokio::time::timeout(Duration::from_secs(5), waiting)
            .await
            .expect("a freed slot is handed out")
            .unwrap();
        assert_eq!(index, 1);
        drop(held);
        assert_eq!(pool.calls(), vec![0, 0]);
    }

    #[tokio::test]
    async fn a_slot_goes_to_the_least_busy_connection() {
        let pool = Pool::new(2, 4);
        let first = pool.acquire().await;
        let second = pool.acquire().await;
        assert_ne!(first.index, second.index);
        drop(first);
        let third = pool.acquire().await;
        assert_ne!(third.index, second.index);
    }

    #[test]
    fn an_undecodable_acknowledgement_is_data_loss() {
        let error = acknowledgement(Bytes::from_static(b"\xff\xff\xff")).unwrap_err();
        assert_eq!(error.code(), tonic::Code::DataLoss);
        assert!(transport::retry_submission(error.code()));
        let ids = vec!["a".to_owned(), "b".to_owned()];
        let reply = pb::SubmitSamplingBatchResponse {
            request_ids: ids.clone(),
        };
        assert_eq!(acknowledgement(reply.encode_to_vec().into()).unwrap(), ids);
    }
}
