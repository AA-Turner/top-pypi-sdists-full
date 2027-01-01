// OpenCode supplies facts; the Python Harness owns their platform semantics.
// No prompts, model bodies, or tool results are inspected for classification.
import { writeFileSync } from "node:fs";

export default {
  id: "stable.attribution",
  async setup(ctx) {
    // MCP startup is asynchronous; a fast replay must not outrun tool discovery.
    await ctx.session.hook("prompt", async () => {
      while ((await ctx.mcp.list()).data.some((server) => server.status.status === "pending")) {
        await new Promise((resolve) => setTimeout(resolve, 25));
      }
      // V2 coalesces MCP catalog updates for 100ms after connection. Its
      // connected status alone does not mean the tool transform has refreshed.
      await new Promise((resolve) => setTimeout(resolve, 125));
      await ctx.tool.reload();
    });
    // 2.2.2 can retain exit code 1 after a recovered streaming step. Record
    // only the native execution terminal event, never model text or CLI output.
    const controller = new AbortController();
    if (process.env.STABLE_OPENCODE_COMPLETION) {
      void (async () => {
        for await (const event of ctx.event.subscribe({
          types: ["session.execution.succeeded"], signal: controller.signal,
        })) {
          if (event.data.sessionID === process.env.STABLE_OPENCODE_SESSION_ID) {
            writeFileSync(process.env.STABLE_OPENCODE_COMPLETION, event.data.sessionID);
          }
        }
      })().catch(() => {});
    }
    // The non-interactive run command admits text, not TUI slash commands.
    // Expose native compaction as one awaited command for `opencode api`.
    await ctx.command.transform((editor) => {
      editor.add({
        name: "stable-compact",
        async execute({ sessionID }) {
          const before = await ctx.session.context({ sessionID });
          const previous = before.findLast((message) => message.type === "compaction");
          await ctx.session.compact({ sessionID });
          await ctx.session.wait({ sessionID });
          const messages = await ctx.session.context({ sessionID });
          const compact = messages.findLast((message) => message.type === "compaction");
          if (!compact || compact.id === previous?.id || compact.status !== "completed") {
            throw new Error(compact?.error?.message ?? "No new completed native compaction boundary");
          }
        },
      });
    });
    await ctx.session.hook("model.request", async (event) => {
      const session = await ctx.session.get({ sessionID: event.sessionID });
      const messages = await ctx.session.context({ sessionID: event.sessionID });
      const headers = event.headers;
      headers["x-opencode-request-kind"] = event.kind;
      headers["x-opencode-agent-id"] = session.id;
      headers["x-opencode-agent-type"] = event.agent;
      if (session.parentID) headers["x-opencode-parent-agent-id"] = session.parentID;
      const compact = messages.findLast((message) => message.type === "compaction");
      if (event.kind === "compaction" && compact?.status === "running") {
        headers["x-opencode-compaction"] = compact.reason;
      }
      if (event.kind === "primary" && compact?.status === "completed") {
        const index = messages.indexOf(compact);
        if (!messages.slice(index + 1).some((message) =>
          message.type === "assistant" && message.time.completed !== undefined)) {
          headers["x-opencode-context-compacted"] = compact.reason;
        }
      }
    });
    return () => controller.abort();
  },
};
