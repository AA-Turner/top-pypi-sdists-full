/**
 * Outbox — how the bridge hands a WhatsApp message to the AgntSpace backend.
 *
 * WhatsApp gives a linked device each message once. The bridge used to POST
 * it once and log "Backend error" when that failed, so every message that
 * arrived while the backend was not listening was lost. At startup that is
 * the normal case, not an accident: the bridge reconnects (and WhatsApp
 * delivers everything sent while the server was down) minutes before the web
 * server opens its port. Same shape as the Telegram receipt lost on
 * 2026-10-17, one hop later.
 *
 * So a message is written to a file in the outbox first and the file is
 * removed only once the backend has answered. A message is re-sent only when
 * it provably never reached the backend: the connection was never made, or
 * the backend answered 503. Anything else (a timeout after the request went
 * out, a 500) may already have been processed, and re-sending it would
 * answer the person twice, so it is reported and dropped as before.
 *
 * The reply is a second, separate step: once the backend has answered, the
 * file is rewritten as `stage: "reply"` with the answer, and removed only
 * after the reply has gone out through WhatsApp. A disconnect while the
 * backend is answering (or while sending) leaves that file, and the reply
 * goes out after the reconnect, without sending the message to the backend
 * a second time. A reply that keeps failing while connected is dropped
 * after `maxReplyAttempts`, so one bad recipient cannot block the queue.
 *
 * Files are named so that sorting them is arrival order, and survive a
 * bridge restart: a new Outbox on the same directory delivers them first.
 * Node built-ins only, so it can be tested without Baileys.
 */

import {
  mkdirSync,
  readdirSync,
  readFileSync,
  renameSync,
  unlinkSync,
  writeFileSync,
} from "fs";
import { join } from "path";

// Codes that mean the TCP connection to the backend was never established,
// so the request cannot have been read.
const CONNECT_FAILURES = new Set([
  "ECONNREFUSED",
  "ENOTFOUND",
  "EAI_AGAIN",
  "EHOSTUNREACH",
  "ENETUNREACH",
  "UND_ERR_CONNECT_TIMEOUT",
]);

function errorCodes(err) {
  const codes = [];
  const visit = (e, depth) => {
    if (!e || depth > 3) return;
    if (typeof e.code === "string") codes.push(e.code);
    if (Array.isArray(e.errors)) e.errors.forEach((x) => visit(x, depth + 1));
    visit(e.cause, depth + 1);
  };
  visit(err, 0);
  return codes;
}

/** True when a fetch error proves the request never reached the server. */
export function notDelivered(err) {
  const codes = errorCodes(err);
  return codes.length > 0 && codes.every((c) => CONNECT_FAILURES.has(c));
}

/**
 * POST one payload and classify the outcome:
 *   {status: "delivered", data}  the backend took it (2xx)
 *   {status: "retry", reason}    provably not received (no connection, 503)
 *   {status: "failed", reason}   any other answer or error: it may have been
 *                                received, so it is reported, not re-sent
 */
export async function postToBackend(url, payload, fetchImpl = fetch) {
  let res;
  try {
    res = await fetchImpl(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch (err) {
    const reason = errorCodes(err).join(",") || String(err?.message || err);
    return notDelivered(err)
      ? { status: "retry", reason }
      : { status: "failed", reason };
  }
  if (res.status === 503) return { status: "retry", reason: "HTTP 503" };
  if (!res.ok) return { status: "failed", reason: `HTTP ${res.status}` };
  let data = {};
  try {
    data = await res.json();
  } catch {
    // A non-JSON answer still means the backend took the request.
  }
  return { status: "delivered", data };
}

export class Outbox {
  /**
   * @param {object} opts
   * @param {string} opts.dir             where pending messages are kept
   * @param {(payload) => Promise<object>} opts.deliver  postToBackend-shaped
   * @param {(item, data) => Promise<void>} [opts.onDelivered] reply handling
   * @param {(msg: string) => void} [opts.log]
   * @param {number} [opts.retryBaseMs]
   * @param {number} [opts.retryMaxMs]
   * @param {number} [opts.maxReplyAttempts] failed sends, while connected,
   *   before a reply is given up on
   */
  constructor({
    dir,
    deliver,
    onDelivered = async () => {},
    log = () => {},
    retryBaseMs = 1000,
    retryMaxMs = 30000,
    maxReplyAttempts = 5,
  }) {
    this.maxReplyAttempts = maxReplyAttempts;
    this.dir = dir;
    this.deliver = deliver;
    this.onDelivered = onDelivered;
    this.log = log;
    this.retryBaseMs = retryBaseMs;
    this.retryMaxMs = retryMaxMs;
    this.paused = true;
    this.draining = null;
    this.seq = 0;
    this.timer = null;
    this.wake = null;
    this.rerun = false;
    mkdirSync(dir, { recursive: true });
  }

  /** Persist a message before anything is attempted with it. */
  enqueue(item) {
    const stamp = String(Date.now()).padStart(13, "0");
    const seq = String(this.seq++).padStart(6, "0");
    const name = `${stamp}-${seq}.json`;
    const tmp = join(this.dir, `${name}.tmp`);
    writeFileSync(tmp, JSON.stringify(item));
    renameSync(tmp, join(this.dir, name));
    this.kick();
    return name;
  }

  pending() {
    return readdirSync(this.dir)
      .filter((f) => f.endsWith(".json"))
      .sort();
  }

  /** Deliveries start (or continue) only while resumed. */
  resume() {
    this.paused = false;
    this.kick();
  }

  pause() {
    this.paused = true;
  }

  kick() {
    if (this.paused) return;
    if (this.draining) {
      // A drain that has just found the outbox empty is still "running"
      // until its promise settles; without this flag a message enqueued
      // in that gap would wait for the NEXT message to be noticed.
      this.rerun = true;
      return;
    }
    this.rerun = false;
    this.draining = this.drain().finally(() => {
      this.draining = null;
      if (this.rerun) this.kick();
    });
  }

  /** Resolves once the current drain (if any) has stopped. */
  async idle() {
    while (this.draining) await this.draining;
  }

  /** Rewrite one outbox file in place (tmp + rename, never half-written). */
  rewrite(path, item) {
    const tmp = `${path}.tmp`;
    writeFileSync(tmp, JSON.stringify(item));
    renameSync(tmp, path);
  }

  backoff(attempt) {
    const delay = Math.min(
      this.retryBaseMs * 2 ** Math.min(attempt - 1, 16),
      this.retryMaxMs
    );
    return new Promise((resolve) => {
      this.wake = resolve;
      this.timer = setTimeout(resolve, delay);
    }).finally(() => {
      this.timer = null;
      this.wake = null;
    });
  }

  async drain() {
    let attempts = 0;
    let replyAttempts = 0;
    let firstFailureAt = 0;
    while (!this.paused) {
      const [head] = this.pending();
      if (!head) return;
      const path = join(this.dir, head);
      let item;
      try {
        item = JSON.parse(readFileSync(path, "utf-8"));
      } catch (err) {
        this.log(`Outbox: unreadable ${head} (${err.message}); set aside`);
        renameSync(path, `${path}.bad`);
        continue;
      }
      if (item.stage !== "reply") {
        const outcome = await this.deliver(item.payload);
        if (outcome.status === "retry") {
          attempts++;
          if (attempts === 1) {
            firstFailureAt = Date.now();
            this.log(
              `Outbox: backend not reachable (${outcome.reason}); holding ` +
                `${this.pending().length} message(s) until it is`
            );
          }
          await this.backoff(attempts);
          continue;
        }
        if (attempts > 0) {
          this.log(
            `Outbox: backend reachable again after ` +
              `${((Date.now() - firstFailureAt) / 1000).toFixed(1)}s`
          );
          attempts = 0;
        }
        if (outcome.status === "failed") {
          unlinkSync(path);
          this.log(`Backend error: ${outcome.reason} (not re-sent: it may have been received)`);
          continue;
        }
        // The backend has it; only the reply is outstanding now, and it must
        // survive a disconnect, so record that before trying to send it.
        item = { ...item, stage: "reply", data: outcome.data || {} };
        this.rewrite(path, item);
        if (this.paused) return; // WhatsApp went away meanwhile: reply on resume
      }
      try {
        await this.onDelivered(item, item.data || {});
      } catch (err) {
        if (this.paused) {
          this.log(`Outbox: reply held until WhatsApp reconnects (${err.message})`);
          return;
        }
        replyAttempts++;
        if (replyAttempts >= this.maxReplyAttempts) {
          this.log(`Outbox: reply dropped after ${replyAttempts} failed attempts: ${err.message}`);
          unlinkSync(path);
          replyAttempts = 0;
          continue;
        }
        this.log(`Outbox: reply failed (${err.message}); retrying`);
        await this.backoff(replyAttempts);
        continue;
      }
      unlinkSync(path);
      replyAttempts = 0;
    }
  }

  /** Stop waiting between retries (shutdown, tests). */
  close() {
    this.paused = true;
    if (this.timer) clearTimeout(this.timer);
    if (this.wake) this.wake();
  }
}
