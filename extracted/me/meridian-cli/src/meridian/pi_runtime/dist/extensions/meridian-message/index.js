// extensions/meridian-message/src/index.ts
import { chmodSync, lstatSync, mkdirSync, unlinkSync } from "fs";
import net from "net";
import path from "path";

// extensions/shared/prompt_in_flight.ts
var LIMIT_MS = 3e4;
var PromptInFlight = class {
  pending;
  inputReceived({ streamingBehavior, source }) {
    if (streamingBehavior === void 0) this.pending = { until: Date.now() + LIMIT_MS, source };
  }
  runStarted() {
    const source = this.pending?.source;
    this.pending = void 0;
    return source;
  }
  /** How much longer to hold off starting a run. 0 when no prompt is on its way. */
  msLeft() {
    return this.pending ? Math.max(0, this.pending.until - Date.now()) : 0;
  }
};

// extensions/meridian-message/src/index.ts
var CONTROL_SOCKET_ENV = "_MERIDIAN_PI_CONTROL_SOCKET";
var LAUNCH_PROMPT_ENV = "_MERIDIAN_PI_LAUNCH_PROMPT";
var MAX_REQUEST_BYTES = 16 * 1024 * 1024;
var REQUEST_READ_TIMEOUT_MS = 1e4;
var MESSAGE_TYPE = "meridian-message";
var UNSUPPORTED_SOCKET_CODES = /* @__PURE__ */ new Set(["EOPNOTSUPP", "ENOTSUP", "EPERM"]);
function formatBindError(socketPath, error) {
  const code = error.code;
  if (code && UNSUPPORTED_SOCKET_CODES.has(code)) {
    return `cannot bind control socket at ${socketPath} (${error.message}); set MERIDIAN_HOME to a local filesystem that supports Unix domain sockets`;
  }
  return error.message;
}
function refusal(error) {
  return { ok: false, kind: "refused", error };
}
function prepareSocketDirectory(directory) {
  mkdirSync(directory, { recursive: true, mode: 448 });
  const info = lstatSync(directory);
  if (!info.isDirectory() || info.uid !== process.getuid?.()) {
    throw new Error(`socket directory is not owned by the current user: ${directory}`);
  }
  chmodSync(directory, 448);
}
function unlinkIfPresent(file) {
  try {
    unlinkSync(file);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
}
var UTF8 = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
function decodeRequest(raw) {
  if (raw.length === 0) return { error: "empty request" };
  let payload;
  try {
    payload = JSON.parse(UTF8.decode(raw));
  } catch {
    return { error: "invalid JSON request" };
  }
  if (typeof payload !== "object" || payload === null || Array.isArray(payload)) {
    return { error: "request must be a JSON object" };
  }
  const { type, text } = payload;
  if (typeof type !== "string") return { error: "missing request type" };
  if (type !== "user_message") return { error: `unsupported request type: ${type}` };
  if (typeof text !== "string") return { error: "user_message requires text" };
  return { text };
}
var MessageListener = class {
  constructor(pi, socketPath) {
    this.pi = pi;
    this.socketPath = socketPath;
  }
  pi;
  socketPath;
  server = null;
  stopped = false;
  connections = /* @__PURE__ */ new Set();
  ctx = null;
  contextState = "ready";
  prompt = new PromptInFlight();
  /** Messages waiting for a prompt's run to start. Their senders have no answer yet. */
  held = /* @__PURE__ */ new Set();
  contextRewriteStarted() {
    this.contextState = "rewriting";
  }
  autoCompactionCancelled() {
    this.contextState = "interrupted";
  }
  shouldContinue(event, ctx) {
    return this.contextState === "ready" && event.outcome === "completed" && leftUnread(event, ctx);
  }
  inputReceived(event) {
    this.prompt.inputReceived(event);
  }
  runStarted() {
    this.contextState = "ready";
    this.prompt.runStarted();
    this.releaseHeld();
  }
  // A listener is single-use: Pi builds a new extension instance for every runtime.
  // onError runs once if the server fails to listen or accept.
  start(ctx, onError) {
    this.stopped = false;
    this.ctx = ctx;
    prepareSocketDirectory(path.dirname(this.socketPath));
    unlinkIfPresent(this.socketPath);
    const server = net.createServer((socket) => this.serve(socket));
    let reported = false;
    server.on("error", (error) => {
      if (reported || this.stopped || this.server !== server) return;
      reported = true;
      onError(error);
    });
    this.server = server;
    server.listen(this.socketPath);
  }
  stop() {
    this.stopped = true;
    const server = this.server;
    this.server = null;
    this.releaseHeld();
    for (const socket of this.connections) socket.destroy();
    server?.close();
    try {
      unlinkIfPresent(this.socketPath);
    } catch {
    }
  }
  serve(socket) {
    this.connections.add(socket);
    socket.on("close", () => this.connections.delete(socket));
    socket.on("error", () => {
    });
    const chunks = [];
    let size = 0;
    let finished = false;
    let received = false;
    const timer = setTimeout(
      () => finish(refusal("no request received")),
      REQUEST_READ_TIMEOUT_MS
    );
    const finish = (response) => {
      if (finished) return;
      finished = true;
      clearTimeout(timer);
      socket.end(`${JSON.stringify(response)}
`);
    };
    const handle = (raw) => {
      received = true;
      const request = decodeRequest(raw);
      if ("error" in request) {
        finish(refusal(request.error));
        return;
      }
      clearTimeout(timer);
      const deliver = () => finish(this.deliver(request.text));
      const delay = this.prompt.msLeft();
      if (!delay) return deliver();
      const release = (expired = false) => {
        clearTimeout(deadline);
        this.held.delete(release);
        if (expired && this.prompt.msLeft() > 0) finish(refusal("Pi is still starting a prompt; send the message again"));
        else deliver();
      };
      const deadline = setTimeout(() => release(true), delay);
      this.held.add(release);
    };
    socket.on("data", (chunk) => {
      if (finished || received) return;
      const newline = chunk.indexOf(10);
      chunks.push(newline === -1 ? chunk : chunk.subarray(0, newline));
      size += chunks[chunks.length - 1].length;
      if (size > MAX_REQUEST_BYTES) {
        finish(refusal(`message is over the ${MAX_REQUEST_BYTES / (1024 * 1024)} MiB limit`));
      } else if (newline !== -1) {
        handle(Buffer.concat(chunks));
      }
    });
    socket.on("end", () => {
      if (!finished && !received) handle(Buffer.concat(chunks));
    });
    socket.on("close", () => clearTimeout(timer));
  }
  releaseHeld() {
    for (const release of this.held) release();
  }
  deliver(text) {
    if (this.stopped || !this.ctx) return refusal("the Pi session closed before it took the message");
    const idle = this.ctx.isIdle();
    if (idle) this.contextState = "ready";
    if (this.contextState === "rewriting") {
      return refusal("Pi is compacting its context or changing branches; send the message again once it finishes");
    }
    this.pi.sendMessage(
      { customType: MESSAGE_TYPE, content: text, display: true },
      { triggerTurn: idle }
    );
    return { ok: true, delivery: "posted" };
  }
};
function leftUnread(event, ctx) {
  if (event.context.pendingMessages.some((message) => message.role === "custom" && message.customType === MESSAGE_TYPE)) {
    return true;
  }
  const last = ctx.sessionManager.getBranch().findLast((entry) => entry.type === "message" && entry.message.role === "assistant" || entry.type === "custom_message" && entry.customType === MESSAGE_TYPE);
  return last?.type === "custom_message";
}
function meridianMessageExtension(pi) {
  const socketPath = process.env[CONTROL_SOCKET_ENV]?.trim();
  if (!socketPath) return;
  const listener = new MessageListener(pi, socketPath);
  let cancelPendingBind = null;
  const bind = (ctx) => {
    const off = (message) => ctx.ui.notify(`Meridian messaging is off: ${message}`, "warning");
    try {
      listener.start(ctx, (error) => off(formatBindError(socketPath, error)));
    } catch (error) {
      off(formatBindError(socketPath, error));
    }
  };
  pi.on("session_start", (event, ctx) => {
    if (ctx.mode !== "tui") return;
    if (event.reason === "startup" && process.env[LAUNCH_PROMPT_ENV]) {
      const unsubscribe = pi.on("agent_start", (_event, agentCtx) => {
        unsubscribe();
        cancelPendingBind = null;
        bind(agentCtx);
      });
      cancelPendingBind = unsubscribe;
    } else {
      bind(ctx);
    }
  });
  pi.on("input", (event) => listener.inputReceived(event));
  pi.on("agent_start", () => listener.runStarted());
  pi.on("agent_before_settle", (event, ctx) => listener.shouldContinue(event, ctx) ? { continue: true } : void 0);
  pi.on("session_before_compact", (event) => {
    if (event.reason === "manual") listener.contextRewriteStarted();
  });
  pi.on("session_compact_failed", (event) => {
    if (event.aborted && event.reason !== "manual") listener.autoCompactionCancelled();
  });
  pi.on("session_before_tree", () => listener.contextRewriteStarted());
  pi.on("session_shutdown", () => {
    cancelPendingBind?.();
    listener.stop();
  });
}
export {
  meridianMessageExtension as default
};
