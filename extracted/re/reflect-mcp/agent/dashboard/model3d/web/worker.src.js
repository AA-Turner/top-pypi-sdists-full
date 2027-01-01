// @scry.entry
// id: code.model3d-web-worker~fd93214f
// kind: code
// status: active
// weight: 0.5
// tags: ["scope:dashboard", "dashboard", "topic:3d-models", "3d-models",
//        "manifold", "web-worker", "stl"]
// summary: >
//   Source of the geometry worker of the text-to-3D maker: runs the
//   generated manifold-3d code, places the part on the z = 0 plate and
//   posts back triangles, size, volume and the number of separate pieces.
//   Built into ../worker.bundle.js by build.sh. Also: model3d worker,
//   mesh, watertight.
// rationale: >
//   Generated code runs only here, under the worker route's policy.
// applies: >
//   changing how generated 3D code is run or what it may use
// seeded_questions:
//   - "What runs the generated 3D code?"
// @scry.entry.end
import Module from "manifold-3d/manifold.js";
import wasm from "manifold-3d/manifold.wasm";

const ready = Module({ wasmBinary: wasm }).then((m) => {
  m.setup();
  m.setCircularSegments(96);
  return m;
});

self.onmessage = async (event) => {
  const { code } = event.data;
  try {
    const m = await ready;
    const run = new Function("Manifold", "CrossSection", '"use strict";\n' + code);
    let part = run(m.Manifold, m.CrossSection);
    if (Array.isArray(part)) part = m.Manifold.union(part);
    if (!(part instanceof m.Manifold)) throw new Error("the code did not return a Manifold");
    if (part.isEmpty()) throw new Error("the part is empty (status " + String(part.status()) + ")");
    const box = part.boundingBox();
    part = part.translate([
      -(box.min[0] + box.max[0]) / 2,
      -(box.min[1] + box.max[1]) / 2,
      -box.min[2],
    ]);
    const mesh = part.getMesh();
    const count = mesh.vertProperties.length / mesh.numProp;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 3; k++) positions[i * 3 + k] = mesh.vertProperties[i * mesh.numProp + k];
    }
    const triangles = new Uint32Array(mesh.triVerts);
    self.postMessage({
      ok: true,
      positions,
      triangles,
      size: [0, 1, 2].map((k) => box.max[k] - box.min[k]),
      volume: part.volume(),
      pieces: part.decompose().length,
    });
  } catch (error) {
    self.postMessage({ ok: false, error: String((error && error.message) || error) });
  }
};
