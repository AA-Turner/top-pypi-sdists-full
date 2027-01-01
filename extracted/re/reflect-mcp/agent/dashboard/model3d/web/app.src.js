// @scry.entry
// id: code.model3d-web-app~74c7523a
// kind: code
// status: active
// weight: 0.5
// tags: ["scope:dashboard", "dashboard", "topic:3d-models", "3d-models",
//        "three.js", "viewer", "stl"]
// summary: >
//   Source of the text-to-3D maker's page script: the three.js viewer
//   (rotate, pan, zoom), the description and change boxes, Cancel, one
//   automatic repair of code that fails, the binary STL download, the
//   sample parts and the list of models made. Built into
//   agent/design/mocks/model3d/app.js by build.sh. Also: model3d page,
//   OrbitControls, build plate.
// rationale: >
//   The viewer and the download work from a static page; only making a new
//   part needs the dashboard routes.
// applies: >
//   changing the 3D maker's page behaviour
// seeded_questions:
//   - "How does the 3D maker's page write an STL?"
// @scry.entry.end
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

const API = "/api/model3d";
const RUN_LIMIT_MS = 30000;
const WRITE_LIMIT_MS = 100000;
const $ = (id) => document.getElementById(id);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 5000);
camera.up.set(0, 0, 1);
const renderer = new THREE.WebGLRenderer({ canvas: $("view"), antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
const controls = new OrbitControls(camera, $("view"));
scene.add(new THREE.HemisphereLight(0xffffff, 0x223344, 2.2));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(1, -2, 3);
scene.add(sun);
const material = new THREE.MeshStandardMaterial({ color: 0x3d8bff, flatShading: true, roughness: 0.6 });
let shown = null;
let plate = null;
let current = null; // { positions, triangles, description, code }
let pending = null; // { abort(), }

function draw() {
  renderer.render(scene, camera);
}
function resize() {
  const box = $("view").parentElement;
  renderer.setSize(box.clientWidth, box.clientHeight, false);
  camera.aspect = box.clientWidth / box.clientHeight;
  camera.updateProjectionMatrix();
  draw();
}
new ResizeObserver(resize).observe($("view").parentElement);
controls.addEventListener("change", draw);

function show(mesh) {
  if (shown) { scene.remove(shown); shown.geometry.dispose(); }
  if (plate) { scene.remove(plate); plate.geometry.dispose(); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(mesh.positions, 3));
  geometry.setIndex(new THREE.BufferAttribute(mesh.triangles, 1));
  geometry.computeBoundingSphere();
  geometry.computeBoundingBox();
  shown = new THREE.Mesh(geometry, material);
  scene.add(shown);
  const radius = geometry.boundingSphere.radius;
  const size = Math.ceil((radius * 3) / 10) * 10;
  plate = new THREE.GridHelper(size, size / 10, 0x2a5f9e, 0x16324f);
  plate.rotation.x = Math.PI / 2;
  scene.add(plate);
  const centre = geometry.boundingSphere.center;
  // Far enough that the part fits a narrow phone view too.
  const distance = radius * 3.2 / Math.min(1, camera.aspect);
  controls.target.copy(centre);
  camera.position.set(centre.x + distance * 0.55, centre.y - distance * 0.7, centre.z + distance * 0.45);
  controls.update();
  draw();
  const box = geometry.boundingBox;
  const mm = ["x", "y", "z"].map((k) => (box.max[k] - box.min[k]).toFixed(1)).join(" x ");
  const pieces = mesh.pieces > 1 ? `, ${mesh.pieces} separate pieces` : "";
  $("facts").textContent = `${mm} mm, ${(mesh.triangles.length / 3).toLocaleString("en-US")} triangles${pieces}`;
  $("download").disabled = false;
}

function stlBytes({ positions, triangles }) {
  const n = triangles.length / 3;
  const view = new DataView(new ArrayBuffer(84 + n * 50));
  view.setUint32(80, n, true);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const u = new THREE.Vector3(), normal = new THREE.Vector3();
  let at = 84;
  const put = (v) => { for (const x of [v.x, v.y, v.z]) { view.setFloat32(at, x, true); at += 4; } };
  for (let i = 0; i < n; i++) {
    a.fromArray(positions, triangles[i * 3] * 3);
    b.fromArray(positions, triangles[i * 3 + 1] * 3);
    c.fromArray(positions, triangles[i * 3 + 2] * 3);
    normal.subVectors(c, b).cross(u.subVectors(a, b)).normalize();
    put(normal); put(a); put(b); put(c);
    at += 2;
  }
  return view.buffer;
}

// The samples are STL files: merge equal corners back into shared ones.
function readStl(buffer) {
  const view = new DataView(buffer);
  const n = view.getUint32(80, true);
  const seen = new Map();
  const positions = [];
  const triangles = new Uint32Array(n * 3);
  for (let i = 0; i < n; i++) {
    for (let k = 0; k < 3; k++) {
      const at = 84 + i * 50 + 12 + k * 12;
      const p = [0, 4, 8].map((o) => view.getFloat32(at + o, true));
      const key = p.join(",");
      if (!seen.has(key)) { seen.set(key, positions.length / 3); positions.push(...p); }
      triangles[i * 3 + k] = seen.get(key);
    }
  }
  return { positions: new Float32Array(positions), triangles };
}

function status(text, bad = false) {
  $("status").textContent = text;
  $("status").classList.toggle("bad", bad);
}

function working(on) {
  for (const id of ["make", "change"]) $(id).disabled = on || !live;
  $("cancel").hidden = !on;
  $("retry").hidden = true;
}

function runCode(code, signal) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(`${API}/worker.js`, { type: "module" });
    const stop = (error) => { clearTimeout(timer); worker.terminate(); reject(error); };
    const timer = setTimeout(() => stop(new Error("building the shape took more than 30 seconds")), RUN_LIMIT_MS);
    signal.addEventListener("abort", () => stop(new DOMException("cancelled", "AbortError")));
    worker.onerror = () => stop(new Error("the geometry worker did not start"));
    worker.onmessage = ({ data }) => {
      if (!data.ok) return stop(new Error(data.error));
      clearTimeout(timer);
      worker.terminate();
      resolve(data);
    };
    worker.postMessage({ code });
  });
}

async function write(body, signal) {
  const timer = setTimeout(() => pending && pending.abort("timeout"), WRITE_LIMIT_MS);
  try {
    const response = await fetch(`${API}/generate`, {
      method: "POST", signal,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.code) throw new Error(data.error || `the server answered ${response.status}`);
    return data;
  } finally {
    clearTimeout(timer);
  }
}

async function make(description, base) {
  if (pending) return;
  const abort = new AbortController();
  pending = abort;
  working(true);
  try {
    status(base ? "Changing the part..." : "Writing the shape... (about 15 seconds)");
    let made = await write({ description, code: base || "" }, abort.signal);
    let mesh;
    status("Building the shape...");
    try {
      mesh = await runCode(made.code, abort.signal);
    } catch (error) {
      if (error.name === "AbortError") throw error;
      status("That code failed. Fixing it once...");
      made = await write({ description, code: made.code, error: error.message }, abort.signal);
      mesh = await runCode(made.code, abort.signal);
    }
    if (mesh.pieces > 1) {
      status(`It came out in ${mesh.pieces} pieces. Joining them...`);
      try {
        const error = `the result is ${mesh.pieces} separate solids; they must overlap into one solid part`;
        const joined = await write({ description, code: made.code, error }, abort.signal);
        const next = await runCode(joined.code, abort.signal);
        if (next.pieces < mesh.pieces) { made = joined; mesh = next; }
      } catch (error) {
        if (abort.signal.aborted) throw error; // else keep the part we have
      }
    }
    open({ ...mesh, description, code: made.code });
    status(`Made in ${made.seconds} s.`);
    refreshList();
  } catch (error) {
    if (abort.signal.aborted) {
      status(abort.signal.reason === "timeout" ? "That took too long. Try again." : "Cancelled.", abort.signal.reason === "timeout");
    } else {
      status(`Could not make it: ${error.message}`, true);
    }
    working(false);
    $("retry").hidden = false;
    $("retry").onclick = () => make(description, base);
    pending = null;
    return;
  }
  working(false);
  pending = null;
}

function open(model) {
  current = model;
  show(model);
  $("code").textContent = model.code || "This sample was made earlier. Its code is not on the page.";
}

async function openSample(sample) {
  status("Loading...");
  try {
    const response = await fetch(`samples/${sample.stl}`, { signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw new Error(`the server answered ${response.status}`);
    const mesh = readStl(await response.arrayBuffer());
    const code = await fetch(`samples/${sample.code}`, { signal: AbortSignal.timeout(20000) });
    open({ ...mesh, description: sample.description, code: code.ok ? await code.text() : "" });
    status(`Sample: ${sample.description}`);
  } catch (error) {
    status(`Could not load the sample: ${error.message}`, true);
  }
}

function chip(label, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "chip";
  button.textContent = label;
  button.onclick = onClick;
  return button;
}

async function refreshList() {
  if (!live) return;
  const response = await fetch(`${API}/models`, { signal: AbortSignal.timeout(20000) }).catch(() => null);
  if (!response || !response.ok) return;
  const { models } = await response.json();
  $("made-head").hidden = models.length === 0;
  $("made").replaceChildren(...models.map((row) => chip(row.description, async () => {
    if (pending) return;
    const abort = new AbortController();
    pending = abort;
    working(true);
    status("Opening...");
    try {
      const one = await fetch(`${API}/models/${row.id}`, { signal: abort.signal }).then((r) => r.json());
      const mesh = await runCode(one.code, abort.signal);
      open({ ...mesh, description: one.description, code: one.code });
      status(one.description);
    } catch (error) {
      status(abort.signal.aborted ? "Cancelled." : `Could not open it: ${error.message}`, !abort.signal.aborted);
    }
    working(false);
    pending = null;
  })));
}

$("ask").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("description").value.trim();
  if (text) make(text);
  else status("Describe the part first.", true);
});
$("refine").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("changes").value.trim();
  if (!text) return status("Say what to change.", true);
  if (!current || !current.code) return status("Open a part with code first.", true);
  make(text, current.code);
});
$("cancel").onclick = () => pending && pending.abort();
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && pending) pending.abort();
});
$("download").onclick = () => {
  const url = URL.createObjectURL(new Blob([stlBytes(current)], { type: "model/stl" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = (current.description.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40) || "part") + ".stl";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
};

let live = false;
(async () => {
  const health = await fetch(`${API}/health`, { signal: AbortSignal.timeout(10000) }).catch(() => null);
  live = !!health && health.ok;
  working(false);
  $("offline").hidden = live;
  refreshList();
  const list = await fetch("samples/samples.json", { signal: AbortSignal.timeout(20000) })
    .then((r) => (r.ok ? r.json() : [])).catch(() => []);
  $("samples").replaceChildren(...list.map((s) => chip(s.description, () => openSample(s))));
  if (list.length && !current) openSample(list[0]);
})();
