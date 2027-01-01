// extensions/shared/session_boundary.ts
import { closeSync, fsyncSync, mkdirSync, openSync, renameSync, unlinkSync, writeFileSync } from "fs";
import path from "path";
var MAX_BOUNDARY_BYTES = 16 * 1024;
var scopeKey = /* @__PURE__ */ Symbol.for("meridian.pi.session-boundary.v2");
var scope = globalThis;
function bounded(value, max) {
  return typeof value === "string" && value.length > 0 && value.length <= max && !/[\u0000-\u001f]/.test(value);
}
function validIdentity(value) {
  return !!value && bounded(value.session_id, 256) && bounded(value.session_file, 4096) && path.isAbsolute(value.session_file);
}
function reduceBoundary(record, event) {
  if (record.invalid_reason) return record;
  if (!bounded(event.reason, 64) || record.revision >= Number.MAX_SAFE_INTEGER) {
    throw new Error("Invalid Pi lifecycle event");
  }
  if (event.type === "session_start" && record.last_event?.type === "session_start" && record.last_event.reason === event.reason && event.identity && record.current?.session_id === event.identity.session_id && record.current?.session_file === event.identity.session_file) return record;
  const next = {
    ...record,
    revision: record.revision + 1,
    last_event: { type: event.type, reason: event.reason },
    quit: null
  };
  if (event.type === "session_shutdown" && event.identity === void 0) return next;
  if (event.type === "session_before_switch" && event.identity === void 0) return next;
  if (!validIdentity(event.identity)) throw new Error("Invalid Pi native identity");
  if (event.type === "session_before_switch") return next;
  if (event.type === "session_start") {
    return { ...next, initial: record.initial ?? event.identity, current: event.identity };
  }
  return { ...next, quit: event.reason === "quit" ? event.identity : null };
}
function readBoundaryCapability(env = process.env) {
  const file = env._MERIDIAN_PI_SESSION_BOUNDARY_PATH;
  const nonce = env._MERIDIAN_PI_SESSION_BOUNDARY_NONCE;
  delete env._MERIDIAN_PI_SESSION_BOUNDARY_PATH;
  delete env._MERIDIAN_PI_SESSION_BOUNDARY_NONCE;
  if (!file && !nonce) return scope[scopeKey]?.capability ?? null;
  if (!file || !path.isAbsolute(file) || !bounded(nonce, 256)) throw new Error("Invalid Pi boundary capability");
  return { path: file, launch_nonce: nonce, pid: process.pid };
}
function publisherFor(capability) {
  const prior = scope[scopeKey];
  if (prior) {
    if (JSON.stringify(prior.capability) !== JSON.stringify(capability)) {
      prior.publisher.poison("capability_mismatch");
      throw new Error("Pi boundary capability changed");
    }
    return prior.publisher;
  }
  const publisher = new SessionBoundaryPublisher(capability);
  scope[scopeKey] = { capability, publisher };
  return publisher;
}
var SessionBoundaryPublisher = class {
  constructor(capability, publish = writeBoundaryAtomic) {
    this.capability = capability;
    this.publish = publish;
    this.record = {
      v: 2,
      launch_nonce: capability.launch_nonce,
      pid: capability.pid,
      revision: 0,
      initial: null,
      current: null,
      last_event: null,
      quit: null,
      invalid_reason: null
    };
  }
  capability;
  publish;
  record;
  poisoned = false;
  observe(event) {
    if (this.poisoned) throw new Error("Pi boundary publisher poisoned");
    try {
      const next = reduceBoundary(this.record, event);
      if (next === this.record) return;
      this.record = next;
      this.publish(this.capability.path, this.record);
    } catch (error) {
      this.poison("observer_fault");
      throw error;
    }
  }
  poison(reason) {
    this.poisoned = true;
    this.record = {
      ...this.record,
      revision: this.record.revision + 1,
      invalid_reason: reason.slice(0, 64),
      quit: null
    };
    try {
      writeBoundaryAtomic(this.capability.path, this.record);
    } catch {
      try {
        unlinkSync(this.capability.path);
      } catch {
      }
    }
  }
};
function writeBoundaryAtomic(file, record) {
  const encoded = JSON.stringify(record) + "\n";
  if (Buffer.byteLength(encoded) > MAX_BOUNDARY_BYTES) throw new Error("Pi boundary size limit");
  mkdirSync(path.dirname(file), { recursive: true, mode: 448 });
  const temp = file + ".tmp-" + process.pid + "-" + Math.random().toString(16).slice(2);
  const fd = openSync(temp, "wx", 384);
  try {
    writeFileSync(fd, encoded);
    fsyncSync(fd);
  } finally {
    closeSync(fd);
  }
  renameSync(temp, file);
}

// extensions/session-boundary/src/index.ts
function sessionBoundaryExtension(pi) {
  const capability = readBoundaryCapability();
  if (!capability) throw new Error("Pi boundary extension requires a launch capability");
  const publisher = publisherFor(capability);
  const observe = (event, context) => {
    const type = event.type;
    let identity;
    try {
      const sessionFile = context.sessionManager.getSessionFile();
      if (sessionFile === void 0) throw new Error("Pi native session has no file");
      identity = {
        session_id: context.sessionManager.getSessionId(),
        session_file: sessionFile
      };
    } catch (error) {
      if (type !== "session_shutdown" || !(error instanceof Error) || !error.message.startsWith("This extension ctx is stale after session replacement or reload.")) {
        publisher.poison("identity_read_fault");
        throw error;
      }
    }
    publisher.observe({ type, reason: event.reason, identity });
  };
  pi.on("session_start", observe);
  pi.on("session_before_switch", observe);
  pi.on("session_shutdown", observe);
}
export {
  sessionBoundaryExtension as default
};
