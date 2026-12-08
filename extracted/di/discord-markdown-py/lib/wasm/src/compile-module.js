import { simd } from "wasm-feature-detect";

// Both URLs stay literal so bundlers see and emit both files; only the one picked is fetched.
const simdUrl = new URL("./lib/discord_markdown_wasm_bg.wasm", import.meta.url);
const noSimdUrl = new URL(
	"./lib/discord_markdown_wasm_bg.nosimd.wasm",
	import.meta.url,
);

export async function compileModule() {
	const url = (await simd()) ? simdUrl : noSimdUrl;
	return WebAssembly.compileStreaming(fetch(url));
}
