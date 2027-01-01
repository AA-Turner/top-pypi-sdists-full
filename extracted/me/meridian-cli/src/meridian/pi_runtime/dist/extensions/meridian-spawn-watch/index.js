// extensions/meridian-spawn-watch/src/index.ts
import { existsSync, mkdirSync, watch } from "fs";
import { open, readFile as readFile2, readdir } from "fs/promises";
import { randomUUID } from "crypto";
import path3 from "path";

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
async function writeJsonAtomic(filePath, data) {
  await mkdir(path.dirname(filePath), { recursive: true });
  const tmpPath = `${filePath}.tmp-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  await writeFile(tmpPath, `${JSON.stringify(data, null, 2)}
`, "utf-8");
  await rename(tmpPath, filePath);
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
function owedParentIdsFromEnv(spawnId = currentSpawnIdFromEnv()) {
  const raw = process.env._MERIDIAN_PI_OWED_PARENT_IDS?.trim();
  const ids = (raw ?? "").split(",").map((id) => id.trim()).filter(Boolean);
  return new Set(ids.length ? ids : [spawnId]);
}
function resolvePiBashDir(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolveStateRoot(), "pi-bash", spawnId);
}
function resolveBashRecordsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "bash-records.json");
}
function resolveDeliveryReceiptsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "launch-receipts.json");
}
function resolveLegacyDeliveryReceiptsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "delivery-receipts.json");
}
function resolveObservedLaunchesPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolveSpawnsDir(), spawnId, "observed-launches.json");
}
function resolveLegacyObservedSpawnsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolveSpawnsDir(), spawnId, "observed-spawns.json");
}
function resolveLaunchArchivePath(spawnId, n) {
  return path2.join(resolveSpawnsDir(), spawnId, "launches", String(n), "launch.json");
}
function resolveLaunchFile(row, name) {
  const launchDir = row.launch === void 0 ? [] : ["launches", String(row.launch.n)];
  return path2.join(resolveSpawnsDir(), row.id, ...launchDir, name);
}
function resolveReportPath(row) {
  return resolveLaunchFile(row, "report.md");
}
function resolveUsageLimitPath(row) {
  return resolveLaunchFile(row, "usage-limit.json");
}
function resolveClearedLaunchesPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "cleared-launches.json");
}
function resolveLegacyClearedSpawnsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "cleared-spawns.json");
}
function resolveSpawnsDir() {
  return path2.join(resolveStateRoot(), "spawns");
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
function isBackgroundLaunch(row) {
  return row.launch_mode === "background";
}
function launchKey(id, n) {
  return `${id}:${n}`;
}
function launchNumber(row) {
  return row.launch?.n ?? 1;
}
function legacyEntryKeys(entry) {
  return [entry, launchKey(entry, 1)];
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
function totalDurationSecs(row) {
  const prior = row.prior_usage?.duration_secs ?? 0;
  const current = row.terminal?.duration_secs;
  if (current == null && prior === 0) return null;
  return prior + (current ?? 0);
}
function parseSpawnStateFile(value) {
  return Value.Check(SpawnStateFileSchema, value) ? value : null;
}
function isTerminalBashStatus(status) {
  return status === "exited" || status === "killed" || status === "timed_out";
}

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

// extensions/shared/delivery_receipts.ts
import { Type as Type3 } from "typebox";
import { Value as Value2 } from "typebox/value";

// extensions/shared/process_identity.ts
import { execFile } from "child_process";
import { promisify } from "util";
import { Type as Type2 } from "typebox";
var execFileAsync = promisify(execFile);
var OwnerIdentity = {
  owner_pid: Type2.Integer({ minimum: 1 }),
  owner_birth_epoch: Type2.Number({ exclusiveMinimum: 0 })
};
var BashHoldSchema = Type2.Object({ v: Type2.Literal(1), ...OwnerIdentity });
async function ownerIsAlive(owner) {
  try {
    const { stdout } = await execFileAsync(
      "ps",
      ["-o", "lstart=", "-p", String(owner.owner_pid)],
      { timeout: 1e3, env: { ...process.env, LC_ALL: "C" } }
    );
    const birth = Date.parse(stdout.trim()) / 1e3;
    if (!Number.isFinite(birth)) throw Error("unreadable process birth time");
    return Math.abs(birth - owner.owner_birth_epoch) <= 2;
  } catch (error) {
    if (error.code === 1) return false;
    throw error;
  }
}

// extensions/shared/delivery_receipts.ts
var ReceiptsSchema = Type3.Object({
  v: Type3.Literal(1),
  spawn_id: Type3.String(),
  messages: Type3.Record(Type3.String(), Type3.Array(Type3.String()))
});
var Lease = { ...OwnerIdentity, expires_at_epoch: Type3.Number() };
var ObservedLaunchesSchema = Type3.Object({
  v: Type3.Literal(1),
  spawn_id: Type3.String(),
  updated_at_ms: Type3.Optional(Type3.Number()),
  observed_launches: Type3.Array(Type3.String()),
  wait_reservations: Type3.Optional(Type3.Record(Type3.String(), Type3.Object({
    ...Lease,
    launches: Type3.Array(Type3.String())
  })))
});
var LegacyObservedSchema = Type3.Object({
  v: Type3.Literal(1),
  spawn_id: Type3.String(),
  updated_at_ms: Type3.Optional(Type3.Number()),
  observed_spawn_ids: Type3.Array(Type3.String()),
  wait_reservations: Type3.Optional(Type3.Record(Type3.String(), Type3.Object({
    ...Lease,
    spawn_ids: Type3.Array(Type3.String())
  })))
});
var receiptQueues = /* @__PURE__ */ new Map();
async function readDeliveryReceipts(spawnId = currentSpawnIdFromEnv(), file = resolveDeliveryReceiptsPath(spawnId)) {
  const value = await readPrivateJson(file);
  if (value === void 0) return { v: 1, spawn_id: spawnId, messages: {} };
  if (!Value2.Check(ReceiptsSchema, value) || value.spawn_id !== spawnId) throw Error("invalid delivery receipts");
  return value;
}
async function admitDelivery(deliveryId, workIds, spawnId = currentSpawnIdFromEnv(), file = resolveDeliveryReceiptsPath(spawnId)) {
  const next = (receiptQueues.get(file) ?? Promise.resolve()).catch(() => void 0).then(async () => {
    const value = await readDeliveryReceipts(spawnId, file);
    const prior = value.messages[deliveryId];
    if (prior && JSON.stringify(prior) !== JSON.stringify(workIds)) throw Error("delivery identity changed");
    value.messages[deliveryId] = workIds;
    await writeJsonAtomic(file, value);
  });
  receiptQueues.set(file, next);
  await next;
}
function admittedWorkIds(receipts) {
  return new Set(Object.values(receipts.messages).flat());
}
function checkLeases(leases) {
  for (const lease of leases) {
    if (![lease.owner_birth_epoch, lease.expires_at_epoch].every(Number.isFinite)) throw Error("invalid wait lease");
  }
}
async function readCurrentObservations(spawnId = currentSpawnIdFromEnv()) {
  const value = await readPrivateJson(resolveObservedLaunchesPath(spawnId));
  if (value === void 0) return { v: 1, spawn_id: spawnId, updated_at_ms: 0, observed_launches: [] };
  if (!Value2.Check(ObservedLaunchesSchema, value) || value.spawn_id !== spawnId) throw Error("invalid launch observations");
  if (value.updated_at_ms != null && !Number.isFinite(value.updated_at_ms)) throw Error("invalid observation timestamp");
  checkLeases(Object.values(value.wait_reservations ?? {}));
  return { updated_at_ms: 0, ...value };
}
async function readLegacyObservations(spawnId) {
  const empty = { v: 1, spawn_id: spawnId, updated_at_ms: 0, observed_launches: [] };
  try {
    const value = await readPrivateJson(resolveLegacyObservedSpawnsPath(spawnId));
    if (value === void 0) return empty;
    if (!Value2.Check(LegacyObservedSchema, value) || value.spawn_id !== spawnId) throw Error("invalid spawn observations");
    const leases = Object.entries(value.wait_reservations ?? {});
    checkLeases(leases.map(([, lease]) => lease));
    return {
      ...empty,
      observed_launches: value.observed_spawn_ids.map((id) => launchKey(id, 1)),
      wait_reservations: Object.fromEntries(leases.map(([token, { spawn_ids, ...lease }]) => [token, { ...lease, launches: spawn_ids.map((id) => launchKey(id, 1)) }]))
    };
  } catch (error) {
    if (error.code !== void 0) throw error;
    return empty;
  }
}
async function readLegacyDeliveryReceipts(spawnId) {
  return readDeliveryReceipts(spawnId, resolveLegacyDeliveryReceiptsPath(spawnId));
}
async function reservedLaunchKeys(leases) {
  const result = /* @__PURE__ */ new Set();
  for (const lease of leases) {
    if (lease.expires_at_epoch <= Date.now() / 1e3) continue;
    if (!await ownerIsAlive(lease)) continue;
    for (const key of lease.launches) result.add(key);
  }
  return result;
}

// extensions/shared/selectable_panel.ts
import { truncateToWidth, visibleWidth } from "@earendil-works/pi-tui";
function hasTaskPanelUI(ctx) {
  return ctx.hasUI && (!("mode" in ctx) || ctx.mode === "tui");
}
function showTaskText(ctx, text) {
  if ("mode" in ctx && ctx.mode === "print") process.stdout.write(`${text}
`);
  else ctx.ui.notify(text, "info");
}
var TASK_PANEL_CUSTOM_OPTIONS = {
  overlay: true,
  overlayOptions: {
    width: "100%",
    maxHeight: "100%",
    anchor: "top-left"
  }
};
function decodeKittyPrintable(data) {
  const csiU = data.match(/^\x1b\[(\d{1,8})u$/);
  if (!csiU) return void 0;
  const codepoint = Number.parseInt(csiU[1] ?? "", 10);
  if (!Number.isFinite(codepoint) || codepoint < 32 || codepoint >= 1114112) {
    return void 0;
  }
  return String.fromCodePoint(codepoint);
}
function printableChar(data) {
  const kitty = decodeKittyPrintable(data);
  if (kitty) return kitty;
  if (data.length === 1 && data.charCodeAt(0) >= 32) return data;
  return void 0;
}
function isQuit(data) {
  const ch = printableChar(data);
  return data === "\x1B" || ch === "q" || ch === "Q";
}
function isRefresh(data) {
  const ch = printableChar(data);
  return ch === "r" || ch === "R";
}
function isConfirm(data) {
  return data === "\n" || data === "\r";
}
function isClear(data) {
  const ch = printableChar(data);
  return ch === "c" || ch === "C";
}
function isUp(data) {
  const ch = printableChar(data);
  return data === "\x1B[A" || ch === "k" || ch === "K";
}
function isDown(data) {
  const ch = printableChar(data);
  return data === "\x1B[B" || ch === "j" || ch === "J";
}
function fitCell(value, width, align = "left") {
  const truncated = truncateToWidth(value, Math.max(0, width), "", true);
  const pad = Math.max(0, width - visibleWidth(truncated));
  return align === "right" ? " ".repeat(pad) + truncated : truncated + " ".repeat(pad);
}
function borderLine(width, left, fill, right, theme) {
  if (width <= 0) return "";
  if (width === 1) return theme.fg("dim", fill);
  return theme.fg("dim", `${left}${fill.repeat(Math.max(0, width - 2))}${right}`);
}
function titleLine(title, width, theme) {
  if (width <= 0) return "";
  if (width === 1) return theme.fg("dim", "\u2500");
  const innerWidth = Math.max(0, width - 2);
  const label = ` ${title} `;
  const truncated = truncateToWidth(label, innerWidth, "", true);
  const remaining = Math.max(0, innerWidth - visibleWidth(truncated));
  return theme.fg("dim", `\u250C${truncated}${"\u2500".repeat(remaining)}\u2510`);
}
function padLine(content, width, theme) {
  const innerWidth = Math.max(0, width - 2);
  const truncated = truncateToWidth(content, innerWidth, "", true);
  const pad = Math.max(0, innerWidth - visibleWidth(truncated));
  return `${theme.fg("dim", "\u2502")}${truncated}${" ".repeat(pad)}${theme.fg("dim", "\u2502")}`;
}
function renderFooter(footer, theme) {
  return footer.split(" \xB7 ").map((segment) => {
    const match = segment.match(/^(\S+)(.*)$/);
    if (!match) return theme.fg("dim", segment);
    return `${theme.fg("accent", match[1] ?? "")}${theme.fg("dim", match[2] ?? "")}`;
  }).join(theme.fg("dim", " \xB7 "));
}
function renderTableLine(row, columns, width, theme, selected, suffix = "") {
  const innerWidth = Math.max(0, width - 2);
  const prefix = row == null ? "  " : selected ? theme.fg("accent", "> ") : "  ";
  const cells = columns.map((column) => {
    const value = row == null ? column.header : column.render(row, theme, selected);
    const rendered = row == null ? theme.fg("dim", value) : value;
    return fitCell(rendered, column.width, column.align);
  });
  return padLine(truncateToWidth(prefix + cells.join("  ") + suffix, innerWidth, "", true), width, theme);
}
function renderSelectablePanel(width, terminalRows, theme, options, rows, selectedIndex, rowScrollOffset, errorMessage = null, detail) {
  const footer = options.footer ?? "enter open \xB7 j/k select \xB7 r refresh \xB7 q close";
  const maxRows = Math.max(1, options.maxRows ?? 8);
  const selected = rows[selectedIndex] ?? null;
  const previewRaw = selected ? options.renderPreview(selected, theme, detail) : [theme.fg("dim", options.emptyMessage ?? "No rows")];
  const previewLimit = Math.max(1, Math.min(5, terminalRows - maxRows - 7));
  const preview = previewRaw.slice(0, previewLimit);
  while (preview.length < previewLimit) preview.push("");
  const visibleCount = Math.min(maxRows, rows.length);
  const start = Math.max(0, Math.min(rowScrollOffset, Math.max(0, rows.length - visibleCount)));
  const end = start + visibleCount;
  const visibleRows = rows.slice(start, end);
  const headerSuffix = rows.length > visibleCount && visibleCount > 0 ? theme.fg("dim", ` [${start + 1}-${end}/${rows.length}]`) : "";
  const topLines = [titleLine(options.title, width, theme), padLine("", width, theme)];
  if (errorMessage) topLines.push(padLine(theme.fg("error", errorMessage), width, theme));
  for (const line of preview) topLines.push(padLine(line, width, theme));
  const tableLines = [borderLine(width, "\u251C", "\u2500", "\u2524", theme)];
  tableLines.push(renderTableLine(null, options.columns, width, theme, false, headerSuffix));
  tableLines.push(borderLine(width, "\u251C", "\u2500", "\u2524", theme));
  if (rows.length === 0) {
    tableLines.push(padLine(theme.fg("dim", options.emptyMessage ?? "No rows"), width, theme));
  } else {
    for (let idx = 0; idx < visibleRows.length; idx += 1) {
      tableLines.push(renderTableLine(visibleRows[idx], options.columns, width, theme, start + idx === selectedIndex));
    }
  }
  const footerLines = [borderLine(width, "\u251C", "\u2500", "\u2524", theme), padLine(renderFooter(footer, theme), width, theme)];
  const targetRows = Math.max(16, terminalRows - 1);
  const spacerCount = Math.max(0, targetRows - topLines.length - tableLines.length - footerLines.length);
  const spacerLines = Array.from({ length: spacerCount }, () => padLine("", width, theme));
  return [...topLines, ...spacerLines, ...tableLines, ...footerLines];
}
var SelectablePanelComponent = class {
  constructor(tui, theme, options, done) {
    this.tui = tui;
    this.theme = theme;
    this.options = options;
    this.done = done;
    void this.refresh();
  }
  tui;
  theme;
  options;
  done;
  rows = [];
  selectedIndex = 0;
  rowScrollOffset = 0;
  closed = false;
  loading = false;
  errorMessage = null;
  /** Bumped by every applied row refresh: detail from an earlier epoch is out of date. */
  rowsEpoch = 0;
  detail = null;
  detailReadInFlight = false;
  handleInput(data) {
    if (this.closed) return;
    if (isQuit(data)) {
      this.closed = true;
      this.done();
      return;
    }
    if (isRefresh(data)) {
      void this.refresh();
      return;
    }
    if (isUp(data)) {
      this.selectedIndex = Math.max(0, this.selectedIndex - 1);
      this.ensureSelectedVisible();
      this.selectionChanged();
      return;
    }
    if (isDown(data)) {
      this.selectedIndex = Math.min(Math.max(0, this.rows.length - 1), this.selectedIndex + 1);
      this.ensureSelectedVisible();
      this.selectionChanged();
      return;
    }
    if (isClear(data) && this.options.onClear) {
      void Promise.resolve(this.options.onClear()).then(() => this.refresh()).catch((error) => this.showActionError(error));
      return;
    }
    if (isConfirm(data)) {
      const row = this.rows[this.selectedIndex];
      if (row && this.options.onEnter) {
        void Promise.resolve(this.options.onEnter(row)).then(() => this.refresh()).catch((error) => this.showActionError(error));
      }
    }
  }
  invalidate() {
  }
  /** Pi disposes the component when its overlay is dismissed by any path. */
  dispose() {
    this.closed = true;
  }
  render(width) {
    if (this.loading && this.rows.length === 0) {
      return [
        titleLine(this.options.title, width, this.theme),
        padLine(this.theme.fg("dim", "Loading\u2026"), width, this.theme),
        borderLine(width, "\u2570", "\u2500", "\u256F", this.theme)
      ];
    }
    return renderSelectablePanel(
      width,
      this.tui.terminal?.rows ?? 24,
      this.theme,
      this.options,
      this.rows,
      this.selectedIndex,
      this.rowScrollOffset,
      this.errorMessage,
      this.selectedDetail()
    );
  }
  showActionError(error) {
    if (this.closed) return;
    this.errorMessage = `Action failed: ${error instanceof Error ? error.message : String(error)}`;
    this.tui.requestRender();
  }
  async refresh() {
    if (this.closed || this.loading) return;
    this.loading = true;
    try {
      const nextRows = await this.options.loadRows();
      if (this.closed) return;
      const current = this.rows[this.selectedIndex];
      const selectedId = current ? this.options.getRowId(current) : null;
      this.errorMessage = null;
      this.rows = nextRows;
      if (selectedId) {
        const nextIndex = nextRows.findIndex((row) => this.options.getRowId(row) === selectedId);
        this.selectedIndex = nextIndex >= 0 ? nextIndex : Math.min(this.selectedIndex, Math.max(0, nextRows.length - 1));
      } else {
        this.selectedIndex = Math.min(this.selectedIndex, Math.max(0, nextRows.length - 1));
      }
      this.ensureSelectedVisible();
      this.rowsEpoch += 1;
      void this.readSelectedDetail();
    } catch (error) {
      if (this.closed) return;
      this.rows = [];
      this.errorMessage = `Failed to load rows: ${error instanceof Error ? error.message : String(error)}`;
    } finally {
      this.loading = false;
      if (!this.closed) this.tui.requestRender();
    }
  }
  selectedId() {
    const row = this.rows[this.selectedIndex];
    return row ? this.options.getRowId(row) : null;
  }
  /** Only the selected id may display detail. Its previous preview remains visible while
   * refreshing that same id; epochs fence adoption, not this stale-while-refresh display. */
  selectedDetail() {
    if (!this.options.loadDetail) return void 0;
    const id = this.selectedId();
    return id !== null && this.detail?.id === id ? this.detail.state : { status: "loading" };
  }
  selectionChanged() {
    void this.readSelectedDetail();
    this.tui.requestRender();
  }
  /**
   * Keeps at most one detail read in flight and aims it at the latest selection.
   * Selection moves while a read is held coalesce: the held result is dropped
   * when it no longer matches, and one read for the then-current row follows.
   */
  async readSelectedDetail() {
    const loadDetail = this.options.loadDetail;
    const row = this.rows[this.selectedIndex];
    if (this.closed || !loadDetail || !row || this.detailReadInFlight) return;
    const id = this.options.getRowId(row);
    const epoch = this.rowsEpoch;
    if (this.detail?.id === id && this.detail.epoch === epoch) return;
    this.detailReadInFlight = true;
    let state;
    try {
      state = { status: "ready", value: await loadDetail(row) };
    } catch (error) {
      state = { status: "error", message: error instanceof Error ? error.message : String(error) };
    }
    this.detailReadInFlight = false;
    if (this.closed) return;
    if (this.selectedId() === id && this.rowsEpoch === epoch) this.detail = { id, epoch, state };
    void this.readSelectedDetail();
    this.tui.requestRender();
  }
  ensureSelectedVisible() {
    const maxRows = Math.max(1, this.options.maxRows ?? 8);
    if (this.selectedIndex < this.rowScrollOffset) {
      this.rowScrollOffset = this.selectedIndex;
    } else if (this.selectedIndex >= this.rowScrollOffset + maxRows) {
      this.rowScrollOffset = this.selectedIndex - maxRows + 1;
    }
    this.rowScrollOffset = Math.max(0, Math.min(this.rowScrollOffset, Math.max(0, this.rows.length - maxRows)));
  }
};
async function openSelectablePanel(ctx, options, customOptions) {
  if (!ctx.ui?.custom || ctx.hasUI === false) {
    return;
  }
  await ctx.ui.custom(
    (tui, theme, _keybindings, done) => new SelectablePanelComponent(tui, theme, options, () => done(void 0)),
    customOptions
  );
}
async function openTaskPanel(ctx, options) {
  await openSelectablePanel(ctx, options, TASK_PANEL_CUSTOM_OPTIONS);
}

// extensions/shared/log_overlay.ts
var LOG_OVERLAY_OPTIONS = {
  overlay: true,
  overlayOptions: {
    width: "90%",
    maxHeight: "80%",
    anchor: "center"
  }
};
function decodeKittyPrintable2(data) {
  const csiU = data.match(/^\x1b\[(\d{1,8})u$/);
  if (!csiU) return void 0;
  const codepoint = Number.parseInt(csiU[1] ?? "", 10);
  if (!Number.isFinite(codepoint) || codepoint < 32 || codepoint >= 1114112) return void 0;
  return String.fromCodePoint(codepoint);
}
function printableChar2(data) {
  const kitty = decodeKittyPrintable2(data);
  if (kitty) return kitty;
  if (data.length === 1 && data.charCodeAt(0) >= 32) return data;
  return void 0;
}
function isQuit2(data) {
  const ch = printableChar2(data);
  return data === "\x1B" || ch === "q" || ch === "Q";
}
function isRefresh2(data) {
  const ch = printableChar2(data);
  return ch === "r" || ch === "R";
}
function isUp2(data) {
  const ch = printableChar2(data);
  return data === "\x1B[A" || ch === "k" || ch === "K";
}
function isDown2(data) {
  const ch = printableChar2(data);
  return data === "\x1B[B" || ch === "j" || ch === "J";
}
function isTop(data) {
  return printableChar2(data) === "g";
}
function isBottom(data) {
  return printableChar2(data) === "G";
}
function isFollowToggle(data) {
  const ch = printableChar2(data);
  return ch === "f" || ch === "F";
}
function isStreamToggle(data) {
  const ch = printableChar2(data);
  return ch === "s" || ch === "S";
}
var LogOverlayComponent = class {
  constructor(tui, theme, options, done) {
    this.tui = tui;
    this.theme = theme;
    this.options = options;
    this.done = done;
    this.follow = options.initialFollow === true;
    void this.refresh();
    this.refreshTimer = setInterval(() => {
      if (this.follow) void this.refresh();
    }, options.refreshIntervalMs ?? 1e3);
  }
  tui;
  theme;
  options;
  done;
  text = "Loading\u2026";
  closed = false;
  follow;
  anchorEnd = null;
  refreshTimer = null;
  refreshInFlight = false;
  streamIndex = 0;
  handleInput(data) {
    if (this.closed) return;
    if (isQuit2(data)) {
      this.close();
      return;
    }
    if (isRefresh2(data)) {
      void this.refresh();
      return;
    }
    if (isTop(data)) {
      this.follow = false;
      this.anchorEnd = Math.min(this.visibleTextLines(), this.textLines().length);
      this.tui.requestRender();
      return;
    }
    if (isBottom(data)) {
      this.follow = false;
      this.anchorEnd = this.textLines().length;
      this.tui.requestRender();
      return;
    }
    if (isFollowToggle(data)) {
      this.follow = !this.follow;
      this.anchorEnd = this.follow ? null : this.textLines().length;
      this.tui.requestRender();
      return;
    }
    if (this.hasMultipleStreams() && isStreamToggle(data)) {
      this.cycleStream();
      return;
    }
    if (isUp2(data)) {
      this.scrollBy(-1);
      return;
    }
    if (isDown2(data)) this.scrollBy(1);
  }
  invalidate() {
  }
  dispose() {
    this.clearTimer();
  }
  render(width) {
    const textLines = this.textLines();
    const maxTextLines = this.visibleTextLines();
    const end = this.resolveEnd(textLines.length, maxTextLines);
    const start = Math.max(0, end - maxTextLines);
    const visible = textLines.slice(start, end);
    while (visible.length < maxTextLines) visible.push("");
    const lines = [titleLine(this.options.title, width, this.theme)];
    for (const line of visible) lines.push(padLine(line, width, this.theme));
    lines.push(borderLine(width, "\u251C", "\u2500", "\u2524", this.theme));
    lines.push(padLine(this.renderStatus(start, end, textLines.length), width, this.theme));
    lines.push(padLine(renderFooter(this.options.footer ?? this.defaultFooter(), this.theme), width, this.theme));
    lines.push(borderLine(width, "\u2570", "\u2500", "\u256F", this.theme));
    return lines;
  }
  close() {
    if (this.closed) return;
    this.closed = true;
    this.clearTimer();
    this.done();
  }
  clearTimer() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
    this.refreshTimer = null;
  }
  scrollBy(delta) {
    const total = this.textLines().length;
    const visible = this.visibleTextLines();
    const currentEnd = this.anchorEnd ?? total;
    const minEnd = Math.min(visible, total);
    this.follow = false;
    this.anchorEnd = Math.max(minEnd, Math.min(total, currentEnd + delta));
    this.tui.requestRender();
  }
  cycleStream() {
    this.streamIndex = (this.streamIndex + 1) % this.streams().length;
    this.anchorEnd = null;
    void this.refresh();
  }
  streams() {
    return this.options.streams.length > 0 ? this.options.streams : [{ id: "default", label: "log", loadText: async () => "" }];
  }
  currentStream() {
    return this.streams()[this.streamIndex] ?? this.streams()[0];
  }
  hasMultipleStreams() {
    return this.streams().length > 1;
  }
  textLines() {
    const lines = this.text.split(/\r?\n/);
    if (lines.length > 1 && lines[lines.length - 1] === "") lines.pop();
    return lines.length > 0 ? lines : [""];
  }
  visibleTextLines() {
    const terminalRows = this.tui.terminal?.rows ?? 24;
    return Math.max(1, Math.floor(terminalRows * 0.8) - 5);
  }
  resolveEnd(total, visible) {
    if (this.follow) return total;
    const minEnd = Math.min(visible, total);
    return Math.max(minEnd, Math.min(total, this.anchorEnd ?? total));
  }
  renderStatus(start, end, total) {
    const stream = this.hasMultipleStreams() ? `${this.theme.fg("accent", this.currentStream().label)}${this.theme.fg("dim", "  ")}` : "";
    if (this.follow) return `${stream}${this.theme.fg("accent", "following")}`;
    if (total <= 0) return `${stream}${this.theme.fg("dim", "empty")}`;
    const percent = Math.round(end / total * 100);
    return `${stream}${this.theme.fg("dim", `${percent}%  L${Math.min(start + 1, total)}-${end}/${total}`)}`;
  }
  defaultFooter() {
    const stream = this.hasMultipleStreams() ? "s stream \xB7 " : "";
    return `${stream}j/k scroll \xB7 g/G top/bot \xB7 f follow \xB7 r refresh \xB7 q close`;
  }
  async refresh() {
    if (this.refreshInFlight) return;
    this.refreshInFlight = true;
    try {
      this.text = await this.currentStream().loadText();
      if (!this.follow) {
        const total = this.textLines().length;
        const visible = this.visibleTextLines();
        this.anchorEnd = Math.max(Math.min(visible, total), Math.min(total, this.anchorEnd ?? total));
      }
    } catch (error) {
      this.text = `Failed to load text: ${error instanceof Error ? error.message : String(error)}`;
    } finally {
      this.refreshInFlight = false;
    }
    if (!this.closed) this.tui.requestRender();
  }
};
async function openLogOverlay(ctx, options) {
  if (!ctx.ui?.custom || ctx.hasUI === false) return;
  await ctx.ui.custom(
    (tui, theme, _keybindings, done) => new LogOverlayComponent(tui, theme, options, () => done(void 0)),
    LOG_OVERLAY_OPTIONS
  );
}

// extensions/shared/task_outcome.ts
var UNSPECIFIED_EXECUTION_FAILURE = "unspecified execution failure";
var MISSING_EXIT_EVIDENCE = "exit code unavailable";
function bashOutcome(record) {
  const error = record.execution_error !== void 0 ? record.execution_error.trim() ? record.execution_error : UNSPECIFIED_EXECUTION_FAILURE : record.status === "exited" && record.exit_code === null ? MISSING_EXIT_EVIDENCE : void 0;
  return { status: record.status, exit_code: record.exit_code, ...error === void 0 ? {} : { error } };
}

// extensions/shared/ui.ts
import { truncateToWidth as truncateToWidth2 } from "@earendil-works/pi-tui";
function formatDurationSecs(seconds) {
  if (seconds == null || !Number.isFinite(seconds)) return "-";
  const total = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  if (mins < 60) return `${mins}m${secs.toString().padStart(2, "0")}s`;
  const hours = Math.floor(mins / 60);
  return `${hours}h${(mins % 60).toString().padStart(2, "0")}m`;
}
function renderTable(columns, rows, width) {
  const line = (cells) => truncateToWidth2(
    cells.map((cell, idx) => truncateToWidth2(cell, columns[idx]?.width ?? 10, "\u2026").padEnd(columns[idx]?.width ?? 10)).join("  "),
    width,
    "\u2026"
  );
  return [
    line(columns.map((column) => column.header)),
    line(columns.map((column) => "\u2500".repeat(column.width))),
    ...rows.map((row) => line(columns.map((column) => column.render(row))))
  ];
}

// extensions/meridian-spawn-watch/src/index.ts
var CONSUMPTION_SOURCES = ["receipts", "legacy-receipts", "observations", "legacy-observations", "cleared", "legacy-cleared"];
var POLL_MS = 500;
var FULL_RECONCILE_MS = 3e4;
var MAX_REPORT_BYTES = 64 * 1024;
var MAX_NOTIFICATION_BYTES = 64 * 1024;
var MAX_NOTIFICATION_MEMBERS = 32;
var DELIVERY_TYPE = "meridian-spawn-watch";
var NOTIFICATION_SEPARATOR = "\n\n";
var SpawnWatchRuntime = class {
  constructor(pi) {
    this.pi = pi;
  }
  pi;
  currentSpawnId = currentSpawnIdFromEnv();
  parentIds = owedParentIdsFromEnv(this.currentSpawnId);
  spawnsDir = resolveSpawnsDir();
  bashDir = resolvePiBashDir(this.currentSpawnId);
  bashRecordsPath = resolveBashRecordsPath(this.currentSpawnId);
  clearedPath = resolveClearedLaunchesPath(this.currentSpawnId);
  receiptsPath = resolveDeliveryReceiptsPath(this.currentSpawnId);
  spawnDir = path3.join(this.spawnsDir, this.currentSpawnId);
  gate = "fresh";
  host = null;
  prompt = new PromptInFlight();
  endedNormally = false;
  /** Handed to Pi, and not yet known to be in the session or dropped. */
  outstanding = null;
  candidates = /* @__PURE__ */ new Map();
  /** Damaged consumption sources already reported, so a skip logs once. */
  skippedSources = /* @__PURE__ */ new Set();
  watchers = [];
  polling = null;
  reconciliation = null;
  running = false;
  /** Moves whenever a run starts or ends, so a collection never outlives the moment it began in. */
  generation = 0;
  discoveryRevision = 1;
  reconciledRevision = 0;
  drainTail = Promise.resolve();
  idleRequest = null;
  /**
   * A session opened, or this extension was reloaded in it. How its last run ended is in the
   * session: Pi saves an assistant message that says so when a run is interrupted or fails.
   */
  sessionOpened(host) {
    const last = host.sessionManager.getBranch().findLast((entry) => entry.type === "message" && entry.message.role === "assistant");
    const reply = last?.type === "message" && last.message.role === "assistant" ? last.message : void 0;
    this.gate = reply && wasStopped(reply) ? "stopped" : "fresh";
    this.start();
  }
  /** The person, or another extension, sent a prompt. */
  inputReceived(event) {
    this.prompt.inputReceived(event);
    if (event.streamingBehavior) this.runPromptedBy(event.source);
  }
  runStarted() {
    this.generation++;
    this.runPromptedBy(this.prompt.runStarted());
    this.endedNormally = false;
  }
  runPromptedBy(source) {
    if (this.gate === "stopped" && source && source !== "extension") this.gate = "prompted";
  }
  /** A retry or compaction can follow, so this only notes how the attempt ended. */
  attemptEnded(messages) {
    const reply = messages.findLast((message) => message.role === "assistant");
    this.endedNormally = reply !== void 0 && !wasStopped(reply);
  }
  autoCompactionCancelled() {
    this.endedNormally = false;
  }
  /** The run is over: Pi will not retry, compact or continue it. */
  async runSettled(aborted, host) {
    this.generation++;
    this.host = host;
    const normal = !aborted && this.endedNormally;
    if (!normal) this.gate = "stopped";
    else if (this.gate !== "stopped") this.gate = "open";
    await this.confirmArrival(host);
    if (!normal) return;
    this.outstanding = null;
    this.requestIdleDelivery();
  }
  start() {
    if (this.running) return;
    this.running = true;
    mkdirSync(this.spawnsDir, { recursive: true });
    mkdirSync(this.bashDir, { recursive: true });
    const watched = [
      [this.spawnsDir, () => {
        this.discoveryRevision++;
        this.requestIdleDelivery();
      }],
      [this.bashDir, () => this.requestIdleDelivery()],
      // The directory also holds frequently rewritten spawn files (state, logs); only the
      // observation files are read here.
      [this.spawnDir, (filename) => {
        if (filename === null || filename === "observed-launches.json" || filename === "observed-spawns.json") this.requestIdleDelivery();
      }]
    ];
    for (const [dir, onChange] of watched) {
      if (!existsSync(dir)) continue;
      try {
        const watcher = watch(dir, { recursive: false }, (_event, filename) => onChange(filename));
        watcher.on("error", (error) => {
          this.logWarning(error);
          watcher.close();
        });
        watcher.unref();
        this.watchers.push(watcher);
      } catch (error) {
        this.logWarning(error);
      }
    }
    this.polling = setInterval(() => this.requestIdleDelivery(), POLL_MS);
    this.polling.unref();
    this.reconciliation = setInterval(() => {
      this.discoveryRevision++;
      this.requestIdleDelivery();
    }, FULL_RECONCILE_MS);
    this.reconciliation.unref();
    this.requestIdleDelivery();
  }
  stop() {
    this.running = false;
    this.generation++;
    this.host = null;
    for (const watcher of this.watchers) watcher.close();
    this.watchers = [];
    if (this.polling) clearInterval(this.polling);
    if (this.reconciliation) clearInterval(this.reconciliation);
    this.polling = null;
    this.reconciliation = null;
  }
  requestIdleDelivery() {
    if (!this.running || this.idleRequest || !this.mayDeliver("followUp")) return;
    const generation = this.generation;
    const request = this.enqueueCollector(
      "followUp",
      generation,
      void 0,
      this.discoveryRevision !== this.reconciledRevision
    );
    this.idleRequest = request;
    void request.catch(async (error) => {
      if (this.running && generation === this.generation) await this.recordFault("scan", error);
    }).finally(() => {
      if (this.idleRequest === request) this.idleRequest = null;
    });
  }
  async deliverAtBoundary(host, signal) {
    this.host = host;
    if (!this.running || signal?.aborted || !this.mayDeliver("steer")) return;
    const generation = this.generation;
    try {
      await this.enqueueCollector("steer", generation, signal, true);
    } catch (error) {
      if (this.running && generation === this.generation) await this.recordFault("scan", error);
    }
  }
  async rows() {
    const cleared = await this.readClearedUnion();
    return (await this.discoverChildStates()).rows.filter((row) => row.terminal === null || !cleared.has(launchKey(row.id, launchNumber(row))));
  }
  async clearFinished() {
    const hidden = await this.readClearedUnion();
    const terminal = (await this.discoverChildStates()).rows.filter((row) => row.terminal !== null && !hidden.has(launchKey(row.id, launchNumber(row))));
    if (terminal.length) {
      const cleared = await this.readCleared();
      for (const row of terminal) cleared.add(launchKey(row.id, launchNumber(row)));
      await writeJsonAtomic(this.clearedPath, {
        v: 1,
        spawn_id: this.currentSpawnId,
        updated_at_ms: Date.now(),
        cleared_launches: [...cleared].sort()
      });
    }
    this.requestIdleDelivery();
    return terminal.length;
  }
  /**
   * Write the outstanding delivery's receipt once Pi has it in the session. Pi's message events
   * come before it saves the message, so they do not prove arrival; the session's entries do.
   */
  async confirmArrival(host) {
    const delivery = this.outstanding;
    if (!delivery || !arrivedDeliveries(host).some(({ id }) => id === delivery.id)) return;
    await this.writeReceipt(delivery);
    this.outstanding = null;
  }
  /** On failure the work stays unconsumed; the collector finds it in the session and writes again. */
  async writeReceipt({ id, workIds }) {
    try {
      await admitDelivery(id, workIds, this.currentSpawnId, this.receiptsPath);
      await this.clearFault("admission");
    } catch (error) {
      await this.recordFault("admission", error);
    }
  }
  enqueueCollector(deliverAs, generation, signal, discover) {
    const run = this.drainTail.then(async () => {
      const completed = await this.collectAndPublish(deliverAs, generation, signal, discover);
      if (completed && this.requestIsCurrent(generation, signal) && this.discoveryRevision === this.reconciledRevision) await this.clearFault("scan");
    });
    this.drainTail = run.catch(() => void 0);
    return run;
  }
  requestIsCurrent(generation, signal) {
    return this.running && this.generation === generation && !signal?.aborted;
  }
  canContinue(deliverAs, generation, signal) {
    return this.requestIsCurrent(generation, signal) && this.mayDeliver(deliverAs);
  }
  /** The whole rule for when a delivery may be handed to Pi. */
  mayDeliver(deliverAs) {
    if (!this.host || this.outstanding) return false;
    if (deliverAs === "steer") return this.gate === "fresh" || this.gate === "open";
    return this.gate === "open" && this.prompt.msLeft() === 0 && this.host.isIdle();
  }
  /**
   * Drop what the session already holds: Pi died before the receipt was written, or the write
   * failed. Its receipt is written now.
   */
  async withoutArrived(items) {
    if (!items.length || !this.host) return items;
    const owed = new Set(items.map((item) => item.workId));
    const missing = arrivedDeliveries(this.host).filter(({ workIds }) => workIds.some((id) => owed.has(id)));
    for (const delivery of missing) await this.writeReceipt(delivery);
    const inSession = new Set(missing.flatMap(({ workIds }) => workIds));
    return items.filter((item) => !inSession.has(item.workId));
  }
  async collectEligible(scan) {
    const owedStates = scan.rows.filter(isBackgroundLaunch);
    const [bash, own] = await Promise.all([this.readBash(), this.readConsumption([this.currentSpawnId])]);
    const open2 = (key, consumed2, reserved2) => !consumed2.has(key) && !reserved2.has(key);
    const undecided = owedStates.some((row) => row.terminal !== null && open2(launchKey(row.id, launchNumber(row)), own.consumed, own.reserved)) || scan.moved.some((ref) => open2(launchKey(ref.id, ref.n), own.consumed, own.reserved));
    const { consumed, reserved } = undecided && this.parentIds.size > 1 ? await this.readConsumption(this.parentIds) : own;
    const correlated = new Set(owedStates.map((row) => row.originating_bash_id).filter((id) => !!id));
    const eligible = [];
    const push = (row) => {
      if (row.terminal === null) return;
      eligible.push({
        id: row.id,
        workId: launchKey(row.id, launchNumber(row)),
        n: launchNumber(row),
        kind: "spawn",
        status: row.status,
        reportPath: resolveReportPath(row),
        usageLimitPath: row.status === "failed" ? resolveUsageLimitPath(row) : void 0,
        label: `${row.agent ?? "spawn"}${row.model ? ` (${row.model})` : ""}`,
        duration: formatDurationSecs(totalDurationSecs(row)),
        exitCode: row.terminal.exit_code,
        error: row.terminal.error ?? void 0,
        failurePointer: failurePointer(row)
      });
    };
    for (const row of owedStates) {
      const key = launchKey(row.id, launchNumber(row));
      if (row.terminal !== null && consumed.has(key)) this.candidates.delete(key);
      if (open2(key, consumed, reserved)) push(row);
    }
    for (const ref of scan.moved) {
      const key = launchKey(ref.id, ref.n);
      if (consumed.has(key)) {
        this.candidates.delete(key);
        continue;
      }
      if (!open2(key, consumed, reserved)) continue;
      const archived = await this.readArchivedRow(ref);
      if (archived && isBackgroundLaunch(archived)) push(archived);
    }
    for (const record of Object.values(bash.records)) {
      const outcome = bashOutcome(record);
      if (isTrackedBackground(record) && isTerminalBashStatus(record.status) && record.notification_consumed_at_ms == null && !correlated.has(record.bash_id) && !consumed.has(record.bash_id)) eligible.push({
        id: record.bash_id,
        workId: record.bash_id,
        kind: "bash",
        status: outcome.status,
        label: record.command,
        duration: formatDurationSecs(((record.ended_at_ms ?? Date.now()) - record.started_at_ms) / 1e3),
        exitCode: outcome.exit_code ?? void 0,
        error: outcome.error
      });
    }
    return eligible;
  }
  /** Launch `ref`'s archived row, if it names this launch and a parent this session owns. */
  async readArchivedRow(ref) {
    const value = await readPrivateJson(resolveLaunchArchivePath(ref.id, ref.n));
    if (value === void 0) return void 0;
    const row = parseSpawnStateFile(value);
    if (!row || row.id !== ref.id || launchNumber(row) !== ref.n) throw Error(`invalid launch archive: ${ref.id}:${ref.n}`);
    return row.parent_id && this.parentIds.has(row.parent_id) && row.terminal !== null ? row : void 0;
  }
  async collectAndPublish(deliverAs, generation, signal, discover) {
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    const mayRead = () => this.canContinue(deliverAs, generation, signal);
    const discovered = discover ? await this.discoverChildStates(mayRead) : void 0;
    const initialScan = discovered ?? await this.readCandidateStates(this.candidates.values(), mayRead);
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    const initial = await this.withoutArrived(await this.collectEligible(initialScan));
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    if (!initial.length) return true;
    const candidates = [];
    let mandatoryBytes = 0;
    for (const item of initial) {
      if (candidates.length >= MAX_NOTIFICATION_MEMBERS) break;
      const separatorBytes2 = candidates.length ? Buffer.byteLength(NOTIFICATION_SEPARATOR) : 0;
      const itemMandatoryBytes = mandatoryNotificationBytes(item);
      if (mandatoryBytes + separatorBytes2 + itemMandatoryBytes > MAX_NOTIFICATION_BYTES) break;
      candidates.push({ item, mandatoryBytes: itemMandatoryBytes });
      mandatoryBytes += separatorBytes2 + itemMandatoryBytes;
    }
    if (!candidates.length) return true;
    const selected = [];
    const separatorBytes = Buffer.byteLength(NOTIFICATION_SEPARATOR);
    let renderedBytes = 0;
    let remainingMandatoryBytes = candidates.reduce((total, candidate) => total + candidate.mandatoryBytes, 0);
    for (const [index, candidate] of candidates.entries()) {
      if (!this.canContinue(deliverAs, generation, signal)) break;
      const leadingSeparatorBytes = index ? separatorBytes : 0;
      remainingMandatoryBytes -= candidate.mandatoryBytes;
      const remainingCandidates = candidates.length - index;
      const remainingSeparatorBytes = (remainingCandidates - 1) * separatorBytes;
      const optionalBytes = MAX_NOTIFICATION_BYTES - renderedBytes - leadingSeparatorBytes - candidate.mandatoryBytes - remainingMandatoryBytes - remainingSeparatorBytes;
      const maxBytes = candidate.mandatoryBytes + Math.floor(optionalBytes / remainingCandidates);
      const { item } = candidate;
      const content2 = item.kind === "spawn" ? await this.renderSpawnNotification(item, maxBytes) : formatBashNotification(item, maxBytes);
      if (!content2) throw Error(`notification mandatory frame exceeded reservation: ${item.id}`);
      selected.push({ item, content: content2 });
      renderedBytes += leadingSeparatorBytes + Buffer.byteLength(content2);
    }
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    if (!selected.length) return true;
    const correlation = selected.some(({ item }) => item.kind === "bash") ? await this.discoverChildStates(mayRead) : void 0;
    const freshScan = correlation ?? await this.readCandidateStates(selected.flatMap(({ item }) => item.kind === "spawn" ? [{ id: item.id, n: item.n }] : []), mayRead);
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    const fresh = await this.collectEligible(freshScan);
    if (!this.canContinue(deliverAs, generation, signal)) return false;
    const freshItems = new Map(fresh.map((item) => [notificationKey(item), item]));
    const canPublishBash = correlation !== void 0 && correlation.revision === this.discoveryRevision && correlation.revision === this.reconciledRevision;
    const batch = selected.filter(({ item }) => {
      const current = freshItems.get(notificationKey(item));
      return current !== void 0 && sameNotification(item, current) && (item.kind !== "bash" || canPublishBash);
    });
    if (!batch.length) return true;
    const content = batch.map(({ content: memberContent }) => memberContent).join(NOTIFICATION_SEPARATOR);
    if (!this.canContinue(deliverAs, generation, signal) || !content) return false;
    const deliveryId = randomUUID();
    const workIds = batch.map(({ item }) => item.workId);
    this.outstanding = { id: deliveryId, workIds };
    try {
      this.pi.sendMessage(
        {
          customType: DELIVERY_TYPE,
          content,
          display: true,
          details: { delivery_id: deliveryId, work_ids: workIds }
        },
        { triggerTurn: true, deliverAs }
      );
    } catch (error) {
      this.outstanding = null;
      throw error;
    }
    return true;
  }
  async renderSpawnNotification(item, maxBytes) {
    const reportPath = item.reportPath;
    const report = await readBoundedReport(reportPath);
    const usageLimit = item.usageLimitPath ? await readUsageLimitMessage(item.usageLimitPath) : void 0;
    const frame = spawnNotificationFrame(item, report.text, usageLimit);
    if (report.truncated) frame.truncationNotice = spawnReportTruncationNotice(item.id);
    return renderNotificationFrame(frame, maxBytes);
  }
  async readBash() {
    return readBashRecords(this.currentSpawnId, this.bashRecordsPath);
  }
  /**
   * Union the consumption sources of the given parents, as core's
   * `owed_consumed_ids` does. Writes stay on the current spawn: its receipts, its
   * cleared file, its fault file.
   */
  async readConsumption(parents) {
    const targets = [...new Set(parents)].sort();
    const sources = await Promise.all(targets.flatMap((parentId) => CONSUMPTION_SOURCES.map((source) => this.readConsumptionSource(parentId, source))));
    const consumed = /* @__PURE__ */ new Set();
    const leases = [];
    for (const result of sources) {
      if (!result) continue;
      for (const id of result.consumed) consumed.add(id);
      leases.push(...result.leases);
    }
    return { consumed, reserved: await reservedLaunchKeys(leases) };
  }
  /**
   * Read one source for one parent. A damaged file from an older generation is
   * logged once and skipped, as core's `owed_consumed_ids` skips each source; this
   * spawn's own files stay fail-closed so unknown evidence cannot publish.
   *
   * IDs come back as ledger keys: a legacy file's bare entry is a bash task as written
   * and a spawn's launch 1 (`legacyEntryKeys`).
   */
  async readConsumptionSource(parentId, source) {
    try {
      switch (source) {
        case "receipts":
          return { consumed: [...admittedWorkIds(await readDeliveryReceipts(parentId))], leases: [] };
        case "legacy-receipts":
          return { consumed: [...admittedWorkIds(await readLegacyDeliveryReceipts(parentId))].flatMap(legacyEntryKeys), leases: [] };
        case "observations":
        case "legacy-observations": {
          const observed = source === "observations" ? await readCurrentObservations(parentId) : await readLegacyObservations(parentId);
          return { consumed: observed.observed_launches, leases: Object.values(observed.wait_reservations ?? {}) };
        }
        case "cleared":
          return { consumed: [...await this.readCleared(parentId)], leases: [] };
        case "legacy-cleared":
          return { consumed: [...await this.readLegacyCleared(parentId)].flatMap(legacyEntryKeys), leases: [] };
      }
    } catch (error) {
      if (parentId === this.currentSpawnId) throw error;
      const key = `${parentId}:${source}`;
      if (!this.skippedSources.has(key)) {
        this.skippedSources.add(key);
        this.logWarning(`skipping ${source} for ${parentId}: ${String(error)}`);
      }
      return void 0;
    }
  }
  /** Cleared launch keys across every owned parent, as `/spawn` hides them. */
  async readClearedUnion() {
    const cleared = /* @__PURE__ */ new Set();
    for (const parentId of [...this.parentIds].sort()) {
      for (const source of ["cleared", "legacy-cleared"]) {
        for (const key of (await this.readConsumptionSource(parentId, source))?.consumed ?? []) cleared.add(key);
      }
    }
    return cleared;
  }
  async readCleared(spawnId = this.currentSpawnId) {
    const value = await readPrivateJson(
      spawnId === this.currentSpawnId ? this.clearedPath : resolveClearedLaunchesPath(spawnId)
    );
    if (value === void 0) return /* @__PURE__ */ new Set();
    const file = value;
    if (file.v !== 1 || file.spawn_id !== spawnId || !Array.isArray(file.cleared_launches) || !Number.isFinite(file.updated_at_ms) || !file.cleared_launches.every((id) => typeof id === "string")) throw Error("invalid cleared launch evidence");
    return new Set(file.cleared_launches);
  }
  /** Older builds' `cleared-spawns.json`: bare spawn IDs, read-only. */
  async readLegacyCleared(spawnId) {
    const value = await readPrivateJson(resolveLegacyClearedSpawnsPath(spawnId));
    if (value === void 0) return /* @__PURE__ */ new Set();
    const file = value;
    if (file.v !== 1 || file.spawn_id !== spawnId || !Array.isArray(file.cleared_spawn_ids) || !Number.isFinite(file.updated_at_ms) || !file.cleared_spawn_ids.every((id) => typeof id === "string")) throw Error("invalid cleared spawn evidence");
    return new Set(file.cleared_spawn_ids);
  }
  async discoverChildStates(mayRead = () => true) {
    const revision = ++this.discoveryRevision;
    try {
      const candidates = /* @__PURE__ */ new Map();
      const scan = { rows: [], moved: [] };
      if (existsSync(this.spawnsDir)) {
        for (const name of (await readdir(this.spawnsDir)).sort()) {
          if (!mayRead()) break;
          if (!name.startsWith("p")) continue;
          const value = await readPrivateJson(path3.join(this.spawnsDir, name, "state.json"));
          if (value === void 0) continue;
          this.addScanned(name, value, scan, candidates);
        }
      }
      if (mayRead() && this.discoveryRevision === revision) {
        this.candidates = candidates;
        this.reconciledRevision = revision;
      }
      return { ...scan, revision };
    } catch (error) {
      this.discoveryRevision++;
      throw error;
    }
  }
  /**
   * Reread the state of every spawn named by `refs`: a spawn whose `launch.n` moved shows up
   * under its new launch, and the launches it moved past are found through `owed_launches`.
   */
  async readCandidateStates(refs, mayRead) {
    const scan = { rows: [], moved: [] };
    for (const name of [...new Set([...refs].map((ref) => ref.id))].sort()) {
      if (!mayRead()) break;
      const value = await readPrivateJson(path3.join(this.spawnsDir, name, "state.json"));
      for (const [key, ref] of this.candidates) if (ref.id === name) this.candidates.delete(key);
      if (value === void 0) continue;
      this.addScanned(name, value, scan, this.candidates);
    }
    return scan;
  }
  /** Add one spawn's state to a scan: its current row if this session owns it, and its owed launches. */
  addScanned(name, value, scan, candidates) {
    const { state, moved } = this.parseOwnedChild(name, value);
    if (state) {
      scan.rows.push(state);
      if (isBackgroundLaunch(state)) {
        const ref = { id: name, n: launchNumber(state) };
        candidates.set(launchKey(ref.id, ref.n), ref);
      }
    }
    for (const ref of moved) {
      scan.moved.push(ref);
      candidates.set(launchKey(ref.id, ref.n), ref);
    }
  }
  parseOwnedChild(name, value) {
    const ours = (parent) => typeof parent === "string" && this.parentIds.has(parent);
    const loose = value;
    const owedAtAll = Array.isArray(loose?.owed_launches) && loose.owed_launches.some((entry) => ours(entry?.parent_id));
    if (value && typeof value === "object" && loose?.id === name && "parent_id" in value && (loose.parent_id === null || typeof loose.parent_id === "string") && (loose.parent_id === null || !ours(loose.parent_id)) && !owedAtAll) return { moved: [] };
    const state = parseSpawnStateFile(value);
    if (!state || state.id !== name) throw Error(`invalid spawn state: ${name}`);
    const moved = (state.owed_launches ?? []).filter((entry) => this.parentIds.has(entry.parent_id)).map((entry) => ({ id: name, n: entry.n }));
    return { state: state.parent_id && this.parentIds.has(state.parent_id) ? state : void 0, moved };
  }
  logWarning(error) {
    process.stderr.write(`[meridian-spawn-watch] ${String(error)}
`);
  }
  async recordFault(operation, error) {
    this.logWarning(error);
    try {
      await writeJsonAtomic(path3.join(this.bashDir, "delivery-fault.json"), {
        v: 1,
        spawn_id: this.currentSpawnId,
        operation,
        error: String(error)
      });
    } catch (writeError) {
      this.logWarning(writeError);
    }
  }
  async clearFault(operation) {
    const file = path3.join(this.bashDir, "delivery-fault.json");
    const value = await readPrivateJson(file);
    if (!value || !value.error || value.operation !== operation) return;
    await writeJsonAtomic(file, { v: 1, spawn_id: this.currentSpawnId, operation: null, error: null });
  }
};
function wasStopped(reply) {
  return reply.stopReason === "error" || reply.stopReason === "aborted";
}
function arrivedDeliveries(host) {
  return host.sessionManager.getEntries().flatMap((entry) => {
    if (entry.type !== "custom_message" || entry.customType !== DELIVERY_TYPE) return [];
    const details = entry.details;
    const workIds = details?.work_ids;
    return typeof details?.delivery_id === "string" && Array.isArray(workIds) && workIds.every((id) => typeof id === "string") ? [{ id: details.delivery_id, workIds }] : [];
  });
}
async function readUsageLimitMessage(file) {
  try {
    const value = JSON.parse(await readFile2(file, "utf8"));
    return value?.v === 1 && typeof value.limit?.message === "string" ? value.limit.message : void 0;
  } catch {
    return void 0;
  }
}
async function readBoundedReport(reportPath) {
  let report;
  try {
    report = await open(reportPath, "r");
  } catch (error) {
    if (error.code === "ENOENT") return { text: null, truncated: false };
    throw error;
  }
  try {
    const buffer = Buffer.alloc(MAX_REPORT_BYTES + 1);
    let bytesRead = 0;
    while (bytesRead < buffer.length) {
      const chunk = await report.read(buffer, bytesRead, buffer.length - bytesRead, null);
      if (chunk.bytesRead === 0) break;
      bytesRead += chunk.bytesRead;
    }
    return {
      text: buffer.subarray(0, Math.min(bytesRead, MAX_REPORT_BYTES)).toString("utf8").trim() || null,
      truncated: bytesRead > MAX_REPORT_BYTES
    };
  } finally {
    await report.close();
  }
}
function failurePointer(row) {
  const agent = row.agent?.trim();
  if (!agent || row.status !== "failed" && row.status !== "timed_out") return void 0;
  return `If the model or its harness is the problem (quota, outage, sign-in, won't start): meridian spawn subagents ${agent}`;
}
function notificationKey(item) {
  return `${item.kind}:${item.workId}`;
}
function sameNotification(left, right) {
  return left.kind === right.kind && left.id === right.id && left.status === right.status && left.label === right.label && left.duration === right.duration && left.exitCode === right.exitCode && left.error === right.error;
}
function notificationOutcome(item) {
  const code = item.exitCode === void 0 ? "" : `exit ${item.exitCode}, `;
  return `${code}${item.duration}${item.error === void 0 ? "" : "; result error"}`;
}
function spawnNotificationFrame(item, report, usageLimit) {
  const details = [`Worker: ${item.label}`];
  if (item.error) details.push(`Failure: ${item.error}`);
  if (usageLimit) {
    details.push(`Usage limit: ${usageLimit}`, `To continue this spawn: meridian spawn --continue ${item.id} -p "continue"`);
  }
  if (item.failurePointer) details.push(item.failurePointer);
  details.push("", report || "No durable report content was published.");
  return {
    prefix: `${item.id} ${item.status} (${notificationOutcome(item)})`,
    detail: details.join("\n"),
    truncationNotice: `[Optional spawn details truncated to fit ${MAX_NOTIFICATION_BYTES} UTF-8 bytes.]`,
    lookup: `Full report: meridian spawn report show ${item.id}
Transcript: meridian session log ${item.id}`
  };
}
function spawnReportTruncationNotice(id) {
  return [
    `[Report truncated after ${MAX_REPORT_BYTES} bytes; full report: meridian spawn report show ${id}]`,
    `[Optional spawn details truncated to fit ${MAX_NOTIFICATION_BYTES} UTF-8 bytes.]`
  ].join("\n");
}
function bashNotificationFrame(item) {
  return {
    prefix: `Background bash ${item.id} ${item.status} (${notificationOutcome(item)}).`,
    detail: [item.error ? `Failure: ${item.error}` : "", `Command: ${item.label}`].filter(Boolean).join("\n"),
    truncationNotice: `[Optional Bash details truncated to fit ${MAX_NOTIFICATION_BYTES} UTF-8 bytes.]`,
    lookup: `Full output: bash_manage({action: "output", bash_id: "${item.id}"})`
  };
}
function formatBashNotification(item, maxBytes) {
  return renderNotificationFrame(bashNotificationFrame(item), maxBytes);
}
function mandatoryNotificationBytes(item) {
  const frame = item.kind === "spawn" ? spawnNotificationFrame(item, null) : bashNotificationFrame(item);
  if (item.kind === "spawn") {
    frame.truncationNotice = spawnReportTruncationNotice(item.id);
  }
  return Buffer.byteLength(`${frame.prefix}

${frame.truncationNotice}
${frame.lookup}`);
}
function renderNotificationFrame(frame, maxBytes) {
  const full = `${frame.prefix}
${frame.detail}
${frame.lookup}`;
  if (Buffer.byteLength(full) <= maxBytes) return full;
  const detailPrefix = `${frame.prefix}
`;
  const suffix = `
${frame.truncationNotice}
${frame.lookup}`;
  const fixedBytes = Buffer.byteLength(detailPrefix) + Buffer.byteLength(suffix);
  if (fixedBytes > maxBytes) return void 0;
  const detail = truncateUtf8(frame.detail, maxBytes - fixedBytes).trimEnd();
  return `${detailPrefix}${detail}${suffix}`;
}
function truncateUtf8(value, maxBytes) {
  const encoded = Buffer.from(value);
  if (encoded.length <= maxBytes) return value;
  let end = maxBytes;
  while (end > 0 && (encoded[end] & 192) === 128) end--;
  return encoded.subarray(0, end).toString("utf8");
}
function formatSpawnStatus(row, theme) {
  const status = String(row.status ?? "unknown").toLowerCase();
  const dim = (value) => theme.fg("dim", value);
  const success = (value) => theme.fg("success", value);
  const error = (value) => theme.fg("error", value);
  const warning = (value) => theme.fg("warning", value);
  if (row.terminal === null) return success(`\u25CF ${status}`);
  if (status === "succeeded") return dim("\u2713 succeeded");
  if (status === "failed") return error("\u2717 failed");
  if (status === "cancelled" || status === "canceled") return warning(`\u2717 ${status}`);
  if (status === "timed_out") return error("\u2717 timed_out");
  return dim(`\u2713 ${status}`);
}
function renderSpawnPreview(row, theme) {
  const dim = (value) => theme.fg("dim", value);
  const lines = [
    `${theme.fg("accent", row.id)} ${formatSpawnStatus(row, theme)} ${dim(formatDurationSecs(totalDurationSecs(row)))}`,
    dim(`${row.agent ?? "spawn"}${row.model ? ` \xB7 ${row.model}` : ""}`)
  ];
  if (row.originating_bash_id) lines.push(dim(`launched by ${row.originating_bash_id}`));
  if (row.started_at) lines.push(dim(`started ${row.started_at}`));
  if (row.terminal?.finished_at) lines.push(dim(`finished ${row.terminal.finished_at}`));
  return lines;
}
var SPAWN_PANEL_COLUMNS = [
  { header: "ID", width: 10, render: (row, theme, selected) => theme ? selected ? theme.fg("accent", row.id) : theme.fg("dim", row.id) : row.id },
  { header: "STATUS", width: 14, render: (row, theme) => theme ? formatSpawnStatus(row, theme) : String(row.status ?? "") },
  { header: "DUR", width: 8, render: (row, theme) => theme ? theme.fg("dim", formatDurationSecs(totalDurationSecs(row))) : formatDurationSecs(totalDurationSecs(row)), align: "right" },
  { header: "AGENT", width: 16, render: (row) => String(row.agent ?? "") },
  { header: "MODEL", width: 24, render: (row, theme) => theme ? theme.fg("dim", String(row.model ?? "")) : String(row.model ?? "") },
  { header: "\u2190 BASH", width: 10, render: (row, theme) => theme ? theme.fg("dim", String(row.originating_bash_id ?? "")) : String(row.originating_bash_id ?? "") }
];
function meridianSpawnWatchExtension(pi) {
  const runtime = new SpawnWatchRuntime(pi);
  pi.on?.("session_start", (_event, ctx) => runtime.sessionOpened(ctx));
  pi.on?.("input", (event) => runtime.inputReceived(event));
  pi.on?.("agent_start", () => runtime.runStarted());
  pi.on?.("agent_end", (event) => runtime.attemptEnded(event.messages));
  pi.on?.("session_compact_failed", (event, ctx) => {
    if (ctx.mode === "tui" && event.aborted && event.reason !== "manual") runtime.autoCompactionCancelled();
  });
  pi.on?.("agent_settled", (event, ctx) => runtime.runSettled(event.aborted, ctx));
  pi.on?.("turn_end", async (event, ctx) => {
    if (event.outcome !== "completed" || event.toolResults.length === 0 || ctx.signal?.aborted) return;
    await runtime.deliverAtBoundary(ctx, ctx.signal);
  });
  pi.on?.("context", (_event, ctx) => runtime.confirmArrival(ctx));
  pi.on?.("session_shutdown", () => runtime.stop());
  pi.registerCommand("spawn", {
    description: "List Meridian spawns correlated to this Pi session.",
    handler: async (_args, ctx) => {
      const loadRows = async () => runtime.rows();
      if (!hasTaskPanelUI(ctx)) {
        const rows = await loadRows();
        const text = rows.length ? renderTable(SPAWN_PANEL_COLUMNS, rows, 100).join("\n") : "No correlated Meridian spawns.";
        showTaskText(ctx, text);
        return;
      }
      await openTaskPanel(ctx, {
        title: "Meridian /spawn \u2014 correlated spawns",
        columns: SPAWN_PANEL_COLUMNS,
        loadRows,
        getRowId: (row) => row.id,
        renderPreview: renderSpawnPreview,
        emptyMessage: "No correlated Meridian spawns.",
        footer: "enter logs \xB7 c clear \xB7 j/k select \xB7 r refresh \xB7 q close",
        onClear: async () => {
          const cleared = await runtime.clearFinished();
          ctx.ui?.notify?.(`cleared ${cleared} finished spawn(s)`, "info");
        },
        onEnter: async (row) => {
          await openLogOverlay(ctx, {
            title: `Spawn log ${row.id}`,
            initialFollow: row.terminal === null,
            refreshIntervalMs: 2e3,
            streams: [
              {
                id: "log",
                label: "log",
                loadText: async () => {
                  const result = await runMeridianCommand(["session", "log", row.id], 15e3);
                  const text = (result.stdout || result.stderr).trimEnd();
                  if (text) return text;
                  const showResult = await runMeridianCommand(["spawn", "show", "--no-observe", row.id], 15e3);
                  return (showResult.stdout || showResult.stderr).trimEnd() || `No output for ${row.id}`;
                }
              }
            ]
          });
        }
      });
    }
  });
  pi.registerCommand("spawn:clear", {
    description: "Clear finished correlated Meridian spawns from /spawn.",
    handler: async (_args, ctx) => {
      const cleared = await runtime.clearFinished();
      ctx.ui.notify(`cleared ${cleared} finished spawn(s)`, "info");
    }
  });
  pi.registerCommand("spawn:show", {
    description: "Show a correlated Meridian spawn.",
    handler: async (args, ctx) => {
      const result = await runMeridianCommand(["spawn", "show", "--no-observe", args.trim()], 15e3);
      ctx.ui.notify(result.stdout || result.stderr, result.exitCode === 0 ? "info" : "error");
    }
  });
  pi.registerCommand("spawn:wait", {
    description: "Wait for a correlated Meridian spawn.",
    handler: async (args, ctx) => {
      const result = await runMeridianCommand(["spawn", "wait", "--no-observe", args.trim()], 6e4);
      ctx.ui.notify(result.stdout || result.stderr, result.exitCode === 0 ? "info" : "error");
    }
  });
  pi.registerCommand("spawn:cancel", {
    description: "Cancel a correlated Meridian spawn.",
    handler: async (args, ctx) => {
      const result = await runMeridianCommand(["spawn", "cancel", "--no-observe", args.trim()], 15e3);
      ctx.ui.notify(result.stdout || result.stderr, result.exitCode === 0 ? "info" : "error");
    }
  });
  pi.registerCommand("spawn:log", {
    description: "Show recent log for a correlated Meridian spawn.",
    handler: async (args, ctx) => {
      const result = await runMeridianCommand(["session", "log", args.trim()], 15e3);
      ctx.ui.notify(result.stdout || result.stderr, result.exitCode === 0 ? "info" : "error");
    }
  });
}
export {
  SpawnWatchRuntime,
  meridianSpawnWatchExtension as default
};
