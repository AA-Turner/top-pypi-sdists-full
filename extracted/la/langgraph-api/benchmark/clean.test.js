/**
 * Run with: npm test  (node's built-in runner, no dependencies)
 *
 * Drives clean() against a stub server whose search endpoints fail on a
 * script, the way a deployment does when one request hits a transient error.
 */

import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";

const EMPTY = { "/store/items/search": { items: [] } };

/**
 * Answer each search with the next scripted outcome for its path: a status
 * code, or "drop" to close the connection without a response. Once a path's
 * script runs out it answers 200 with an empty result.
 */
function stubDeployment(scripts) {
  const calls = {};
  const server = createServer((req, res) => {
    calls[req.url] = (calls[req.url] ?? 0) + 1;
    const outcome = (scripts[req.url] ?? [])[calls[req.url] - 1] ?? 200;
    if (outcome === "drop") {
      req.socket.destroy();
      return;
    }
    res.writeHead(outcome, { "content-type": "application/json" });
    res.end(JSON.stringify(outcome === 200 ? (EMPTY[req.url] ?? []) : {}));
  });
  return new Promise((resolve) => {
    server.listen(0, () => {
      resolve({
        baseUrl: `http://127.0.0.1:${server.address().port}`,
        calls,
        close: () => new Promise((done) => server.close(done)),
      });
    });
  });
}

/** Import clean.js fresh so it picks up the compressed retry delay. */
async function loadClean() {
  process.env.CLEAN_RETRY_DELAY_MS = "5";
  return import(`./clean.js?t=${Math.random()}`);
}

test("a search that fails once with a 500 is retried and cleanup finishes", async () => {
  const stub = await stubDeployment({ "/store/items/search": [500] });
  try {
    const { clean } = await loadClean();
    await clean(stub.baseUrl, "key");
    assert.equal(stub.calls["/store/items/search"], 2);
    assert.equal(stub.calls["/threads/search"], 1);
  } finally {
    await stub.close();
  }
});

test("a search whose connection drops is retried and cleanup finishes", async () => {
  const stub = await stubDeployment({ "/threads/search": ["drop"] });
  try {
    const { clean } = await loadClean();
    await clean(stub.baseUrl, "key");
    assert.equal(stub.calls["/threads/search"], 2);
  } finally {
    await stub.close();
  }
});

// Eight failures and then a success: a retry without a bound ends in the
// success and the rejection never comes, instead of the test hanging.
for (const [failure, outcome, error] of [
  ["a 503", 503, /503/],
  ["a dropped connection", "drop", /fetch failed/],
]) {
  test(`a search that keeps failing with ${failure} still fails cleanup`, async () => {
    const stub = await stubDeployment({
      "/assistants/search": Array(8).fill(outcome),
    });
    try {
      const { clean } = await loadClean();
      await assert.rejects(clean(stub.baseUrl, "key"), error);
      assert.ok(stub.calls["/assistants/search"] > 1, "retried before giving up");
      assert.equal(stub.calls["/threads/search"], undefined);
    } finally {
      await stub.close();
    }
  });
}

test("a 4xx is not retried", async () => {
  const stub = await stubDeployment({ "/store/items/search": [401] });
  try {
    const { clean } = await loadClean();
    await assert.rejects(clean(stub.baseUrl, "key"), /401/);
    assert.equal(stub.calls["/store/items/search"], 1);
  } finally {
    await stub.close();
  }
});
