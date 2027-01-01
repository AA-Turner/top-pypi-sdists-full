// extensions/managed-bash/src/index.ts
import { Type as Type5 } from "typebox";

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

// extensions/shared/task_outcome.ts
var UNSPECIFIED_EXECUTION_FAILURE = "unspecified execution failure";
var MISSING_EXIT_EVIDENCE = "exit code unavailable";
function bashOutcome(record) {
  const error = record.execution_error !== void 0 ? record.execution_error.trim() ? record.execution_error : UNSPECIFIED_EXECUTION_FAILURE : record.status === "exited" && record.exit_code === null ? MISSING_EXIT_EVIDENCE : void 0;
  return { status: record.status, exit_code: record.exit_code, ...error === void 0 ? {} : { error } };
}
function outcomeErrorText(outcome) {
  if (outcome.error === void 0) return void 0;
  return outcome.error.trim() ? outcome.error : UNSPECIFIED_EXECUTION_FAILURE;
}
function outcomeIsError(outcome) {
  return outcomeErrorText(outcome) !== void 0 || outcome.status === "killed" || outcome.status === "aborted" || outcome.status === "timed_out" || outcome.status === "failed" || outcome.status === "cancelled" || outcome.status === "error" || outcome.exit_code != null && outcome.exit_code !== 0;
}
function describeOutcome(id, outcome) {
  return `${id}: ${outcome.status}${outcome.exit_code == null ? "" : ` (exit code ${outcome.exit_code})`}`;
}

// extensions/managed-bash/src/meridian_hold.ts
import { readdir } from "fs/promises";
import path3 from "path";
import { Value } from "typebox/value";

// extensions/shared/process_identity.ts
import { execFile } from "child_process";
import { promisify } from "util";
import { Type } from "typebox";
var execFileAsync = promisify(execFile);
var OwnerIdentity = {
  owner_pid: Type.Integer({ minimum: 1 }),
  owner_birth_epoch: Type.Number({ exclusiveMinimum: 0 })
};
var BashHoldSchema = Type.Object({ v: Type.Literal(1), ...OwnerIdentity });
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
function resolvePiBashDir(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolveStateRoot(), "pi-bash", spawnId);
}
function resolveBashHoldDir(bashId, spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "holds", bashId);
}
function resolveBashRecordsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "bash-records.json");
}
function resolveDeliveryReceiptsPath(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "launch-receipts.json");
}
function resolveBashLogsDir(spawnId = currentSpawnIdFromEnv()) {
  return path2.join(resolvePiBashDir(spawnId), "logs");
}

// extensions/managed-bash/src/meridian_hold.ts
var MAX_HOLD_MIN = 55;
var HOLD_DIR_ENV = "_MERIDIAN_PI_BASH_HOLD_DIR";
async function taskHoldsMeridianCommand(sessionSpawnId, bashId) {
  const dir = resolveBashHoldDir(bashId, sessionSpawnId);
  const names = await readdir(dir).catch((error) => {
    if (error.code === "ENOENT") return [];
    throw error;
  });
  for (const name of names) {
    if (!name.endsWith(".json")) continue;
    const hold = await readPrivateJson(path3.join(dir, name)).catch(() => void 0);
    if (Value.Check(BashHoldSchema, hold) && await ownerIsAlive(hold)) return true;
  }
  return false;
}

// extensions/managed-bash/src/bash_runtime.ts
import { rm } from "fs/promises";
import { randomBytes } from "crypto";
import { StringDecoder } from "string_decoder";

// extensions/shared/ids.ts
function isBashId(value) {
  return typeof value === "string" && /^b-[0-9a-f]{8}$/i.test(value);
}
function isSpawnId(value) {
  return typeof value === "string" && /^p\d+$/.test(value);
}
function classifyWorkId(value) {
  if (isBashId(value)) return "bash";
  if (isSpawnId(value)) return "spawn";
  return null;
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

// extensions/shared/delivery_receipts.ts
import { Type as Type3 } from "typebox";
import { Value as Value3 } from "typebox/value";

// extensions/shared/schemas.ts
import { Type as Type2 } from "typebox";
import { Value as Value2 } from "typebox/value";
var BashRecordsFileSchema = Type2.Object({
  v: Type2.Literal(1),
  spawn_id: Type2.String(),
  updated_at_ms: Type2.Number(),
  runtime_error: Type2.Optional(Type2.String()),
  records: Type2.Record(Type2.String(), Type2.Object({
    bash_id: Type2.String(),
    command: Type2.String(),
    cwd: Type2.String(),
    pid: Type2.Union([Type2.Integer({ minimum: 1 }), Type2.Null()]),
    status: Type2.Union([Type2.Literal("running"), Type2.Literal("exited"), Type2.Literal("killed"), Type2.Literal("timed_out")]),
    is_background: Type2.Boolean(),
    is_tracked: Type2.Boolean(),
    exit_code: Type2.Union([Type2.Integer(), Type2.Null()]),
    started_at_ms: Type2.Number(),
    ended_at_ms: Type2.Union([Type2.Number(), Type2.Null()]),
    log_path: Type2.String(),
    stdout_log_path: Type2.String(),
    stderr_log_path: Type2.String(),
    log_bytes: Type2.Integer({ minimum: 0 }),
    timeout_min: Type2.Number(),
    ping_sent_at_ms: Type2.Optional(Type2.Union([Type2.Number(), Type2.Null()])),
    notification_consumed_at_ms: Type2.Optional(Type2.Union([Type2.Number(), Type2.Null()])),
    execution_error: Type2.Optional(Type2.String())
  }))
});
function parseBashRecordsFile(value) {
  if (!Value2.Check(BashRecordsFileSchema, value)) return null;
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
var SpawnStateFileSchema = Type2.Object({
  id: Type2.String(),
  parent_id: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  model: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  agent: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  status: Type2.String(),
  started_at: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  terminal: Type2.Union([
    Type2.Object({
      // Terminal status lives ONLY at the top level; `terminal` presence is
      // the completion discriminant. Vocabulary is owned by Meridian, not Pi.
      exit_code: Type2.Number(),
      finished_at: Type2.String(),
      published_at: Type2.String(),
      duration_secs: Type2.Optional(Type2.Union([Type2.Number(), Type2.Null()])),
      total_cost_usd: Type2.Optional(Type2.Union([Type2.Number(), Type2.Null()])),
      error: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()]))
    }),
    Type2.Null()
  ]),
  originating_bash_id: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  // Only a background child is owed back: a launcher that waited saw the result.
  launch_mode: Type2.Optional(Type2.Union([Type2.String(), Type2.Null()])),
  // State v4: which launch the flat row describes. Absent on a v3 row (launch 1, top level).
  launch: Type2.Optional(Type2.Object({ n: Type2.Number() })),
  // State v4: background launches a continue moved past while still owed. Their rows are the archives.
  owed_launches: Type2.Optional(Type2.Array(Type2.Object({ n: Type2.Number(), parent_id: Type2.String() }))),
  // State v4: durations of the launches before the current one. A spawn's duration is this plus the current launch's.
  prior_usage: Type2.Optional(Type2.Object({ duration_secs: Type2.Optional(Type2.Number()) }))
});
function isTerminalBashStatus(status) {
  return status === "exited" || status === "killed" || status === "timed_out";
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
async function readDeliveryReceipts(spawnId = currentSpawnIdFromEnv(), file = resolveDeliveryReceiptsPath(spawnId)) {
  const value = await readPrivateJson(file);
  if (value === void 0) return { v: 1, spawn_id: spawnId, messages: {} };
  if (!Value3.Check(ReceiptsSchema, value) || value.spawn_id !== spawnId) throw Error("invalid delivery receipts");
  return value;
}
function admittedWorkIds(receipts) {
  return new Set(Object.values(receipts.messages).flat());
}

// extensions/managed-bash/src/bash_log_store.ts
import { constants } from "fs";
import { mkdir as mkdir2, open, stat, writeFile as writeFile2 } from "fs/promises";
import path4 from "path";
var BashLogStore = class {
  constructor(logsDir) {
    this.logsDir = logsDir;
  }
  logsDir;
  async create(bashId) {
    await mkdir2(this.logsDir, { recursive: true });
    const paths = this.pathsFor(bashId);
    await Promise.all([
      writeFile2(paths.combined, "", "utf-8"),
      writeFile2(paths.stdout, "", "utf-8"),
      writeFile2(paths.stderr, "", "utf-8")
    ]);
    return paths;
  }
  async append(paths, stream, chunk) {
    await Promise.all([
      writeFile2(paths.combined, chunk, { encoding: "utf-8", flag: "a" }),
      writeFile2(paths[stream], chunk, { encoding: "utf-8", flag: "a" })
    ]);
    return (await stat(paths.combined)).size;
  }
  async readResult(paths, stream, maxBytes) {
    return readLogResult(paths[stream], maxBytes);
  }
  pathsFor(bashId) {
    return {
      combined: path4.join(this.logsDir, `${bashId}.log`),
      stdout: path4.join(this.logsDir, `${bashId}.stdout.log`),
      stderr: path4.join(this.logsDir, `${bashId}.stderr.log`)
    };
  }
};
async function readLogResult(filePath, maxBytes) {
  let file;
  try {
    file = await open(filePath, constants.O_RDONLY | constants.O_NONBLOCK);
    const info = await file.stat();
    if (!info.isFile()) throw new Error(`Not a regular log file: ${filePath}`);
    const size = info.size;
    const length = Math.max(0, Math.min(size, Math.floor(maxBytes)));
    const buffer = Buffer.alloc(length);
    let bytesRead = 0;
    while (bytesRead < length) {
      const read = await file.read(buffer, bytesRead, length - bytesRead, Math.max(0, size - length) + bytesRead);
      if (read.bytesRead === 0) throw new Error(`Log changed while reading: ${filePath}`);
      bytesRead += read.bytesRead;
    }
    let start = 0;
    if (size > length) while (start < bytesRead && (buffer[start] & 192) === 128) start += 1;
    return { kind: "available", text: buffer.subarray(start, bytesRead).toString("utf-8"), truncated: size > length };
  } catch (error) {
    const kind = error.code === "ENOENT" ? "missing" : "unreadable";
    return { kind, error: `Log ${kind}: ${filePath}: ${error instanceof Error ? error.message : String(error)}` };
  } finally {
    await file?.close();
  }
}
async function readLogTail(filePath, maxBytes) {
  const result = await readLogResult(filePath, maxBytes);
  if (result.kind === "unreadable") throw new Error(result.error);
  return result.kind === "available" ? result.text : "";
}

// extensions/managed-bash/src/bash_publication.ts
var NOTHING_PUBLISHED = { rows: /* @__PURE__ */ new Map() };
function withRow(base, row) {
  return { ...base, rows: new Map(base.rows).set(row.bash_id, row) };
}
function withoutRows(base, ids) {
  const rows = new Map(base.rows);
  for (const id of ids) rows.delete(id);
  return { ...base, rows };
}
function withRuntimeError(base, runtimeError) {
  return { rows: base.rows, ...runtimeError === void 0 ? {} : { runtimeError } };
}
function changeRow(id, change) {
  return (base) => {
    const row = base.rows.get(id);
    const patch = row && change(row);
    return row && patch ? withRow(base, { ...row, ...patch }) : null;
  };
}
var BashPublication = class {
  constructor(options) {
    this.options = options;
  }
  options;
  published = NOTHING_PUBLISHED;
  tail = Promise.resolve();
  get current() {
    return this.published;
  }
  publish(publication) {
    const slot = this.tail.then(async () => {
      let next;
      try {
        next = publication.stage(this.options.evidence(this.published));
        if (!next) return false;
        await this.write(next);
      } catch (error) {
        publication.fatal?.(error);
        throw error;
      }
      this.published = next;
      publication.adopted?.(next);
      return true;
    });
    this.tail = slot.then(() => void 0, () => void 0);
    return slot;
  }
  async write(next) {
    const file = {
      v: 1,
      spawn_id: this.options.spawnId,
      updated_at_ms: Date.now(),
      records: Object.fromEntries(next.rows),
      ...next.runtimeError !== void 0 ? { runtime_error: next.runtimeError } : {}
    };
    await writeJsonAtomic(this.options.path, file);
  }
};

// extensions/managed-bash/src/shell_task.ts
import { spawn as spawn2, execFile as execFile2 } from "child_process";
import { promisify as promisify2 } from "util";
var exec = promisify2(execFile2);
var TERM_WAIT_MS = 500;
var KILL_WAIT_MS = 1500;
var delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
function groupMissing(error) {
  const code = error.code;
  if (code !== "ESRCH" && code !== "EPERM") throw error;
  return code === "ESRCH";
}
var ShellTask = class {
  child;
  closed;
  exitCode = null;
  terminating = null;
  // Once the group is observed gone it never signals again: its id may be reused.
  groupGone = false;
  probeError;
  constructor(command, cwd, env) {
    this.child = spawn2(command, { cwd, env, shell: true, detached: true, stdio: ["ignore", "pipe", "pipe"] });
    this.closed = new Promise((resolve) => {
      this.child.once("error", () => {
        this.exitCode = -1;
        resolve(-1);
      });
      this.child.once("close", (code) => resolve(code ?? -1));
    });
    this.child.once("exit", (code) => {
      this.exitCode = code ?? -1;
    });
  }
  async waitForExit() {
    const code = await this.closed;
    let failingSince = null;
    for (; ; ) {
      try {
        if (!await this.hasLiveGroup()) return code;
        failingSince = null;
      } catch (error) {
        failingSince ??= performance.now();
        if (performance.now() - failingSince > KILL_WAIT_MS) throw error;
      }
      await delay(50);
    }
  }
  terminate() {
    if (!this.terminating) this.terminating = this.terminateGroup();
    return this.terminating;
  }
  async terminateGroup() {
    this.signal("SIGTERM");
    if (await this.waitUntilGone(TERM_WAIT_MS)) return;
    this.signal("SIGKILL");
    if (await this.waitUntilGone(KILL_WAIT_MS)) return;
    throw new Error("Owned shell process group did not exit after SIGKILL", { cause: this.probeError });
  }
  signal(signal) {
    const pid = this.child.pid;
    if (pid == null || this.groupGone) return;
    try {
      process.kill(-pid, signal);
    } catch (error) {
      if (groupMissing(error)) this.retire();
    }
  }
  async waitUntilGone(timeoutMs) {
    const deadline = performance.now() + timeoutMs;
    do {
      if (this.exitCode !== null && !await this.groupLooksLive()) return true;
      await delay(25);
    } while (performance.now() < deadline);
    return this.exitCode !== null && !await this.groupLooksLive();
  }
  /** A failed or timed-out `ps` (slow on a loaded host) leaves the group's state unknown: assume live and retry. */
  async groupLooksLive() {
    try {
      const live = await this.hasLiveGroup();
      this.probeError = void 0;
      return live;
    } catch (error) {
      this.probeError = error;
      return true;
    }
  }
  async hasLiveGroup() {
    const pid = this.child.pid;
    if (pid == null || this.groupGone) return false;
    try {
      process.kill(-pid, 0);
    } catch (error) {
      if (groupMissing(error)) return this.retire();
    }
    let stdout;
    try {
      ({ stdout } = await exec("ps", ["-A", "-o", "pgid=", "-o", "stat="], { timeout: 1e3, maxBuffer: 4 * 1024 * 1024 }));
    } catch (error) {
      if (this.groupGone) return false;
      throw error;
    }
    if (this.groupGone) return false;
    const live = stdout.split("\n").some((line) => {
      const [group, state] = line.trim().split(/\s+/);
      return Number(group) === pid && state != null && !state.startsWith("Z");
    });
    return live || this.retire();
  }
  /** Zombies run nothing and an empty group cannot refill, so this observation is final. */
  retire() {
    this.groupGone = true;
    return false;
  }
};

// extensions/managed-bash/src/spawn_wait.ts
import { Type as Type4 } from "typebox";
import { Value as Value4 } from "typebox/value";
var WaitWire = Type4.Object({
  any_failed: Type4.Boolean(),
  checkpoint: Type4.Optional(Type4.Boolean()),
  checkpoint_pending_ids: Type4.Optional(Type4.Array(Type4.String())),
  spawns: Type4.Array(Type4.Object({
    spawn_id: Type4.String(),
    status: Type4.String(),
    exit_code: Type4.Optional(Type4.Union([Type4.Integer(), Type4.Null()])),
    duration_secs: Type4.Optional(Type4.Number({ minimum: 0, maximum: Number.MAX_VALUE })),
    report_body: Type4.Optional(Type4.String()),
    report_summary: Type4.Optional(Type4.String()),
    failure_reason: Type4.Optional(Type4.String()),
    usage_limit: Type4.Optional(Type4.Object({ message: Type4.String() })),
    continue_command: Type4.Optional(Type4.String()),
    failure_pointer: Type4.Optional(Type4.String())
  }), { minItems: 1, maxItems: 1 })
});
var CommandError = Type4.Object({ error: Type4.String() });
var FAILED = /* @__PURE__ */ new Set(["failed", "cancelled", "timed_out"]);
var ACTIVE = /* @__PURE__ */ new Set(["queued", "running", "finalizing"]);
var CHECKPOINT_KILL_SLACK_SECS = 60;
async function waitForSpawn(spawnId, timeoutMin, signal) {
  const seconds = timeoutMin * 60;
  const result = await runMeridianCommand(
    ["--format", "json", "spawn", "wait", spawnId, "--yield-after-secs", String(seconds), "--full", "--quiet"],
    (seconds + CHECKPOINT_KILL_SLACK_SECS) * 1e3,
    signal
  );
  if (signal?.aborted) {
    const printed = parseSpawnWaitResult(spawnId, { ...result, error: void 0, exitCode: result.exitCode ?? 0 });
    return printed.status === "error" || printed.pending_ids ? interruptedWait(spawnId) : printed;
  }
  return parseSpawnWaitResult(spawnId, result);
}
function interruptedWait(id) {
  return {
    kind: "wait",
    source: "spawn",
    delivery: "pending",
    bash_id: id,
    status: "running",
    exit_code: null,
    output: "",
    message: `Wait for ${id} interrupted while it was still running. Wait again to collect the result.`
  };
}
function parseSpawnWaitResult(spawnId, result) {
  const fault = (reason) => ({
    kind: "wait",
    source: "spawn",
    delivery: "result",
    bash_id: spawnId,
    status: "error",
    exit_code: null,
    output: "",
    error: `spawn wait query failed for ${spawnId}: ${reason}`
  });
  if (result.error) return fault(result.error);
  if (result.exitCode === null) return fault("CLI ended without an exit code");
  let payload;
  try {
    payload = JSON.parse(result.stdout);
  } catch {
    return fault(`invalid JSON${result.stderr.trim() ? `: ${result.stderr.trim()}` : ""}`);
  }
  if (Value4.Check(CommandError, payload)) return fault(payload.error);
  if (!Value4.Check(WaitWire, payload)) return fault("invalid structured result");
  const target = payload.spawns[0];
  if (target.spawn_id !== spawnId) return fault("response names a different child");
  const pending = ACTIVE.has(target.status);
  const failed = FAILED.has(target.status);
  if (!pending && !failed && target.status !== "succeeded") return fault(`unknown target status: ${target.status}`);
  if (payload.any_failed !== failed || target.status === "succeeded" && (target.exit_code ?? 0) !== 0) {
    return fault("inconsistent target outcome");
  }
  const pendingIds = payload.checkpoint_pending_ids ?? [];
  if (payload.checkpoint && (pendingIds.length !== (pending ? 1 : 0) || pending && pendingIds[0] !== spawnId)) {
    return fault("inconsistent checkpoint membership");
  }
  return {
    kind: "wait",
    source: "spawn",
    delivery: pending ? "pending" : "result",
    bash_id: spawnId,
    status: target.status,
    exit_code: target.exit_code ?? null,
    duration_secs: target.duration_secs,
    output: target.report_body ?? target.report_summary ?? "",
    ...failed ? {
      error: [
        target.failure_reason || `spawn ${spawnId} ${target.status}`,
        target.usage_limit && `Usage limit: ${target.usage_limit.message}`,
        target.continue_command && `To continue this spawn: ${target.continue_command}`,
        target.failure_pointer
      ].filter(Boolean).join("\n")
    } : {},
    ...pending ? {
      checkpoint: payload.checkpoint === true,
      pending_ids: [spawnId],
      message: payload.checkpoint ? `Wait checkpoint for ${spawnId}; still ${target.status}. Wait again when ready.` : `Spawn ${spawnId} is still ${target.status}.`
    } : {}
  };
}

// extensions/managed-bash/src/bash_runtime.ts
var DEFAULT_TIMEOUT_MIN = 4;
var MAX_TIMEOUT_MIN = 59;
var USER_RECORD_TIMEOUT_MIN = 55;
var WAIT_TIMEOUT_MIN = 55;
var LOG_TAIL_BYTES = 4 * 1024;
var DEFAULT_TASK_PING_INTERVAL_MS = 55 * 6e4;
var TASK_PING_INTERVAL_ENV = "_MERIDIAN_PI_TASK_PING_INTERVAL_MS";
var TASK_PING_RESET_ON_ACTIVITY_ENV = "_MERIDIAN_PI_TASK_PING_RESET_ON_ACTIVITY";
var USER_BASH_PANEL_BACKGROUND_MSG = "Sent to background \u2014 /ps";
var OWNERSHIP_LOST = "ownership_lost: previous runtime exited; inspect manually or use bash_manage detach to release tracking";
var ownersKey = /* @__PURE__ */ Symbol.for("meridian.pi.managed-bash.owners.v2");
var scope = globalThis;
var owners = scope[ownersKey] ??= /* @__PURE__ */ new Map();
var BashRuntime = class {
  constructor(hooks = {}) {
    this.hooks = hooks;
    const key = this.recordsPath;
    const prior = owners.get(key);
    if (prior) {
      prior.hooks = hooks;
      for (const exec2 of prior.executions.values()) prior.schedulePing(exec2);
      return prior;
    }
    owners.set(key, this);
    this.ready = this.recoverRecords();
    void this.ready.catch(() => void 0);
  }
  hooks;
  spawnId = currentSpawnIdFromEnv();
  recordsPath = resolveBashRecordsPath(this.spawnId);
  receiptsPath = resolveDeliveryReceiptsPath(this.spawnId);
  logStore = new BashLogStore(resolveBashLogsDir(this.spawnId));
  publication = new BashPublication({
    path: this.recordsPath,
    spawnId: this.spawnId,
    evidence: (published) => this.withEvidence(published)
  });
  executions = /* @__PURE__ */ new Map();
  ready = Promise.resolve();
  /** The latest fault text, claimed in memory before any write can carry it to the file. */
  notice;
  async execute(params, signal) {
    const timeoutMin = normalizeTimeoutMin(params.timeout_min, DEFAULT_TIMEOUT_MIN);
    const launch = await this.launchRecord(params.command, timeoutMin, process.cwd(), process.env, void 0, signal);
    if (!launch) return abortedBeforeLaunch();
    const { execution: exec2, creation } = launch;
    if (params.background === true) {
      await creation;
      if (!await this.publishBackground(exec2, "launch")) throw new Error(`Background publication declined for ${exec2.id}`);
      return { kind: "start", bash_id: exec2.id, status: "started" };
    }
    this.hooks.onForegroundStart?.(exec2.id);
    return await new Promise((resolve, reject) => {
      let settled = false;
      const close = () => {
        if (settled) return false;
        settled = true;
        exec2.foregroundFinish = null;
        clearTimeout(timeout);
        signal?.removeEventListener("abort", abort);
        this.hooks.onForegroundStop?.(exec2.id);
        return true;
      };
      const finish = (result) => {
        if (close()) resolve(result);
      };
      const fail = (error) => {
        if (close()) reject(error);
      };
      exec2.foregroundFinish = finish;
      const abort = () => {
        void this.stopForeground(exec2).then(async () => finish(await this.readSplitLog(exec2, {
          status: "aborted",
          exit_code: -1
        }))).catch((error) => finish({ kind: "error", error: errorText(error) }));
      };
      const arm = () => setTimeout(() => {
        const startedAtMs = exec2.proposal.started_at_ms;
        const held = params.timeout_min == null && Date.now() - startedAtMs < MAX_HOLD_MIN * 6e4 ? taskHoldsMeridianCommand(this.spawnId, exec2.id).catch(() => false) : Promise.resolve(false);
        void held.then((isHeld) => {
          if (settled) return;
          if (isHeld) {
            timeout = arm();
            return;
          }
          return this.publishBackground(exec2).then((published) => {
            if (published) finish({
              kind: "start",
              bash_id: exec2.id,
              status: "backgrounded",
              message: `Command exceeded timeout_min=${timeoutMin} and was moved to the background as ${exec2.id}. It is still running; a completion notice will follow. Get its result with bash_manage (action='wait' or 'output', bash_id='${exec2.id}'). Do not run the command again.`
            });
          });
        }).catch((error) => finish({ kind: "error", error: errorText(error) }));
      }, timeoutMin * 6e4);
      let timeout = arm();
      if (signal?.aborted) {
        abort();
        return;
      }
      signal?.addEventListener("abort", abort, { once: true });
      void creation.catch(fail);
      void exec2.finished.then(async () => {
        if (settled) return;
        await creation;
        if (settled) return;
        const output = await this.readSplitLog(exec2);
        finish(output);
      }).catch(async (error) => {
        if (settled) return;
        try {
          await creation;
        } catch (creationError) {
          fail(creationError);
          return;
        }
        if (settled) return;
        const record = this.view(exec2);
        finish(await this.readSplitLog(exec2, { ...bashOutcome(record), error: record.execution_error ?? errorText(error) }));
      });
    });
  }
  async executeUserBash(command, cwd, options = {}) {
    let forwardForegroundOutput = true;
    const forwardOutput = (data) => {
      if (forwardForegroundOutput) safeOnData(options.onData, data);
    };
    const launch = await this.launchRecord(command, USER_RECORD_TIMEOUT_MIN, cwd, { ...process.env, ...options.env ?? {} }, forwardOutput, options.signal);
    if (!launch) return { exitCode: -1 };
    const { execution: exec2, creation } = launch;
    this.hooks.onForegroundStart?.(exec2.id);
    return await new Promise((resolve, reject) => {
      let settled = false;
      const close = () => {
        if (settled) return false;
        settled = true;
        forwardForegroundOutput = false;
        exec2.foregroundFinish = null;
        options.signal?.removeEventListener("abort", abort);
        this.hooks.onForegroundStop?.(exec2.id);
        return true;
      };
      const finish = (exitCode) => {
        if (close()) resolve({ exitCode });
      };
      const fail = (error) => {
        if (close()) reject(error);
      };
      const abort = () => {
        forwardForegroundOutput = false;
        void this.stopForeground(exec2).then(() => finish(-1), () => finish(-1));
      };
      exec2.foregroundFinish = () => {
        safeOnData(options.onData, Buffer.from(`${USER_BASH_PANEL_BACKGROUND_MSG}
`, "utf-8"));
        finish(0);
      };
      if (options.signal?.aborted) {
        abort();
        return;
      }
      options.signal?.addEventListener("abort", abort, { once: true });
      void creation.catch(fail);
      void exec2.finished.then(async () => {
        await creation;
        finish(this.view(exec2).exit_code);
      }, async () => {
        try {
          await creation;
        } catch (creationError) {
          fail(creationError);
          return;
        }
        finish(-1);
      });
    });
  }
  async startDetachedUserBash(command, cwd, env = process.env) {
    const launch = await this.launchRecord(command, USER_RECORD_TIMEOUT_MIN, cwd, env);
    if (!launch) throw new Error("Detached Bash launch was cancelled before start");
    const { execution: exec2, creation } = launch;
    await creation;
    if (!await this.publishBackground(exec2, "launch")) throw new Error(`Background publication declined for ${exec2.id}`);
    return { bash_id: exec2.id };
  }
  async backgroundForeground() {
    const foreground = [...this.executions.values()].filter((exec2) => {
      const row = this.view(exec2);
      return row.status === "running" && !row.is_background && exec2.foregroundFinish != null;
    }).sort((a, b) => b.proposal.started_at_ms - a.proposal.started_at_ms)[0];
    if (!foreground) {
      return { ok: false, reason: "no_foreground" };
    }
    if (!await this.publishBackground(foreground)) {
      return { ok: false, reason: "foreground_not_published" };
    }
    foreground.foregroundFinish?.({
      kind: "start",
      bash_id: foreground.id,
      status: "backgrounded",
      message: USER_BASH_PANEL_BACKGROUND_MSG
    });
    return { ok: true, bash_id: foreground.id };
  }
  list(includeCompleted) {
    return [...this.executions.values()].map((exec2) => this.view(exec2)).filter((record) => includeCompleted || record.status === "running").sort(compareBashRecordsForPanel).map((record) => ({
      type: "bash",
      bash_id: record.bash_id,
      command: record.command,
      cwd: record.cwd,
      pid: record.pid,
      status: record.status,
      is_background: record.is_background,
      is_tracked: record.is_tracked,
      started_at_ms: record.started_at_ms,
      ended_at_ms: record.ended_at_ms,
      exit_code: record.exit_code,
      duration_secs: durationSecs(record),
      log_path: record.log_path,
      stdout_log_path: record.stdout_log_path,
      stderr_log_path: record.stderr_log_path,
      log_bytes: record.log_bytes,
      timeout_min: record.timeout_min,
      execution_error: record.execution_error
    }));
  }
  async rows() {
    await this.ensureReady();
    return this.list(true);
  }
  async clearFinished() {
    await this.prepare();
    const admitted = admittedWorkIds(await readDeliveryReceipts(this.spawnId, this.receiptsPath));
    let cleared = [];
    await this.publication.publish({
      stage: (base) => {
        cleared = [...base.rows.values()].filter((row) => row.status !== "running" && (!row.is_background || !row.is_tracked || row.notification_consumed_at_ms != null || admitted.has(row.bash_id))).map((row) => row.bash_id);
        return cleared.length === 0 ? null : withoutRows(base, cleared);
      },
      adopted: () => {
        for (const id of cleared) this.executions.delete(id);
      }
    });
    return cleared.length;
  }
  async manage(params, signal) {
    await this.prepare();
    const action = params.action;
    if (action === "list") {
      return { kind: "list", rows: this.list(params.include_completed === true) };
    }
    const id = params.bash_id?.trim();
    if (!id) {
      return { kind: "error", error: `bash_id is required for action '${action}'` };
    }
    const kind = classifyWorkId(id);
    if (kind === "spawn") {
      return await this.manageSpawn(id, params, signal);
    }
    if (kind !== "bash") {
      return { kind: "error", error: `unsupported id: ${id}` };
    }
    const exec2 = this.executions.get(id);
    if (!exec2) {
      return { kind: "error", error: `bash_id not found: ${id}` };
    }
    switch (action) {
      case "output": {
        const { outcome, log } = await this.readOutcomeLog(exec2, LOG_TAIL_BYTES);
        return { kind: "output", bash_id: id, ...outcome, ...deliveredLog(log) };
      }
      case "kill":
        return await this.killBash(id, "killed");
      case "wait": {
        return await this.waitBash(exec2, signal);
      }
      case "detach": {
        const released = await this.publication.publish({
          stage: changeRow(id, () => ({ is_tracked: false })),
          adopted: () => this.clearPing(exec2)
        });
        if (!released) return { kind: "detach", bash_id: id, detached: false, message: `${id} was not detached: no published record is available.` };
        return { kind: "detach", bash_id: id, detached: true, message: `${id} detached from quiescence tracking.` };
      }
      default:
        return { kind: "error", error: `unsupported action: ${String(action)}` };
    }
  }
  async shutdown() {
    await this.ensureReady();
    const results = await Promise.allSettled([...this.executions.values()].map(async (exec2) => {
      this.clearPing(exec2);
      if (exec2.task && this.view(exec2).status === "running") await this.killBash(exec2.id, "killed");
    }));
    await this.publication.publish({ stage: (base) => base });
    const failure = results.find((result) => result.status === "rejected");
    if (failure?.status === "rejected") throw failure.reason;
  }
  async launchRecord(command, timeoutMin, cwd = process.cwd(), env = process.env, onData, signal) {
    await this.prepare();
    if (signal?.aborted) return null;
    const bashId = makeBashId();
    const logPaths = await this.logStore.create(bashId);
    if (signal?.aborted) {
      await Promise.all(Object.values(logPaths).map((logPath) => rm(logPath, { force: true })));
      return null;
    }
    const task = new ShellTask(command, cwd, { ...env, _MERIDIAN_PI_BASH_ID: bashId, [HOLD_DIR_ENV]: resolveBashHoldDir(bashId, this.spawnId) });
    const child = task.child;
    const exec2 = makeExecution({
      bash_id: bashId,
      command,
      cwd,
      pid: child.pid ?? null,
      status: "running",
      is_background: false,
      is_tracked: true,
      exit_code: null,
      started_at_ms: Date.now(),
      ended_at_ms: null,
      log_path: logPaths.combined,
      stdout_log_path: logPaths.stdout,
      stderr_log_path: logPaths.stderr,
      log_bytes: 0,
      timeout_min: timeoutMin,
      ping_sent_at_ms: null
    }, task);
    this.executions.set(bashId, exec2);
    this.attachOutput(exec2, task, onData);
    child.once("error", (error) => this.queueOutput(exec2, `
[failed to start command: ${error.message}]
`, "stderr"));
    void task.waitForExit().then(async (code) => {
      await exec2.outputQueue;
      if (this.view(exec2).status === "running") await this.markTerminal(exec2, exec2.terminationReason ?? "exited", code);
    }).catch((error) => this.claim(exec2, error));
    const creation = this.publishRecord(exec2, (base) => withRow(base, this.project(exec2.proposal, exec2))).then((published) => {
      if (!published) throw new Error(`Creation publication declined for ${exec2.id}`);
    });
    void creation.catch(() => void 0);
    return { execution: exec2, creation };
  }
  attachOutput(exec2, task, onData) {
    const child = task.child;
    for (const stream of ["stdout", "stderr"]) {
      const output = child[stream];
      const decoder = new StringDecoder("utf-8");
      output?.on("error", (error) => this.claim(exec2, error));
      output?.on("data", (chunk) => {
        output.pause();
        const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk, "utf-8");
        try {
          onData?.(buffer);
        } catch (error) {
          this.claim(exec2, error);
        }
        void this.queueOutput(exec2, decoder.write(buffer), stream).then(() => output.resume());
      });
      output?.once("end", () => {
        const tail = decoder.end();
        if (tail) void this.queueOutput(exec2, tail, stream);
      });
    }
  }
  queueOutput(exec2, chunk, stream) {
    exec2.outputQueue = exec2.outputQueue.then(async () => {
      if (!exec2.fault) await this.appendLog(exec2, chunk, stream);
    }).catch((error) => this.claim(exec2, error));
    return exec2.outputQueue;
  }
  async appendLog(exec2, chunk, stream) {
    exec2.logBytes = await this.logStore.append(exec2.logPaths, stream, chunk);
    if (shouldResetPingOnActivity()) this.schedulePing(exec2);
  }
  async markTerminal(exec2, status, exitCode) {
    this.clearPing(exec2);
    await rm(resolveBashHoldDir(exec2.id, this.spawnId), { recursive: true, force: true });
    const endedAt = Date.now();
    await this.publishRecord(
      exec2,
      // Linearization point: success is staged only while no failure has claimed the record. A
      // failure claimed during the write is ordered after it: its repair overwrites the file, and
      // between the rename and that repair a crash can still recover the success.
      changeRow(exec2.id, (row) => exec2.fault || row.status !== "running" ? null : { status, exit_code: exitCode, ended_at_ms: endedAt }),
      () => {
        if (exec2.fault) return;
        exec2.task = null;
        exec2.resolveFinished();
      }
    );
  }
  async killBash(bashId, reason) {
    const exec2 = this.executions.get(bashId);
    if (!exec2) {
      return { kind: "kill", bash_id: bashId, killed: false, message: `bash_id not found: ${bashId}` };
    }
    const before = this.view(exec2).status;
    if (before !== "running") {
      return { kind: "kill", bash_id: bashId, killed: false, message: `${bashId} is already ${before}` };
    }
    if (!exec2.task) {
      return { kind: "kill", bash_id: bashId, killed: false, message: `${bashId}: ownership lost after restart; no PID was signalled. Inspect the process manually or use bash_manage detach to release tracking.` };
    }
    await this.stopTask(exec2, exec2.task);
    await exec2.finished;
    const { status } = this.view(exec2);
    if (status !== "killed") return { kind: "kill", bash_id: bashId, killed: false, message: `${bashId} is already ${status}` };
    return { kind: "kill", bash_id: bashId, killed: true, message: `${bashId} killed` };
  }
  /** Stop the owned group. Resolves once it is physically gone, before any publication. */
  async stopTask(exec2, task) {
    exec2.terminationReason = "killed";
    try {
      await task.terminate();
    } catch (error) {
      this.claim(exec2, error);
      throw error;
    }
  }
  /** Caller interruption of a foreground command: wait for the physical stop and its flushed
   * output, never for metadata publication. The record publishes on its own and claims nothing here. */
  async stopForeground(exec2) {
    const task = exec2.task;
    if (this.view(exec2).status !== "running" || !task) return;
    await this.stopTask(exec2, task);
    await task.closed;
    await exec2.outputQueue;
  }
  async waitBash(exec2, signal) {
    const before = this.view(exec2);
    const beforeOutcome = bashOutcome(before);
    if (before.status === "running" && exec2.task && beforeOutcome.error === void 0) {
      await new Promise((resolve) => {
        const done = () => {
          clearTimeout(timer);
          signal?.removeEventListener("abort", done);
          resolve();
        };
        const timer = setTimeout(done, WAIT_TIMEOUT_MIN * 6e4);
        if (signal?.aborted) done();
        else signal?.addEventListener("abort", done, { once: true });
        void exec2.finished.then(done, done);
      });
    }
    const record = this.view(exec2);
    const recordOutcome = bashOutcome(record);
    if (record.status === "running") {
      if (signal?.aborted && recordOutcome.error === void 0) return interruptedBashWait(exec2.id, recordOutcome);
      if (recordOutcome.error !== void 0) {
        const { outcome: outcome2, log: log2 } = await this.readOutcomeLog(exec2, 2 * 1024, signal);
        return {
          kind: "wait",
          source: "bash",
          delivery: "result",
          bash_id: exec2.id,
          duration_secs: durationSecs(record),
          ...outcome2,
          ...deliveredLog(log2)
        };
      }
      return {
        kind: "wait",
        source: "bash",
        delivery: "pending",
        bash_id: exec2.id,
        status: "running",
        exit_code: null,
        message: `Still running after ${WAIT_TIMEOUT_MIN} minutes. Call bash_manage(action='wait') again, or bash_manage(action='kill') to terminate. Reading its output any other way leaves the result unconsumed, and a completion notice will follow.`
      };
    }
    const { outcome, log, acknowledgement } = await this.readOutcomeLog(exec2, 2 * 1024, signal);
    if (signal?.aborted && acknowledgement === "declined" && outcome.error === void 0) {
      return interruptedBashWait(exec2.id, outcome);
    }
    return {
      kind: "wait",
      source: "bash",
      delivery: "result",
      bash_id: exec2.id,
      duration_secs: durationSecs(record),
      ...outcome,
      ...deliveredLog(log)
    };
  }
  schedulePing(exec2) {
    this.clearPing(exec2);
    if (!exec2.task || !isPingable(this.view(exec2))) return;
    const timer = setTimeout(() => {
      void this.firePing(exec2).catch((error) => this.claim(exec2, error));
    }, taskPingIntervalMs());
    timer.unref();
    exec2.pingTimer = timer;
  }
  clearPing(exec2) {
    if (exec2.pingTimer) clearTimeout(exec2.pingTimer);
    exec2.pingTimer = null;
  }
  async firePing(exec2) {
    exec2.pingTimer = null;
    const notify = this.hooks.onBackgroundPing;
    if (!notify) return;
    const obligated = (row) => !exec2.fault && hasPingLifetime(row);
    const claimed = await this.publishRecord(exec2, changeRow(exec2.id, (row) => obligated(row) && row.ping_sent_at_ms == null ? { ping_sent_at_ms: Date.now() } : null));
    if (!claimed) return;
    try {
      await notify(this.view(exec2));
    } catch (error) {
      process.stderr.write(`[managed-bash] ping ${exec2.id}: ${errorText(error)}
`);
      await this.publishRecord(exec2, changeRow(exec2.id, (row) => obligated(row) ? { ping_sent_at_ms: null } : null));
      if (this.hooks.onBackgroundPing !== notify) this.schedulePing(exec2);
    }
  }
  async manageSpawn(spawnId, params, signal) {
    switch (params.action) {
      case "output": {
        const result = await runMeridianCommand(["session", "log", spawnId, "--limit", "20"], 15e3);
        if (result.error) return { kind: "inspection", bash_id: spawnId, output: result.stderr || result.error, truncated: false, error: result.error };
        return { kind: "inspection", bash_id: spawnId, output: result.stdout || result.stderr, truncated: false };
      }
      case "kill": {
        const result = await runMeridianCommand(["spawn", "cancel", spawnId], 15e3);
        if (result.error) return { kind: "kill", bash_id: spawnId, killed: false, message: result.stderr || result.error };
        return { kind: "kill", bash_id: spawnId, killed: result.exitCode === 0, message: result.stdout || result.stderr };
      }
      case "wait":
        return waitForSpawn(spawnId, WAIT_TIMEOUT_MIN, signal);
      case "detach":
        return { kind: "detach", bash_id: spawnId, detached: false, message: "detach only applies to b-* bash records" };
      default:
        return { kind: "error", error: `unsupported p-* action: ${params.action}` };
    }
  }
  async readSplitLog(exec2, supplied) {
    const observed = supplied ?? bashOutcome(this.view(exec2));
    const [stdout, stderr] = await Promise.all([
      this.readLog(exec2, LOG_TAIL_BYTES, "stdout"),
      this.readLog(exec2, LOG_TAIL_BYTES, "stderr")
    ]);
    const current = this.view(exec2);
    const outcome = current.execution_error !== void 0 ? bashOutcome(current) : observed;
    return {
      kind: "foreground",
      ...outcome,
      exit_code: outcome.exit_code ?? -1,
      stdout,
      stderr
    };
  }
  async readLog(exec2, maxBytes, stream = "combined") {
    return this.logStore.readResult(exec2.logPaths, stream, maxBytes);
  }
  /** Capture the outcome before I/O. Ordinary completion that races the read is not delivered;
   * negative fault evidence that appears during either the read or consumption is revalidated. */
  async readOutcomeLog(exec2, maxBytes, signal) {
    const observed = bashOutcome(this.view(exec2));
    const log = await this.readLog(exec2, maxBytes);
    let outcome = this.outcomeWithNewFault(exec2, observed);
    let acknowledgement = "not_applicable";
    if (log.kind === "available" && isTerminalBashStatus(observed.status) && outcome.error === void 0) {
      acknowledgement = await this.consumeDeliveredResult(exec2, observed, signal) ? "adopted" : "declined";
      outcome = this.outcomeWithNewFault(exec2, observed);
    }
    return { outcome, log, acknowledgement };
  }
  outcomeWithNewFault(exec2, observed) {
    const current = this.view(exec2);
    return current.execution_error !== void 0 ? bashOutcome(current) : observed;
  }
  /** The row as readers see it: published (or proposed) metadata with live progress and the
   * negative fault overlay applied. */
  view(exec2) {
    return this.project(this.publication.current.rows.get(exec2.id) ?? exec2.proposal, exec2);
  }
  project(row, exec2 = this.executions.get(row.bash_id)) {
    if (!exec2) return row;
    const { fault } = exec2;
    const projected = {
      ...row,
      log_bytes: exec2.logBytes,
      ...fault ? { execution_error: fault.error } : {},
      ...fault?.endedAt != null ? { status: "killed", exit_code: -1, ended_at_ms: fault.endedAt } : {}
    };
    if (fault) delete projected.notification_consumed_at_ms;
    return projected;
  }
  /** What every publication stages against: the published value with live evidence merged in.
   * Faults and progress are never retracted by a write, so any slot may carry them to the file. */
  withEvidence(published) {
    const rows = /* @__PURE__ */ new Map();
    for (const [id, row] of published.rows) rows.set(id, this.project(row));
    return withRuntimeError({ rows }, this.notice ?? published.runtimeError);
  }
  /** A task-fatal publication. A failed stage or write claims `exec` inside its own queue slot (see
   * `BashPublication`); callers see the original error once its cleanup has run. */
  async publishRecord(exec2, stage, adopted) {
    try {
      return await this.publication.publish({ stage, adopted, fatal: (error) => this.claim(exec2, error) });
    } catch (error) {
      await exec2.repair;
      throw error;
    }
  }
  async publishBackground(exec2, phase = "handoff") {
    const published = await this.publishRecord(exec2, changeRow(exec2.id, (row) => !exec2.fault && (phase === "launch" || row.status === "running") && !row.is_background ? { is_background: true } : null));
    if (published) this.schedulePing(exec2);
    return published;
  }
  async prepare() {
    await this.ensureReady();
    const stale = this.notice ?? this.publication.current.runtimeError;
    if (stale === void 0) return;
    await this.publication.publish({
      stage: (base) => base.runtimeError !== stale ? null : withRuntimeError(base, void 0),
      adopted: () => {
        if (this.notice === stale) this.notice = void 0;
      }
    });
  }
  async ensureReady() {
    const observed = this.ready;
    try {
      await observed;
    } catch {
      if (this.ready === observed) this.ready = this.recoverRecords();
      await this.ready;
    }
  }
  async recoverRecords() {
    const value = await readPrivateJson(this.recordsPath);
    if (value === void 0) return;
    const file = parseBashRecordsFile(value);
    if (!file || file.spawn_id !== this.spawnId) throw new Error("Invalid managed Bash record store; refusing to replace recovery evidence");
    const rows = /* @__PURE__ */ new Map();
    for (const row of Object.values(file.records)) {
      const lost = row.status === "running" && !row.execution_error?.includes(OWNERSHIP_LOST);
      rows.set(row.bash_id, lost ? { ...row, execution_error: row.execution_error ? `${row.execution_error}; ${OWNERSHIP_LOST}` : OWNERSHIP_LOST } : row);
    }
    await this.publication.publish({
      stage: () => withRuntimeError({ rows }, file.runtime_error),
      adopted: () => {
        for (const row of rows.values()) this.executions.set(row.bash_id, makeExecution(row, null));
      }
    });
  }
  /** Claim a task-fatal fault, synchronously: the first fault owns the outcome and is visible at
   * once. It returns no completion promise: output drain and physical stop must not inherit
   * repair's metadata dependency. Publication observers use `finished` or `repair` explicitly. */
  claim(exec2, error) {
    if (exec2.fault || this.view(exec2).execution_error) return;
    const fault = { error: errorText(error), endedAt: null };
    exec2.fault = fault;
    exec2.terminationReason = "killed";
    this.notice = fault.error;
    this.clearPing(exec2);
    exec2.task?.child.stdout?.destroy();
    exec2.task?.child.stderr?.destroy();
    exec2.repair = Promise.resolve().then(() => this.repair(exec2, fault));
  }
  async repair(exec2, fault) {
    try {
      if (exec2.task) await exec2.task.terminate();
      exec2.task = null;
      fault.endedAt = Date.now();
    } catch (cleanupError) {
      fault.error += `; cleanup failed: ${errorText(cleanupError)}`;
    }
    try {
      await this.publication.publish({ stage: (base) => withRow(base, this.project(base.rows.get(exec2.id) ?? exec2.proposal, exec2)) });
    } catch (publishError) {
      process.stderr.write(`[managed-bash] task ${exec2.id}: ${errorText(publishError)}
`);
    }
    exec2.rejectFinished(new Error(fault.error));
  }
  /** When the model received a terminal result, its completion notice would repeat it.
   * Execution failures stay owed: their notice carries the error the log lacks. */
  async consumeDeliveredResult(exec2, delivered, signal) {
    return await this.publication.publish({
      stage: changeRow(exec2.id, (row) => {
        const current = bashOutcome(row);
        return signal?.aborted || current.error !== void 0 || this.executions.get(exec2.id) !== exec2 || current.status !== delivered.status || current.exit_code !== delivered.exit_code ? null : { notification_consumed_at_ms: Date.now() };
      })
    });
  }
};
function interruptedBashWait(id, outcome) {
  const state = outcome.status === "running" ? "while it was still running" : `before its ${outcome.status} result was acknowledged`;
  return {
    kind: "wait",
    source: "bash",
    delivery: "pending",
    bash_id: id,
    ...outcome,
    message: `Wait for ${id} interrupted ${state}. The result remains owed; wait again to collect it.`
  };
}
function abortedBeforeLaunch() {
  return {
    kind: "foreground",
    status: "aborted",
    exit_code: -1,
    stdout: { kind: "available", text: "", truncated: false },
    stderr: { kind: "available", text: "", truncated: false }
  };
}
function deliveredLog(result) {
  return result.kind === "available" ? { log_state: "available", output: result.text, truncated: result.truncated } : { log_state: result.kind, output: "", truncated: false, log_error: result.error };
}
function taskPingIntervalMs() {
  const raw = Number.parseInt(process.env[TASK_PING_INTERVAL_ENV] ?? "", 10);
  return Number.isFinite(raw) && raw > 0 ? raw : DEFAULT_TASK_PING_INTERVAL_MS;
}
function shouldResetPingOnActivity() {
  return (process.env[TASK_PING_RESET_ON_ACTIVITY_ENV] ?? "true").toLowerCase() !== "false";
}
function hasPingLifetime(record) {
  return record.status === "running" && isTrackedBackground(record);
}
function isPingable(record) {
  return hasPingLifetime(record) && record.ping_sent_at_ms == null;
}
function makeExecution(proposal, task) {
  let resolveFinished;
  let rejectFinished;
  const finished = new Promise((resolve, reject) => {
    resolveFinished = resolve;
    rejectFinished = reject;
  });
  void finished.catch(() => void 0);
  if (proposal.status !== "running") resolveFinished();
  return {
    id: proposal.bash_id,
    proposal,
    logPaths: logPathsFromRecord(proposal),
    task,
    outputQueue: Promise.resolve(),
    finished,
    resolveFinished,
    rejectFinished,
    terminationReason: null,
    foregroundFinish: null,
    pingTimer: null,
    logBytes: proposal.log_bytes,
    fault: null,
    repair: null
  };
}
function errorText(error) {
  try {
    return (error instanceof Error ? error.message : String(error)) || "unspecified failure";
  } catch {
    return "unprintable failure";
  }
}
function makeBashId() {
  return `b-${randomBytes(4).toString("hex")}`;
}
function normalizeTimeoutMin(value, fallback) {
  if (value == null || !Number.isFinite(value)) return fallback;
  if (value < 1 || value > MAX_TIMEOUT_MIN) {
    throw new Error(`timeout_min must be between 1 and ${MAX_TIMEOUT_MIN}`);
  }
  return Math.floor(value);
}
function safeOnData(onData, data) {
  try {
    onData?.(data);
  } catch (error) {
    if (error && typeof error === "object" && "code" in error && error.code === "ERR_STREAM_WRITE_AFTER_END") {
      return;
    }
    throw error;
  }
}
function compareBashRecordsForPanel(a, b) {
  const statusRank = (record) => record.status === "running" ? 0 : 1;
  const rankDelta = statusRank(a) - statusRank(b);
  if (rankDelta !== 0) return rankDelta;
  return b.started_at_ms - a.started_at_ms;
}
function durationSecs(record) {
  return Math.max(0, ((record.ended_at_ms ?? Date.now()) - record.started_at_ms) / 1e3);
}
function logPathsFromRecord(record) {
  return {
    combined: record.log_path,
    stdout: record.stdout_log_path,
    stderr: record.stderr_log_path
  };
}

// extensions/managed-bash/src/index.ts
var FOREGROUND_BASH_HINT_TEXT = "/ps to manage tasks \xB7 /ps:b to run in background";
function formatToolResult(result) {
  switch (result.kind) {
    case "foreground": {
      const logs = [result.stdout, result.stderr];
      return formatOutcome(
        "command",
        result,
        logs.map((log) => log.kind === "available" ? log.text : log.error),
        logs.some((log) => log.kind !== "available")
      );
    }
    case "start":
      return { text: [`${result.bash_id}: ${result.status}`, result.status === "backgrounded" ? result.message : ""].filter(Boolean).join("\n"), isError: false };
    case "list":
      return { text: formatRows(result.rows), isError: result.rows.some((row) => bashOutcome(row).error !== void 0) };
    case "output":
      return formatOutcome(result.bash_id, result, [result.output, result.log_state === "available" ? "" : result.log_error], result.log_state !== "available");
    case "inspection":
      return { text: [result.output, result.error ? `Error: ${result.error}` : ""].filter(Boolean).join("\n"), isError: Boolean(result.error) };
    case "wait": {
      const bashResult = result.source === "bash" && result.delivery === "result" ? result : void 0;
      const output = result.source === "spawn" ? result.output : bashResult?.output ?? "";
      return formatOutcome(
        result.bash_id,
        result,
        [
          output,
          result.message ?? "",
          bashResult && bashResult.log_state !== "available" ? bashResult.log_error : ""
        ],
        bashResult?.log_state !== void 0 && bashResult.log_state !== "available"
      );
    }
    case "kill":
      return { text: result.message, isError: !result.killed };
    case "detach":
      return { text: result.message, isError: !result.detached };
    case "error":
      return { text: `Error: ${result.error}`, isError: true };
    default:
      return assertNever(result);
  }
}
function formatOutcome(id, outcome, details, forceError = false) {
  const error = outcomeErrorText(outcome);
  return {
    text: [describeOutcome(id, outcome), ...details, error === void 0 ? "" : `Error: ${error}`].filter(Boolean).join("\n"),
    isError: forceError || outcomeIsError(outcome)
  };
}
function assertNever(value) {
  throw new Error(`Unhandled managed Bash result: ${JSON.stringify(value)}`);
}
function formatRows(rows) {
  if (rows.length === 0) return "No managed bash tasks.";
  const table = renderTable(
    [
      { header: "ID", width: 10, render: (row) => row.bash_id },
      { header: "STATE", width: 12, render: (row) => row.status === "running" && bashOutcome(row).error !== void 0 ? "unresolved" : row.status === "exited" && row.exit_code !== 0 ? `exited(${row.exit_code ?? "?"})` : row.status },
      { header: "DUR", width: 8, render: (row) => formatDurationSecs(row.duration_secs) },
      { header: "COMMAND", width: 60, render: (row) => row.command }
    ],
    rows,
    100
  ).join("\n");
  const errors = rows.flatMap((row) => {
    const error = bashOutcome(row).error;
    return error === void 0 ? [] : [`${row.bash_id}: ${error}`];
  });
  return [table, ...errors].join("\n");
}
async function readInspectableLog(row, stream = "combined") {
  const filePath = stream === "stdout" ? row.stdout_log_path : stream === "stderr" ? row.stderr_log_path : row.log_path;
  return (await readLogTail(filePath, 1024 * 1024)).trimEnd() || "(no output yet)";
}
async function sendBackgroundPing(pi, record) {
  await pi.sendMessage?.(
    {
      customType: "meridian-bash-ping",
      content: `Background bash task still running: ${record.bash_id}
Command: ${record.command}
Use bash_manage wait/output/kill/detach when ready.`,
      display: true,
      details: { bash_id: record.bash_id }
    },
    { triggerTurn: true, deliverAs: "followUp" }
  );
}
function bashLogStreams(row) {
  return [
    { id: "combined", label: "combined", loadText: async () => readInspectableLog(row, "combined") },
    { id: "stdout", label: "stdout", loadText: async () => readInspectableLog(row, "stdout") },
    { id: "stderr", label: "stderr", loadText: async () => readInspectableLog(row, "stderr") }
  ];
}
function formatBashStatus(row, theme) {
  const dim = (value) => theme.fg("dim", value);
  const success = (value) => theme.fg("success", value);
  const error = (value) => theme.fg("error", value);
  const warning = (value) => theme.fg("warning", value);
  const fault = bashOutcome(row).error;
  if (row.status === "running") return fault !== void 0 ? warning("! unresolved") : success("\u25CF running");
  if (fault !== void 0) return error(`\u2717 ${row.status}`);
  if (row.status === "exited") {
    return row.exit_code === 0 ? dim("\u2713 exit(0)") : error(`\u2717 exit(${row.exit_code ?? "?"})`);
  }
  if (row.status === "killed") return warning("\u2717 killed");
  return error(`\u2717 ${row.status}`);
}
var PREVIEW_TAIL_BYTES = 2048;
function bashPreviewOutput(detail, theme) {
  const dim = (value) => theme.fg("dim", value);
  if (!detail || detail.status === "loading") return [dim("(loading output\u2026)")];
  if (detail.status === "error") return [theme.fg("error", `Output unavailable: ${detail.message}`)];
  const output = detail.value.trimEnd();
  return output ? output.split(/\r?\n/).slice(-3) : [dim("(no output yet)")];
}
function renderBashPreview(row, theme, detail) {
  const dim = (value) => theme.fg("dim", value);
  const fault = bashOutcome(row).error;
  return [
    `${theme.fg("accent", row.bash_id)} ${formatBashStatus(row, theme)} ${dim(formatDurationSecs(row.duration_secs))}`,
    dim(row.command),
    ...fault !== void 0 ? [theme.fg("error", fault)] : [],
    ...bashPreviewOutput(detail, theme)
  ];
}
var BASH_PANEL_COLUMNS = [
  { header: "ID", width: 10, render: (row, theme, selected) => theme ? selected ? theme.fg("accent", row.bash_id) : theme.fg("dim", row.bash_id) : row.bash_id },
  { header: "STATE", width: 12, render: (row, theme) => theme ? formatBashStatus(row, theme) : row.status === "running" && bashOutcome(row).error !== void 0 ? "unresolved" : row.status },
  { header: "BG", width: 3, render: (row, theme) => theme ? row.is_background ? theme.fg("accent", "yes") : theme.fg("dim", "no") : row.is_background ? "yes" : "no" },
  { header: "DUR", width: 8, render: (row, theme) => theme ? theme.fg("dim", formatDurationSecs(row.duration_secs)) : formatDurationSecs(row.duration_secs), align: "right" },
  { header: "SIZE", width: 8, render: (row, theme) => theme ? theme.fg("dim", `${row.log_bytes}B`) : `${row.log_bytes}B`, align: "right" },
  { header: "COMMAND", width: 56, render: (row) => row.command }
];
var capturedSetWidget = null;
var activeForegroundCount = 0;
function showForegroundHint() {
  activeForegroundCount += 1;
  if (activeForegroundCount === 1) updateForegroundWidget([FOREGROUND_BASH_HINT_TEXT]);
}
function clearForegroundHint() {
  activeForegroundCount = Math.max(0, activeForegroundCount - 1);
  if (activeForegroundCount === 0) updateForegroundWidget(void 0);
}
function updateForegroundWidget(content) {
  try {
    capturedSetWidget?.("managed-bash", content);
  } catch {
    capturedSetWidget = null;
  }
}
function splitUserBashBackground(command) {
  const trimmed = command.trim();
  if (!trimmed || trimmed === "&") return { background: false, execCommand: trimmed };
  let inSingle = false;
  let inDouble = false;
  let escape = false;
  let lastUnquotedAmpersand = -1;
  for (let i = 0; i < trimmed.length; i += 1) {
    const ch = trimmed[i];
    if (escape) {
      escape = false;
      continue;
    }
    if (ch === "\\" && !inSingle) {
      escape = true;
      continue;
    }
    if (!inDouble && ch === "'") {
      inSingle = !inSingle;
      continue;
    }
    if (!inSingle && ch === '"') {
      inDouble = !inDouble;
      continue;
    }
    if (!inSingle && !inDouble && ch === "&") lastUnquotedAmpersand = i;
  }
  if (lastUnquotedAmpersand < 0) return { background: false, execCommand: trimmed };
  if (trimmed.slice(lastUnquotedAmpersand + 1).trim() !== "") return { background: false, execCommand: trimmed };
  const execCommand = trimmed.slice(0, lastUnquotedAmpersand).trimEnd();
  return execCommand ? { background: true, execCommand } : { background: false, execCommand: trimmed };
}
function managedBashExtension(pi) {
  const runtime = new BashRuntime({
    onForegroundStart: () => showForegroundHint(),
    onForegroundStop: () => clearForegroundHint(),
    onBackgroundPing: (record) => sendBackgroundPing(pi, record)
  });
  pi.on?.("agent_start", (_event, ctx) => {
    if (!capturedSetWidget && ctx?.ui?.setWidget) {
      capturedSetWidget = (key, content) => ctx.ui.setWidget(key, content);
    }
  });
  pi.on?.("session_shutdown", async (event) => {
    activeForegroundCount = 0;
    updateForegroundWidget(void 0);
    capturedSetWidget = null;
    if (event?.reason !== "reload") await runtime.shutdown();
  });
  pi.on?.("user_bash", async (event) => {
    const command = event.command.trim();
    if (!command) return void 0;
    const cwd = event.cwd.trim() || process.cwd();
    const { background, execCommand } = splitUserBashBackground(command);
    if (background) {
      const { bash_id: bashId } = await runtime.startDetachedUserBash(execCommand, cwd, process.env);
      return {
        result: {
          exitCode: 0,
          output: `Detached task ${bashId} \u2014 /ps to manage
`,
          cancelled: false,
          truncated: false
        }
      };
    }
    return {
      operations: {
        exec: async (execCommandFromPi, execCwd, options) => await runtime.executeUserBash(execCommandFromPi, execCwd, options)
      }
    };
  });
  pi.registerTool({
    name: "bash",
    label: "Bash",
    description: `Run a shell command. A foreground command still running after timeout_min (default ${DEFAULT_TIMEOUT_MIN}, max ${MAX_TIMEOUT_MIN}) is moved to the background and a completion notice follows; fetch the result with bash_manage. Use background=true from the start for servers and other long-running work. Without timeout_min, a command running a Meridian wait or foreground spawn stays in the foreground for up to ${MAX_HOLD_MIN} minutes. bash_manage inspects background tasks.`,
    promptSnippet: `Run shell commands; a foreground command still running after ${DEFAULT_TIMEOUT_MIN} minutes is backgrounded and a completion notice follows (fetch the result with bash_manage). Use background=true from the start for servers and long-running work.`,
    parameters: Type5.Object({
      command: Type5.String(),
      timeout_min: Type5.Optional(Type5.Number({ minimum: 1, maximum: MAX_TIMEOUT_MIN })),
      background: Type5.Optional(Type5.Boolean())
    }),
    async execute(_toolCallId, params, signal) {
      const result = await runtime.execute(params, signal);
      const formatted = formatToolResult(result);
      return {
        content: [{ type: "text", text: formatted.text }],
        details: result,
        ...formatted.isError ? { isError: true } : {}
      };
    }
  });
  pi.registerTool({
    name: "bash_manage",
    label: "Bash Manage",
    description: "List, inspect, wait for, kill, or detach Meridian-managed background bash tasks.",
    promptSnippet: "Manage background bash tasks with actions list, output, kill, wait, and detach.",
    parameters: Type5.Object({
      action: Type5.Union([
        Type5.Literal("list"),
        Type5.Literal("output"),
        Type5.Literal("kill"),
        Type5.Literal("wait"),
        Type5.Literal("detach")
      ]),
      bash_id: Type5.Optional(Type5.String()),
      include_completed: Type5.Optional(Type5.Boolean())
    }),
    async execute(_toolCallId, params, signal) {
      const result = await runtime.manage(params, signal);
      const formatted = formatToolResult(result);
      return {
        content: [{ type: "text", text: formatted.text }],
        details: result,
        ...formatted.isError ? { isError: true } : {}
      };
    }
  });
  pi.registerCommand("ps", {
    description: "List Meridian-managed bash tasks for this Pi session.",
    handler: async (_args, ctx) => {
      const loadRows = () => runtime.rows();
      if (!hasTaskPanelUI(ctx)) {
        showTaskText(ctx, formatRows(await loadRows()));
        return;
      }
      await openTaskPanel(ctx, {
        title: "Meridian /ps \u2014 managed bash",
        columns: BASH_PANEL_COLUMNS,
        loadRows,
        getRowId: (row) => row.bash_id,
        loadDetail: (row) => readLogTail(row.log_path, PREVIEW_TAIL_BYTES),
        renderPreview: renderBashPreview,
        emptyMessage: "No Meridian-managed bash tasks.",
        footer: "enter logs \xB7 c clear \xB7 j/k select \xB7 r refresh \xB7 q close",
        onClear: async () => {
          const cleared = await runtime.clearFinished();
          ctx.ui.notify(`cleared ${cleared} finished bash task(s)`, "info");
        },
        onEnter: async (row) => {
          await openLogOverlay(ctx, {
            title: `Bash log ${row.bash_id}`,
            initialFollow: row.status === "running",
            streams: bashLogStreams(row)
          });
        }
      });
    }
  });
  pi.registerCommand("ps:kill", {
    description: "Kill a Meridian-managed bash task.",
    handler: async (args, ctx) => {
      const result = await runtime.manage({ action: "kill", bash_id: args.trim() });
      ctx.ui.notify(JSON.stringify(result, null, 2), "info");
    }
  });
  pi.registerCommand("ps:clear", {
    description: "Clear finished Meridian-managed bash tasks from /ps.",
    handler: async (_args, ctx) => {
      const cleared = await runtime.clearFinished();
      ctx.ui.notify(`cleared ${cleared} finished bash task(s)`, "info");
    }
  });
  pi.registerCommand("ps:logs", {
    description: "Show a Meridian-managed bash task log tail.",
    handler: async (args, ctx) => {
      const bashId = args.trim();
      const row = (await runtime.rows()).find((candidate) => candidate.bash_id === bashId);
      const loadText = async () => {
        if (row) return readInspectableLog(row);
        return `Bash task not found: ${bashId}`;
      };
      if (hasTaskPanelUI(ctx)) {
        await openLogOverlay(ctx, {
          title: `Bash log ${bashId}`,
          initialFollow: row?.status === "running",
          streams: row ? bashLogStreams(row) : [{ id: "combined", label: "combined", loadText }]
        });
        return;
      }
      showTaskText(ctx, await loadText());
    }
  });
  const backgroundForegroundHandler = async (_args, ctx) => {
    const result = await runtime.backgroundForeground();
    if (result.ok) return;
    ctx.ui.notify("No foreground $ task to background", "warning");
  };
  pi.registerCommand("ps:b", {
    description: "Background the foreground $ task.",
    handler: backgroundForegroundHandler
  });
  pi.registerCommand("ps:background", {
    description: "Background the foreground $ task.",
    handler: backgroundForegroundHandler
  });
}
export {
  managedBashExtension as default
};
