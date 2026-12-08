import { readFileSync } from "node:fs";

// wasm-feature-detect only answers asynchronously, so this path cannot ask it. It does not need
// to: Node has shipped wasm SIMD since 16.4, and init() still detects for anyone who calls it.
const wasmUrl = new URL("./lib/discord_markdown_wasm_bg.wasm", import.meta.url);

export function compileModuleSync() {
	return new WebAssembly.Module(readFileSync(wasmUrl));
}
