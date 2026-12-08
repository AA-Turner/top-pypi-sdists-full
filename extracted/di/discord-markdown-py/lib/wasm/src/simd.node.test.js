import { readFileSync } from "node:fs";
import { expect, test, vi } from "vitest";

import { parse, parseLossless } from "./index.js";

const detected = vi.hoisted(() => ({ simd: true }));
vi.mock("wasm-feature-detect", () => ({ simd: async () => detected.simd }));

const reads = vi.hoisted(() => []);
vi.mock("node:fs/promises", async (importOriginal) => {
	const fs = await importOriginal();
	return {
		...fs,
		readFile: (path, ...rest) => {
			reads.push(String(path));
			return fs.readFile(path, ...rest);
		},
	};
});

// A copy of the package with its own glue, so its wasm instance is separate from the one above.
async function freshPackage() {
	vi.resetModules();
	return import("./index.js");
}

const CONTENT = [
	"ddevs_announcement",
	"helldivers_announcement",
	"discordjs_announcement",
].map((name) =>
	readFileSync(
		new URL(`../../../test_content/${name}/content.md`, import.meta.url),
		"utf-8",
	),
);

// Node runs the SIMD build, so the non-SIMD one is never exercised unless asked for.
test("the non-SIMD build parses the same as the SIMD build", async () => {
	const noSimd = await freshPackage();
	// Were it the same instance, this would compare the non-SIMD build with itself.
	expect(noSimd.parse).not.toBe(parse);
	noSimd.initSync(
		new WebAssembly.Module(
			readFileSync(
				new URL("./lib/discord_markdown_wasm_bg.nosimd.wasm", import.meta.url),
			),
		),
	);

	for (const content of CONTENT) {
		expect(noSimd.parse(content)).toEqual(parse(content));
		expect(noSimd.parseLossless(content)).toEqual(parseLossless(content));
	}
});

test.each([
	[true, "discord_markdown_wasm_bg.wasm"],
	[false, "discord_markdown_wasm_bg.nosimd.wasm"],
])("init() with SIMD support %s loads %s", async (simd, file) => {
	detected.simd = simd;
	reads.length = 0;

	const pkg = await freshPackage();
	await pkg.init();

	expect(reads).toHaveLength(1);
	expect(reads[0].endsWith(`/lib/${file}`)).toBe(true);
	expect(pkg.parse("**hi**")).toEqual(parse("**hi**"));
});
