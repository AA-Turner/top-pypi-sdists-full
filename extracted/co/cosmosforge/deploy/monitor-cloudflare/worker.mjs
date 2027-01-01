const allowed = new Set([
  "/", "/assets/styles.css", "/assets/dashboard.js", "/assets/trials.js",
  "/api/snapshot", "/api/trends", "/api/run-jobs", "/api/trials",
]);
const cache = new Map();
const inflight = new Map();
const cacheLimitBytes = 2 * 1024 * 1024;
let cacheBytes = 0;

function privateHeaders() {
  return {
    "Cache-Control": "private, no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
  };
}

function cachePolicy(path, search) {
  if (path === "/") return {seconds: 300, browser: "private, max-age=300"};
  if (path.startsWith("/assets/")) {
    return {seconds: 86400, browser: "private, max-age=31536000, immutable"};
  }
  if (path === "/api/snapshot" && !search) return {seconds: 8, browser: "private, max-age=8"};
  if (path === "/api/trends") return {seconds: 60, browser: "private, max-age=60"};
  return null;
}

async function cacheKey(url, authorization) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(authorization));
  const identity = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
  return `${identity}:${url.pathname}${url.search}`;
}

function responseFrom(entry, policy, request) {
  const headers = new Headers(entry.headers);
  headers.set("Cache-Control", entry.status === 200 ? policy.browser : "private, no-store");
  headers.set("Referrer-Policy", "no-referrer");
  headers.set("X-Content-Type-Options", "nosniff");
  if (request.headers.get("If-None-Match") === headers.get("ETag") && headers.has("ETag")) {
    return new Response(null, {status: 304, headers});
  }
  return new Response(entry.status === 304 ? null : entry.body.slice(), {status: entry.status, headers});
}

function cachedResponse(key, policy, request) {
  const entry = cache.get(key);
  if (!entry) return null;
  if (entry.expires <= Date.now()) {
    cache.delete(key);
    cacheBytes -= entry.body.byteLength;
    return null;
  }
  cache.delete(key);
  cache.set(key, entry);
  return responseFrom(entry, policy, request);
}

function remember(key, policy, status, responseHeaders, body) {
  if (status !== 200 || body.byteLength > 1024 * 1024) return;
  const headers = {};
  const sourceHeaders = new Headers(responseHeaders);
  for (const name of ["Content-Type", "Content-Security-Policy", "ETag", "WWW-Authenticate"]) {
    const value = sourceHeaders.get(name);
    if (value) headers[name] = value;
  }
  const previous = cache.get(key);
  if (previous) cacheBytes -= previous.body.byteLength;
  cache.set(key, {
    status,
    headers,
    body,
    expires: Date.now() + policy.seconds * 1000,
  });
  cacheBytes += body.byteLength;
  while (cacheBytes > cacheLimitBytes || cache.size > 32) {
    const oldestKey = cache.keys().next().value;
    cacheBytes -= cache.get(oldestKey).body.byteLength;
    cache.delete(oldestKey);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!allowed.has(url.pathname) || !["GET", "HEAD"].includes(request.method)) {
      return new Response("Not found", {status: 404, headers: privateHeaders()});
    }
    const authorization = request.headers.get("Authorization");
    if (!authorization) {
      return new Response("Monitor credentials required", {status: 401, headers: {
        ...privateHeaders(), "WWW-Authenticate": 'Basic realm="CosmosForge Monitor"',
      }});
    }
    const origin = new URL(env.MONITOR_ORIGIN);
    if (origin.protocol !== "https:" || !origin.hostname.endsWith(".trycloudflare.com")) {
      return new Response("Monitor origin unavailable", {status: 503, headers: privateHeaders()});
    }
    origin.pathname = url.pathname;
    origin.search = url.search;

    const headers = new Headers({Authorization: authorization});
    if (url.pathname === "/api/trials") {
      const token = request.headers.get("X-Token");
      if (token) headers.set("X-Token", token);
    }
    const etag = request.headers.get("If-None-Match");
    if (etag) headers.set("If-None-Match", etag);
    const policy = request.method === "GET" ? cachePolicy(url.pathname, url.search) : null;
    const refreshNow = /(?:^|,)\s*no-cache\s*(?:,|$)/i.test(request.headers.get("Cache-Control") ?? "")
      || request.headers.get("Pragma")?.toLowerCase() === "no-cache";
    let key;
    if (policy) {
      key = await cacheKey(url, authorization);
      if (!refreshNow) {
        const cached = cachedResponse(key, policy, request);
        if (cached) return cached;
        const pending = inflight.get(key);
        if (pending) return responseFrom(await pending, policy, request);
      }
    }

    const load = async () => {
      const result = await fetch(origin, {method: request.method, headers, redirect: "manual",
        cache: "no-store", signal: AbortSignal.timeout(15000)});
      if (![200, 304, 401, 403, 404, 422, 503].includes(result.status)) {
        return {status: 502, headers: {}, body: new Uint8Array()};
      }
      const responseHeaders = {};
      for (const name of ["Content-Type", "Content-Security-Policy", "X-Content-Type-Options", "WWW-Authenticate", "ETag"]) {
        const value = result.headers.get(name);
        if (value) responseHeaders[name] = value;
      }
      const body = result.status === 304 ? null : new Uint8Array(await result.arrayBuffer());
      const response = {status: result.status, headers: responseHeaders, body};
      if (policy && result.status === 200) remember(key, policy, response.status, response.headers, body);
      return response;
    };

    try {
      if (policy) {
        const pending = load();
        inflight.set(key, pending);
        try {
          return responseFrom(await pending, policy, request);
        } finally {
          if (inflight.get(key) === pending) inflight.delete(key);
        }
      }
      const result = await load();
      return new Response(result.status === 304 ? null : result.body, {status: result.status, headers: {
        ...privateHeaders(), ...result.headers,
      }});
    } catch {
      return new Response("Monitor origin unavailable", {status: 502, headers: privateHeaders()});
    }
  },
};
