//! Signal-sampling profiler for the evaluator, using the `pprof` crate
//! (SIGPROF/setitimer based — needs neither `perf` nor root, so it works where
//! `perf_event_paranoid` blocks perf-based tools).
//!
//! Build with debug info so stacks symbolicate:
//!   CARGO_PROFILE_RELEASE_DEBUG=2 \
//!     cargo run -q --release -p jsonata --example profile -- <scenario|all> [secs] [parse|eval]
//!
//! Prints a self-time histogram (samples per leaf function) and writes a
//! flamegraph SVG to perf/out/.

use std::collections::HashMap;
use std::time::{Duration, Instant};

use jsonata::json::parse_json;
use jsonata::value::JValue;
use jsonata::Jsonata;

fn main() {
    let mut args = std::env::args().skip(1);
    let want = args.next().filter(|s| s != "all");
    let secs: f64 = args.next().and_then(|s| s.parse().ok()).unwrap_or(6.0);
    let mode = args.next().unwrap_or_else(|| "eval".to_string());

    let src = std::fs::read_to_string("perf/scenarios.json").expect("read scenarios.json");
    let arr = parse_json(&src).expect("parse").as_array().unwrap().clone();

    // (name, expr, compiled, data)
    let mut jobs: Vec<(String, String, Jsonata, JValue)> = Vec::new();
    for sc in arr.iter() {
        let o = sc.as_object().unwrap();
        let name = o.get("name").and_then(|v| v.as_str()).unwrap().to_string();
        if let Some(w) = &want {
            if &name != w {
                continue;
            }
        }
        let expr = o.get("expr").and_then(|v| v.as_str()).unwrap().to_string();
        let data = o.get("data").cloned().unwrap_or(JValue::Undefined);
        let compiled = Jsonata::new(&expr).expect("compile");
        jobs.push((name, expr, compiled, data));
    }
    assert!(!jobs.is_empty(), "no matching scenario");

    let guard = pprof::ProfilerGuardBuilder::default()
        .frequency(4000)
        .blocklist(&["libc", "libgcc", "pthread", "vdso"])
        .build()
        .unwrap();

    let per = Duration::from_secs_f64(secs / jobs.len() as f64);
    for (name, expr, compiled, data) in &jobs {
        let t = Instant::now();
        let mut n = 0u64;
        if mode == "parse" {
            while t.elapsed() < per {
                let c = Jsonata::new(expr).unwrap();
                std::hint::black_box(&c);
                n += 1;
            }
        } else {
            while t.elapsed() < per {
                let r = compiled.evaluate(data.clone(), None).unwrap();
                std::hint::black_box(&r);
                n += 1;
            }
        }
        eprintln!("[profile:{}] {}: {} iters", mode, name, n);
    }

    let report = guard.report().build().unwrap();

    // Self-time histogram: attribute each sample to its innermost (leaf) symbol.
    let mut self_counts: HashMap<String, isize> = HashMap::new();
    let mut total = 0isize;
    for (frames, count) in report.data.iter() {
        total += *count;
        if let Some(leaf) = frames.frames.first() {
            if let Some(sym) = leaf.first() {
                *self_counts.entry(short(&format!("{}", sym))).or_insert(0) += *count;
            }
        }
    }
    let mut v: Vec<(String, isize)> = self_counts.into_iter().collect();
    v.sort_by(|a, b| b.1.cmp(&a.1));

    println!("\n=== self-time (leaf), {} samples ===", total);
    for (sym, c) in v.iter().take(30) {
        println!(
            "{:>6.1}%  {:>6}  {}",
            100.0 * *c as f64 / total.max(1) as f64,
            c,
            sym
        );
    }

    let label = want.as_deref().unwrap_or("all");
    let path = format!("perf/out/flamegraph-{}-{}.svg", mode, label);
    let f = std::fs::File::create(&path).unwrap();
    report.flamegraph(f).unwrap();
    eprintln!("\nwrote {}", path);
}

/// Trim the crate path and the trailing disambiguator hash for readability.
fn short(s: &str) -> String {
    let s = s.split("::h").next().unwrap_or(s); // strip ::h<hash>
    s.to_string()
}
