// extensions/shared/json_file.ts
import { mkdir, readFile, rename, writeFile } from "fs/promises";
import path from "path";
async function readPrivateJson(filePath) {
  try {
    return JSON.parse(await readFile(filePath, "utf8"));
  } catch (error) {
    if (error.code === "ENOENT") return void 0;
    throw error;
  }
}

// extensions/shared/pi_state_paths.ts
import os from "os";
import path2 from "path";
function resolveStateRoot() {
  const explicit = process.env._MERIDIAN_PI_STATE_DIR?.trim();
  if (explicit) {
    return explicit;
  }
  const home = process.env.HOME?.trim();
  if (home) {
    return path2.join(home, ".meridian", "meridian-pi", "state");
  }
  return path2.join(os.homedir(), ".meridian", "meridian-pi", "state");
}
function currentSpawnIdFromEnv() {
  return process.env.MERIDIAN_SPAWN_ID?.trim() || "unknown";
}
function resolvePiBashDir(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolveStateRoot(), "pi-bash", spawnId);
}
function resolveBashRecordsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "bash-records.json");
}

// extensions/shared/schemas.ts
import { Type } from "typebox";
import { Value } from "typebox/value";
var BashRecordsFileSchema = Type.Object({
  v: Type.Literal(1),
  spawn_id: Type.String(),
  updated_at_ms: Type.Number(),
  runtime_error: Type.Optional(Type.String()),
  records: Type.Record(Type.String(), Type.Object({
    bash_id: Type.String(),
    command: Type.String(),
    cwd: Type.String(),
    pid: Type.Union([Type.Integer({ minimum: 1 }), Type.Null()]),
    status: Type.Union([Type.Literal("running"), Type.Literal("exited"), Type.Literal("killed"), Type.Literal("timed_out")]),
    is_background: Type.Boolean(),
    is_tracked: Type.Boolean(),
    exit_code: Type.Union([Type.Integer(), Type.Null()]),
    started_at_ms: Type.Number(),
    ended_at_ms: Type.Union([Type.Number(), Type.Null()]),
    log_path: Type.String(),
    stdout_log_path: Type.String(),
    stderr_log_path: Type.String(),
    log_bytes: Type.Integer({ minimum: 0 }),
    timeout_min: Type.Number(),
    ping_sent_at_ms: Type.Optional(Type.Union([Type.Number(), Type.Null()])),
    notification_consumed_at_ms: Type.Optional(Type.Union([Type.Number(), Type.Null()])),
    execution_error: Type.Optional(Type.String())
  }))
});
function parseBashRecordsFile(value) {
  if (!Value.Check(BashRecordsFileSchema, value)) return null;
  if (!Number.isFinite(value.updated_at_ms)) return null;
  for (const [id, record] of Object.entries(value.records)) {
    if (record.bash_id !== id) return null;
    if ([
      record.started_at_ms,
      record.ended_at_ms,
      record.ping_sent_at_ms,
      record.timeout_min,
      record.notification_consumed_at_ms
    ].some((n) => n != null && !Number.isFinite(n))) return null;
  }
  return value;
}
function isTrackedBackground(record) {
  return record.is_background && record.is_tracked;
}
var SpawnStateFileSchema = Type.Object({
  id: Type.String(),
  parent_id: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  model: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  agent: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  status: Type.String(),
  started_at: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  terminal: Type.Union([
    Type.Object({
      // Terminal status lives ONLY at the top level; `terminal` presence is
      // the completion discriminant. Vocabulary is owned by Meridian, not Pi.
      exit_code: Type.Number(),
      finished_at: Type.String(),
      published_at: Type.String(),
      duration_secs: Type.Optional(Type.Union([Type.Number(), Type.Null()])),
      total_cost_usd: Type.Optional(Type.Union([Type.Number(), Type.Null()])),
      error: Type.Optional(Type.Union([Type.String(), Type.Null()]))
    }),
    Type.Null()
  ]),
  originating_bash_id: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  // Only a background child is owed back: a launcher that waited saw the result.
  launch_mode: Type.Optional(Type.Union([Type.String(), Type.Null()])),
  // State v4: which launch the flat row describes. Absent on a v3 row (launch 1, top level).
  launch: Type.Optional(Type.Object({ n: Type.Number() })),
  // State v4: background launches a continue moved past while still owed. Their rows are the archives.
  owed_launches: Type.Optional(Type.Array(Type.Object({ n: Type.Number(), parent_id: Type.String() }))),
  // State v4: durations of the launches before the current one. A spawn's duration is this plus the current launch's.
  prior_usage: Type.Optional(Type.Object({ duration_secs: Type.Optional(Type.Number()) }))
});

// extensions/shared/bash_records.ts
async function readBashRecords(spawnId = currentSpawnIdFromEnv(), filePath = resolveBashRecordsPath(spawnId)) {
  const value = await readPrivateJson(filePath);
  if (value === void 0) {
    return { v: 1, spawn_id: spawnId, updated_at_ms: 0, records: {} };
  }
  const file = parseBashRecordsFile(value);
  if (!file || file.spawn_id !== spawnId || file.runtime_error) {
    throw new Error("invalid or unresolved bash evidence");
  }
  return file;
}

// extensions/shared/meridian_cli.ts
import { spawn } from "child_process";
async function runMeridianCommand(args, timeoutMs = 8e3, signal) {
  return await new Promise((resolve) => {
    let stdout = "";
    let stderr = "";
    let errorMessage;
    let finished = false;
    const child = spawn("meridian", args, {
      stdio: ["ignore", "pipe", "pipe"],
      env: process.env
    });
    const finalize = () => {
      if (finished) {
        return;
      }
      finished = true;
      resolve({
        stdout,
        stderr,
        exitCode: child.exitCode,
        ...errorMessage ? { error: errorMessage } : {}
      });
    };
    const timer = setTimeout(() => {
      errorMessage = `meridian ${args.join(" ")} timed out after ${timeoutMs}ms`;
      try {
        child.kill("SIGTERM");
      } catch {
      }
      finalize();
    }, Math.max(1, timeoutMs));
    child.stdout?.setEncoding("utf-8");
    child.stdout?.on("data", (chunk) => {
      stdout += typeof chunk === "string" ? chunk : chunk.toString("utf-8");
    });
    child.stderr?.setEncoding("utf-8");
    child.stderr?.on("data", (chunk) => {
      stderr += typeof chunk === "string" ? chunk : chunk.toString("utf-8");
    });
    child.once("close", () => {
      clearTimeout(timer);
      finalize();
    });
    child.once("error", (error) => {
      errorMessage = error.message;
      clearTimeout(timer);
      finalize();
    });
    const abort = () => {
      errorMessage = `meridian ${args.join(" ")} aborted`;
      clearTimeout(timer);
      child.kill("SIGTERM");
      finalize();
    };
    if (signal?.aborted) abort();
    else signal?.addEventListener("abort", abort, { once: true });
    child.once("close", () => signal?.removeEventListener("abort", abort));
  });
}

// extensions/meridian-idle/src/index.ts
var STAGES = ["push", "warn"];
var MAX_TIMER_DELAY_MS = 2147483647;
var EXCERPT_CHAR_CAP = 4e3;
var BACKGROUND_TASK_LIMIT = 16;
var BACKGROUND_COMMAND_CHAR_CAP = 512;
function capExcerpt(value) {
  const capped = value.slice(0, EXCERPT_CHAR_CAP);
  return capped ? capped : null;
}
function messageText(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return null;
  const parts = content.filter((part) => isRecord(part)).filter((part) => part.type === "text" && typeof part.text === "string").map((part) => String(part.text));
  return parts.length > 0 ? parts.join(" ") : null;
}
function messageExcerpts(messages) {
  let user = null;
  let assistant = null;
  if (!Array.isArray(messages)) return { user, assistant };
  for (const message of messages) {
    if (!isRecord(message)) continue;
    const text = messageText(message.content);
    if (text === null) continue;
    if (message.role === "user") user = capExcerpt(text);
    if (message.role === "assistant") {
      assistant = capExcerpt(text);
    }
  }
  return { user, assistant };
}
async function runningBackgroundTasks() {
  try {
    const file = await readBashRecords();
    return Object.values(file.records).filter((record) => record.status === "running" && isTrackedBackground(record)).slice(0, BACKGROUND_TASK_LIMIT).map((record) => record.command.length <= BACKGROUND_COMMAND_CHAR_CAP ? { kind: "shell", command: record.command } : { kind: "other" });
  } catch (error) {
    process.stderr.write(`[meridian-idle] running work unavailable: ${String(error)}
`);
    return [];
  }
}
var IdleRuntime = class {
  constructor(run = runMeridianCommand) {
    this.run = run;
  }
  run;
  enabled = false;
  revision = 0;
  active = null;
  timers = /* @__PURE__ */ new Map();
  deadlines = /* @__PURE__ */ new Map();
  transitionQueue = Promise.resolve();
  /** Read at every agent_end: a retry or continuation's messages leave out what came before it. */
  excerpts = { user: null, assistant: null };
  /** What Meridian last heard; a retry or continuation's agent_start repeats `turn_active`. */
  reported = null;
  /** A run is in flight: from its agent_start until agent_settled. */
  running = false;
  /** A `ctx.ui` prompt opened mid-run is open. Pi emits only the outermost prompt's
   * start and end, so nested prompts need no count. */
  prompting = false;
  async start(ctx) {
    const revision = ++this.revision;
    this.enabled = false;
    this.clearSchedule();
    this.active = null;
    this.excerpts = { user: null, assistant: null };
    this.reported = null;
    this.running = false;
    this.prompting = false;
    void this.enqueueTransition(() => this.reportActivity("idle"));
    const config = await this.runJson(["idle", "config"]);
    if (revision !== this.revision || !isRecord(config) || config.enabled !== true) {
      return;
    }
    this.enabled = true;
    const rows = await this.runJson(["idle", "status", "--json"]);
    if (revision !== this.revision || !Array.isArray(rows)) {
      return;
    }
    this.restore(rows, ctx.sessionManager.getSessionId());
  }
  agentStart() {
    this.running = true;
    void this.enqueueTransition(() => this.reportActivity("turn_active"));
  }
  /** The run stopped on a prompt for the person. One opened between runs is not a wait:
   * the person is already there. */
  promptStart() {
    if (!this.running) return;
    this.prompting = true;
    void this.enqueueTransition(() => this.reportActivity("waiting"));
  }
  /** Answered or dismissed: the run goes on. A prompt the settle already closed (Esc on
   * the run) reports nothing, so a late end can't follow the run's `idle`. */
  promptEnd() {
    if (!this.prompting) return;
    this.prompting = false;
    void this.enqueueTransition(() => this.reportActivity("turn_active"));
  }
  agentEnd(messages) {
    const { user, assistant } = messageExcerpts(messages);
    this.excerpts = { user: user ?? this.excerpts.user, assistant };
  }
  /** The run is over: no retry, compaction or queued continuation follows. An arm that
   * replies records the turn's end itself; otherwise the end is reported alone. */
  async agentSettled(ctx) {
    const excerpts = this.excerpts;
    const revision = this.revision;
    this.running = false;
    this.prompting = false;
    await this.enqueueTransition(async () => {
      let ended = false;
      try {
        ended = await this.arm(ctx, excerpts, revision);
      } finally {
        if (!ended) await this.reportActivity("idle");
      }
    });
  }
  /** Arms the settled run's stretch; true when its reply shows the turn's end was recorded. */
  async arm(ctx, excerpts, revision) {
    if (revision !== this.revision || !this.enabled) {
      return false;
    }
    const previous = this.active;
    const previousDeadlines = new Map(this.deadlines);
    this.clearTimers();
    const session = ctx.sessionManager.getSessionId();
    const args = [
      "idle",
      "arm",
      "--harness",
      "pi",
      "--session",
      session
    ];
    const provider = ctx.model?.provider;
    if (provider) {
      args.push("--provider", provider);
    }
    const backgroundTasks = await runningBackgroundTasks();
    if (backgroundTasks.length > 0) {
      args.push(`--background-tasks=${JSON.stringify(backgroundTasks)}`);
    }
    if (excerpts.user !== null) {
      args.push(`--user-text=${excerpts.user}`);
    }
    if (excerpts.assistant !== null) {
      args.push(`--assistant-text=${excerpts.assistant}`);
    }
    const reply = await this.runJson(args);
    const ended = isRecord(reply) && reply.activity_error === void 0;
    if (ended) this.reported = "idle";
    if (revision !== this.revision) {
      return ended;
    }
    if (!isRecord(reply)) {
      this.restorePrevious(previous, previousDeadlines);
      return false;
    }
    this.applyArmReply(reply, session, previous, previousDeadlines);
    return ended;
  }
  input(source, ctx) {
    if (!this.enabled || source !== "interactive") {
      return;
    }
    ++this.revision;
    this.clearSchedule();
    this.active = null;
    const session = ctx.sessionManager.getSessionId();
    void this.enqueueTransition(async () => {
      await this.runJson([
        "idle",
        "return",
        "--harness",
        "pi",
        "--session",
        session,
        "--user-prompt"
      ]);
    });
  }
  stop() {
    ++this.revision;
    this.enabled = false;
    this.clearSchedule();
    this.active = null;
    this.excerpts = { user: null, assistant: null };
  }
  restore(rows, session) {
    const row = rows.find((candidate) => isRecord(candidate) && candidate.harness === "pi" && candidate.session === session);
    if (!row) {
      return;
    }
    const stretch = integer(row.stretch);
    const anchor = integer(row.anchor);
    if (stretch === null || anchor === null || !isRecord(row.schedule)) {
      return;
    }
    this.active = { session, stretch, anchor };
    const done = isRecord(row.done) ? row.done : {};
    for (const stage of STAGES) {
      if (!(stage in done)) {
        this.setDeadline(stage, row.schedule[`${stage}_at`]);
      }
    }
  }
  applyArmReply(reply, session, previous, previousDeadlines) {
    const stretch = integer(reply.stretch);
    const anchor = integer(reply.anchor);
    if (stretch === null || anchor === null) {
      this.clearSchedule();
      this.active = null;
      return;
    }
    if (typeof reply.reason === "string" && previous?.stretch === stretch && previous.anchor === anchor) {
      this.restorePrevious(previous, previousDeadlines);
      return;
    }
    this.clearSchedule();
    this.active = { session, stretch, anchor };
    for (const stage of STAGES) {
      this.setDeadline(stage, reply[`${stage}_at`]);
    }
  }
  restorePrevious(previous, previousDeadlines) {
    this.active = previous;
    this.deadlines.clear();
    for (const [stage, deadline] of previousDeadlines) {
      this.deadlines.set(stage, deadline);
      this.armTimer(stage, deadline);
    }
  }
  setDeadline(stage, value) {
    const deadline = integer(value);
    if (deadline === null) {
      return;
    }
    this.deadlines.set(stage, deadline);
    this.armTimer(stage, deadline);
  }
  armTimer(stage, deadline) {
    const delay = Math.min(
      MAX_TIMER_DELAY_MS,
      Math.max(0, deadline - Date.now())
    );
    const timer = setTimeout(() => {
      if (this.deadlines.get(stage) !== deadline) {
        return;
      }
      if (Date.now() < deadline) {
        this.armTimer(stage, deadline);
        return;
      }
      this.timers.delete(stage);
      this.deadlines.delete(stage);
      const active = this.active;
      if (active) {
        void this.fire(stage, active);
      }
    }, delay);
    timer.unref();
    this.timers.set(stage, timer);
  }
  async fire(stage, active) {
    await this.runJson([
      "idle",
      "fire",
      stage,
      "--harness",
      "pi",
      "--session",
      active.session,
      "--stretch",
      String(active.stretch),
      "--anchor",
      String(active.anchor)
    ]);
  }
  async reportActivity(activity) {
    if (this.reported === activity) return;
    try {
      const result = await this.run(["idle", "activity", activity, "--harness", "pi"]);
      if (result.exitCode === 0) this.reported = activity;
    } catch {
    }
  }
  enqueueTransition(task) {
    const next = this.transitionQueue.then(task).catch(() => void 0);
    this.transitionQueue = next;
    return next;
  }
  async runJson(args) {
    try {
      const result = await this.run([...args, "--interactive"]);
      if (result.exitCode !== 0) {
        return void 0;
      }
      return JSON.parse(result.stdout);
    } catch {
      return void 0;
    }
  }
  clearTimers() {
    for (const timer of this.timers.values()) {
      clearTimeout(timer);
    }
    this.timers.clear();
  }
  clearSchedule() {
    this.clearTimers();
    this.deadlines.clear();
  }
};
function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function integer(value) {
  return typeof value === "number" && Number.isSafeInteger(value) ? value : null;
}
function registerMeridianIdleExtension(pi, run = runMeridianCommand) {
  const runtime = new IdleRuntime(run);
  pi.on("session_start", async (_event, ctx) => runtime.start(ctx));
  pi.on("agent_start", () => runtime.agentStart());
  pi.on("ui_prompt_start", () => runtime.promptStart());
  pi.on("ui_prompt_end", () => runtime.promptEnd());
  pi.on("agent_end", (event) => runtime.agentEnd(event.messages));
  pi.on("agent_settled", (_event, ctx) => {
    void runtime.agentSettled(ctx);
  });
  pi.on("input", (event, ctx) => runtime.input(event.source, ctx));
  pi.on("session_shutdown", () => runtime.stop());
  return runtime;
}
function meridianIdleExtension(pi) {
  registerMeridianIdleExtension(pi);
}
export {
  IdleRuntime,
  meridianIdleExtension as default,
  messageExcerpts,
  registerMeridianIdleExtension
};
