// river-client's bundled protos: the wire contract its Python code encodes
// with, inside the package tree so an sdist builds on its own.
const PROTO_DIR: &str = "../proto";

// The bundled river.proto keeps the server's google.api HTTP annotations.
// Like scripts/gen_proto.py, drop them before compiling: they are
// server-side configuration with no effect on the wire format.
const HTTP_OPTION: &str = "option (google.api.http)";
const SERVER_ONLY_IMPORTS: [&str; 2] = [
    "import \"google/api/annotations.proto\";\n",
    "import \"google/api/field_behavior.proto\";\n",
];

fn strip_server_only(proto: &str) -> Result<String, String> {
    let mut kept = String::with_capacity(proto.len());
    let mut index = 0;
    while let Some(found) = proto[index..].find(HTTP_OPTION) {
        let marker = index + found;
        let line_start = proto[..marker].rfind('\n').map_or(0, |at| at + 1);
        kept.push_str(&proto[index..line_start]);
        index = end_of_option_block(proto, marker)?;
    }
    kept.push_str(&proto[index..]);
    for statement in SERVER_ONLY_IMPORTS {
        kept = kept.replace(statement, "");
    }
    if kept.contains("google.api") || kept.contains("google/api") {
        return Err("google.api references survived the server-only proto strip".into());
    }
    Ok(kept)
}

fn end_of_option_block(proto: &str, marker: usize) -> Result<usize, String> {
    let statement_end = marker
        + proto[marker..]
            .find(';')
            .ok_or("unterminated google.api.http option")?;
    let brace = marker
        + proto[marker..statement_end]
            .find('{')
            .ok_or("google.api.http option is not in brace form")?;
    let mut depth = 0usize;
    for (offset, byte) in proto.as_bytes()[brace..].iter().enumerate() {
        match byte {
            b'{' => depth += 1,
            b'}' => {
                depth -= 1;
                if depth == 0 {
                    let close = brace + offset;
                    let end = close + proto[close..].find(';').ok_or("unterminated option")? + 1;
                    return Ok(if proto[end..].starts_with('\n') {
                        end + 1
                    } else {
                        end
                    });
                }
            }
            _ => {}
        }
    }
    Err("unterminated google.api.http option block in river.proto".into())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    println!("cargo:rerun-if-changed={PROTO_DIR}");
    let staged = std::path::PathBuf::from(std::env::var("OUT_DIR")?).join("proto");
    std::fs::create_dir_all(&staged)?;
    let river = std::fs::read_to_string(format!("{PROTO_DIR}/river.proto"))?;
    std::fs::write(staged.join("river.proto"), strip_server_only(&river)?)?;
    std::fs::copy(
        format!("{PROTO_DIR}/top_logprobs.proto"),
        staged.join("top_logprobs.proto"),
    )?;
    let fds = protox::compile([staged.join("river.proto")], [&staged])?;
    // Messages only: the core frames its own requests and calls.
    tonic_prost_build::configure()
        .bytes(".")
        .build_client(false)
        .build_server(false)
        .compile_fds(fds)?;
    Ok(())
}
