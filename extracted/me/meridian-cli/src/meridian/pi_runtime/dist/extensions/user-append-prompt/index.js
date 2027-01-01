// extensions/user-append-prompt/src/index.ts
import { existsSync, readFileSync } from "fs";
import { join } from "path";
import { CONFIG_DIR_NAME, getAgentDir } from "@earendil-works/pi-coding-agent";
function readUserAppendPrompt(ctx) {
  const candidates = [join(getAgentDir(), "APPEND_SYSTEM.md")];
  if (ctx.isProjectTrusted()) candidates.unshift(join(ctx.cwd, CONFIG_DIR_NAME, "APPEND_SYSTEM.md"));
  const path = candidates.find((candidate) => existsSync(candidate));
  return path === void 0 ? void 0 : readFileSync(path, "utf8").replace(/^\uFEFF/, "");
}
function userAppendPromptExtension(pi) {
  let userPrompt;
  pi.on("session_start", (_event, ctx) => {
    userPrompt = readUserAppendPrompt(ctx);
  });
  pi.on("before_agent_start", (event) => {
    if (!userPrompt) return;
    const options = event.systemPromptOptions;
    options.appendSystemPrompt = options.appendSystemPrompt ? `${userPrompt}

${options.appendSystemPrompt}` : userPrompt;
  });
}
export {
  userAppendPromptExtension as default
};
