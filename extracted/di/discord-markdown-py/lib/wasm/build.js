// Builds the wasm twice: once with SIMD, which memchr only uses when simd128 is on at compile time
// (see .cargo/config.toml), and once without, for engines that lack it. The runtime picks between
// them with wasm-feature-detect; see src/compile-module.js.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const crate = resolve("../../ffi/wasm");
const outDir = resolve("src/lib");

function wasmPack(dir, env = process.env) {
	execFileSync(
		"wasm-pack",
		["build", crate, "--out-dir", dir, "--scope", "discord", "--target", "web"],
		{ stdio: "inherit", env },
	);
}

wasmPack(outDir);

const noSimdDir = mkdtempSync(join(tmpdir(), "discord-markdown-wasm-"));
try {
	// RUSTFLAGS replaces the config's target rustflags outright rather than adding to them, which
	// drops +simd128; the explicit -simd128 keeps it off should it ever become a target default.
	wasmPack(noSimdDir, {
		...process.env,
		RUSTFLAGS: "-C target-feature=-simd128",
	});

	// Both builds share the one JS glue, so whichever module init() or initSync() is handed binds
	// to the same imports. Fail rather than ship a glue that only matches one of them.
	const glue = "discord_markdown_wasm.js";
	if (
		!readFileSync(join(outDir, glue)).equals(
			readFileSync(join(noSimdDir, glue)),
		)
	) {
		throw new Error(
			`The SIMD and non-SIMD builds generated different ${glue}, so they cannot share it.`,
		);
	}

	copyFileSync(
		join(noSimdDir, "discord_markdown_wasm_bg.wasm"),
		join(outDir, "discord_markdown_wasm_bg.nosimd.wasm"),
	);
} finally {
	rmSync(noSimdDir, { recursive: true, force: true });
}
