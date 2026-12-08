import { readFile } from "node:fs/promises";
import { simd } from "wasm-feature-detect";

const simdUrl = new URL("./lib/discord_markdown_wasm_bg.wasm", import.meta.url);
const noSimdUrl = new URL(
	"./lib/discord_markdown_wasm_bg.nosimd.wasm",
	import.meta.url,
);

export async function compileModule() {
	const url = (await simd()) ? simdUrl : noSimdUrl;
	return WebAssembly.compile(await readFile(url));
}
