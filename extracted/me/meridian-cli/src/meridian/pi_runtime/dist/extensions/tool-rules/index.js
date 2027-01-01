// extensions/tool-rules/src/index.ts
function toolRulesExtension(pi) {
  pi.on("before_agent_start", (event) => {
    const { selectedTools, hiddenTools, sections } = event.systemPromptOptions;
    const declared = new Set(selectedTools.filter((name) => !hiddenTools.includes(name)));
    const rules = pi.getAllTools().filter((tool) => declared.has(tool.name) && tool.sourceInfo.source !== "builtin").flatMap((tool) => tool.promptGuidelines ?? []).map((rule) => rule.trim()).filter(Boolean);
    if (rules.length > 0) {
      const formatted = [...new Set(rules)].map((rule) => `- ${rule}`).join("\n");
      sections.rules = sections.rules ? `${sections.rules}
${formatted}` : formatted;
    }
  });
}
export {
  toolRulesExtension as default
};
