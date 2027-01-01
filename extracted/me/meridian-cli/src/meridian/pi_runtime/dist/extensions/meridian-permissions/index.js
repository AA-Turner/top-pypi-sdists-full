// extensions/meridian-permissions/src/index.ts
import { spawn } from "child_process";
var POLICY_ENV = "_MERIDIAN_TOOL_POLICY";
var EVALUATOR_ENV = "_MERIDIAN_TOOL_EVALUATOR";
var DENIAL_PREFIX = "Blocked by Meridian policy: ";
var EVALUATOR_TIMEOUT_MS = 1e4;
function parseEvaluatorArgv(raw) {
  if (!process.env[POLICY_ENV]) throw new Error(`Pi permission policy is missing: ${POLICY_ENV} is not set`);
  if (!raw) throw new Error(`Pi permission evaluator is missing: ${EVALUATOR_ENV} is not set`);
  const value = JSON.parse(raw);
  if (!Array.isArray(value) || value.length === 0 || value.some((part) => typeof part !== "string")) {
    throw new Error("Pi permission evaluator is not a command line");
  }
  return value;
}
function parseDecision(stdout) {
  const value = JSON.parse(stdout);
  const candidate = value;
  if (typeof candidate !== "object" || candidate === null || !["allow", "ask", "deny"].includes(String(candidate.action)) || typeof candidate.detail !== "string" || typeof candidate.reason !== "string") {
    throw new Error("the evaluator answered with an unknown shape");
  }
  return candidate;
}
function evaluateToolCall(argv, tool, input, cwd = process.cwd()) {
  return new Promise((resolve, reject) => {
    const child = spawn(argv[0], [...argv.slice(1), "--json"], {
      stdio: ["pipe", "pipe", "pipe"],
      env: process.env,
      timeout: EVALUATOR_TIMEOUT_MS
    });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf-8").on("data", (chunk) => stdout += chunk);
    child.stderr.setEncoding("utf-8").on("data", (chunk) => stderr += chunk);
    child.once("error", reject);
    child.once("close", (code, signal) => {
      if (code !== 0) {
        reject(new Error(`evaluator ${signal ?? `exited ${code}`}${stderr ? `: ${stderr.trim()}` : ""}`));
        return;
      }
      try {
        resolve(parseDecision(stdout));
      } catch (error) {
        reject(error);
      }
    });
    child.stdin.on("error", () => void 0);
    child.stdin.end(JSON.stringify({ tool_name: tool, tool_input: input, cwd }));
  });
}
function meridianPermissionsExtension(pi) {
  const argv = parseEvaluatorArgv(process.env[EVALUATOR_ENV]);
  pi.on("tool_call", async (event, ctx) => {
    const input = event.input;
    let decision;
    try {
      decision = await evaluateToolCall(argv, event.toolName, input);
    } catch (error) {
      return {
        block: true,
        reason: `${DENIAL_PREFIX}the tool policy could not be evaluated (${error.message}).`
      };
    }
    if (decision.action === "allow") return void 0;
    let reason = decision.reason;
    if (decision.action === "ask") {
      if (process.env.MERIDIAN_SESSION_ROLE === "primary" && ctx.mode === "tui") {
        if (await ctx.ui.confirm(`Allow ${event.toolName}?`, decision.detail)) return void 0;
        reason = "Denied by the user.";
      }
    }
    return { block: true, reason };
  });
}
export {
  meridianPermissionsExtension as default,
  evaluateToolCall
};
