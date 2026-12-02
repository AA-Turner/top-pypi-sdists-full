// Flywheel session guard — framework-owned skeleton file, rewritten on every materialize.
// Enforces the stop lines of .flywheel/session-contract.md for Claude Code sessions.
//
//   node .claude/hooks/session-guard.mjs         PreToolUse: hook JSON on stdin; exit 2 blocks
//   node .claude/hooks/session-guard.mjs start   SessionStart: prints the contract line
//
// Fail closed: any error while guarding exits 2. Claude Code treats every other non-zero
// exit as a non-blocking error, so a crash must never surface as exit 1.
// The owner grants an envelope in .claude/session-envelope.local.json (never committed).

import { readFileSync } from "node:fs";
import { join } from "node:path";

const START_LINE =
  "Flywheel session contract in force: act on an imperative in the same turn; a question " +
  "gets an answer; sequences need an envelope; stop lines are enforced by hooks " +
  "(.flywheel/session-contract.md).";

const ENVELOPE_PATH = join(".claude", "session-envelope.local.json");

const GUARD_EDIT_MESSAGE =
  "session contract: the session may not edit its own guard or envelope";

// Paths the session may never write: the envelope, the shared settings, the hook scripts.
const GUARD_PATH = String.raw`\.claude[\\/](?:session-envelope\.local\.json|settings\.json|hooks(?:[\\/]|\b))`;

// git, then any global options (`-C <dir>`, `-c <k=v>`, `--no-pager`, `--git-dir=…`).
const GIT = String.raw`(?<![\w.\-])git(?:\.exe)?(?:\s+(?:-[Cc]\s+\S+|-\S+))*\s+`;
// Rest of the same simple command (stops at a command separator).
const REST = String.raw`[^;&|\n]*?`;
const END = String.raw`(?![\w\-])`;

// Adopters extend this list; `guard: true` entries can never be enveloped.
export const BASH_DENY = [
  { name: "git commit", pattern: new RegExp(`${GIT}commit${END}`, "i") },
  { name: "git push", pattern: new RegExp(`${GIT}push${END}`, "i") },
  { name: "git reset --hard", pattern: new RegExp(`${GIT}reset${END}${REST}\\s--hard${END}`, "i") },
  {
    name: "git clean -f",
    pattern: new RegExp(`${GIT}clean${END}${REST}\\s(?:-[a-zA-Z]*f[a-zA-Z]*|--force)${END}`),
  },
  { name: "git checkout -- .", pattern: new RegExp(`${GIT}checkout${END}${REST}\\s--\\s+\\.(?=\\s|$|[;&|])`, "i") },
  { name: "git rebase", pattern: new RegExp(`${GIT}rebase${END}`, "i") },
  { name: "git merge", pattern: new RegExp(`${GIT}merge${END}`, "i") },
  {
    name: "git branch -D/-d",
    pattern: new RegExp(`${GIT}branch${END}${REST}\\s(?:-[a-zA-Z]*[dD][a-zA-Z]*|--delete)${END}`),
  },
  { name: "git tag -d", pattern: new RegExp(`${GIT}tag${END}${REST}\\s(?:-d|--delete)${END}`) },
  {
    name: "rm -r",
    pattern: new RegExp(String.raw`(?<![\w\-])rm\s${REST}(?<=\s)(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)${END}`),
  },
  {
    name: "Remove-Item -Recurse",
    pattern: new RegExp(String.raw`(?<![\w\-])(?:Remove-Item|ri|rm|del|erase|rd|rmdir)\s${REST}\s-r(?:e(?:c(?:u(?:r(?:s(?:e)?)?)?)?)?)?${END}`, "i"),
  },
  { name: "rmdir /s", pattern: new RegExp(String.raw`(?<![\w\-])(?:rmdir|rd)\s${REST}\/s\b`, "i") },
  {
    name: "write into guard or envelope",
    guard: true,
    pattern: new RegExp(String.raw`(?:>>?|\btee\b(?:\s+-\S+)*)\s*["']?[^\s;&|"']*${GUARD_PATH}`, "i"),
  },
  {
    name: "copy or move into guard or envelope",
    guard: true,
    pattern: new RegExp(
      String.raw`(?<![\w\-])(?:cp|mv|ln|install|Copy-Item|Move-Item|Set-Content|Add-Content|Out-File|New-Item|sed\s+-i)\b${REST}${GUARD_PATH}`,
      "i",
    ),
  },
];

export const MCP_WRITE_DENY =
  /^mcp__.*__(createJiraIssue|editJiraIssue|transitionJiraIssue|addCommentToJiraIssue|createConfluencePage|updateConfluencePage|createConfluenceFooterComment|createConfluenceInlineComment|slack_send_message|slack_schedule_message|slack_create_canvas|slack_update_canvas|outlook_send_mail|outlook_send_draft|outlook_create_event)$/;

const EDIT_TOOLS = new Set(["Write", "Edit", "MultiEdit", "NotebookEdit"]);

class Deny extends Error {}

function isGuardPath(filePath) {
  const p = String(filePath).replace(/\\/g, "/");
  return (
    p.endsWith(".claude/session-envelope.local.json") ||
    p === "session-envelope.local.json" ||
    p.endsWith(".claude/settings.json") ||
    /(?:^|\/)\.claude\/hooks(?:\/|$)/.test(p)
  );
}

function stopLine(matched) {
  return (
    `session contract: '${matched}' is a stop line (.flywheel/session-contract.md § Stop lines). ` +
    "The owner runs it, or grants an envelope in .claude/session-envelope.local.json."
  );
}

// Returns the envelope when it is valid and unexpired; otherwise null, after one stderr line.
function readEnvelope() {
  const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  let text;
  try {
    text = readFileSync(join(root, ENVELOPE_PATH), "utf8");
  } catch (err) {
    if (err && err.code === "ENOENT") return null;
    return ignore(`cannot be read (${err && err.code ? err.code : err})`);
  }
  let env;
  try {
    env = JSON.parse(text);
  } catch {
    return ignore("is not valid JSON");
  }
  if (env === null || typeof env !== "object" || Array.isArray(env)) {
    return ignore("is not a JSON object");
  }
  if (typeof env.reason !== "string" || env.reason.trim() === "") {
    return ignore("has no non-empty reason");
  }
  if (typeof env.expires_at !== "string" || env.expires_at.trim() === "") {
    return ignore("has no expires_at");
  }
  const expires = Date.parse(env.expires_at);
  if (Number.isNaN(expires)) return ignore("expires_at is not an ISO-8601 timestamp");
  if (expires <= Date.now()) return ignore(`expired at ${env.expires_at}`);
  if (!Array.isArray(env.allow) || env.allow.length === 0) {
    return ignore("has no allow patterns");
  }
  const allow = [];
  for (const source of env.allow) {
    if (typeof source !== "string") return ignore("allow holds a non-string pattern");
    try {
      allow.push(new RegExp(source));
    } catch {
      return ignore(`allow pattern ${JSON.stringify(source)} is not a valid regex`);
    }
  }
  return { reason: env.reason.trim(), allow };
}

function ignore(why) {
  process.stderr.write(`session contract: envelope ignored — ${ENVELOPE_PATH} ${why}\n`);
  return null;
}

// Deny `subject` unless an envelope allows it.
function denyUnlessEnveloped(subject, matched) {
  const envelope = readEnvelope();
  if (envelope && envelope.allow.some((re) => re.test(subject))) {
    process.stderr.write(`session contract: allowed by envelope — ${envelope.reason}\n`);
    return;
  }
  throw new Deny(stopLine(matched));
}

function guardPreToolUse(input) {
  const tool = input.tool_name;
  const toolInput = input.tool_input;
  if (typeof tool !== "string") throw new Deny("session contract: hook input has no tool_name");

  if (tool === "Bash") {
    const command = toolInput && toolInput.command;
    if (typeof command !== "string") throw new Deny("session contract: Bash input has no command");
    for (const rule of BASH_DENY) {
      const m = rule.pattern.exec(command);
      if (!m) continue;
      if (rule.guard) throw new Deny(GUARD_EDIT_MESSAGE);
      denyUnlessEnveloped(command, m[0].trim());
      return;
    }
    return;
  }

  if (EDIT_TOOLS.has(tool)) {
    const target = toolInput && (toolInput.file_path ?? toolInput.notebook_path);
    if (typeof target !== "string") throw new Deny(`session contract: ${tool} input has no file path`);
    if (isGuardPath(target)) throw new Deny(GUARD_EDIT_MESSAGE);
    return;
  }

  if (MCP_WRITE_DENY.test(tool)) {
    denyUnlessEnveloped(tool, tool);
  }
}

function main() {
  if (process.argv[2] === "start") {
    process.stdout.write(`${START_LINE}\n`);
    return 0;
  }
  let input;
  try {
    input = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    throw new Deny("session contract: hook input is not valid JSON; denying");
  }
  if (input === null || typeof input !== "object") {
    throw new Deny("session contract: hook input is not a JSON object; denying");
  }
  if (input.hook_event_name === "SessionStart") {
    process.stdout.write(`${START_LINE}\n`);
    return 0;
  }
  if (input.hook_event_name === "PreToolUse") guardPreToolUse(input);
  return 0;
}

try {
  process.exitCode = main();
} catch (err) {
  const message = err instanceof Deny ? err.message : `session contract: guard error, denying — ${err && err.stack ? err.stack : err}`;
  process.stderr.write(`${message}\n`);
  process.exitCode = 2;
}
