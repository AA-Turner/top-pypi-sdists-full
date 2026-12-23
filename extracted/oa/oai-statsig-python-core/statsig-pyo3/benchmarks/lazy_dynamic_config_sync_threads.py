"""Compare eager-config throughput with lazy DC loading enabled/disabled.

Run against a freshly built python-release wheel. Network setup is outside the
measurement; four readers share an SDK and each reuse their own user. No
throughput threshold runs in CI.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import statistics
import threading
import time

from statsig_python_core import DynamicConfigEvaluationOptions, Statsig, StatsigOptions, StatsigUser

SPEC = json.dumps({
    "dynamic_configs": {"eager": {
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": True,
        "salt": "salt", "idType": "userID", "version": 1, "loadMode": "eager",
        "defaultValue": {"answer": 42}, "rules": [],
    }},
    "feature_gates": {}, "layer_configs": {}, "condition_map": {},
    "experiment_to_layer": {}, "time": 1, "has_updates": True,
}).encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(SPEC)))
        self.end_headers()
        self.wfile.write(SPEC)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = b"{}" if self.path == "/ids" else b'{"success":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def sample(sdk, threads, reads):
    barrier = threading.Barrier(threads + 1)
    options = DynamicConfigEvaluationOptions(disable_exposure_logging=True)

    def read(index):
        try:
            user = StatsigUser(f"reader-{index}")
            assert sdk.get_dynamic_config(user, "eager", options).value == {"answer": 42}
        except BaseException:
            barrier.abort()
            raise
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            return
        for _ in range(reads):
            sdk.get_dynamic_config(user, "eager", options)

    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [pool.submit(read, index) for index in range(threads)]
        started = time.perf_counter()
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            # Collect the futures to propagate the original warmup error.
            pass
        for future in futures:
            future.result()
        return threads * reads / (time.perf_counter() - started)


def benchmark(args):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    clients = {}
    try:
        for enabled in [False, True]:
            clients[enabled] = Statsig("secret-eager-throughput", StatsigOptions(
                specs_url=f"http://127.0.0.1:{server.server_port}/specs",
                id_lists_url=f"http://127.0.0.1:{server.server_port}/ids",
                log_event_url=f"http://127.0.0.1:{server.server_port}/events",
                enable_lazy_load_dc_to_lazy_load=enabled,
                disable_all_logging=True, disable_country_lookup=True,
                disable_disk_access=True, disable_remote_telemetry=True,
            ))
            assert clients[enabled].initialize().wait(10)
        results = {False: [], True: []}
        for _ in range(args.samples):
            for enabled, sdk in clients.items():
                results[enabled].append(sample(sdk, args.threads, args.reads))
        print(json.dumps({
            "threads": args.threads, "reads_per_thread": args.reads,
            "samples_reads_per_second": results,
            "median_reads_per_second": {enabled: statistics.median(values) for enabled, values in results.items()},
        }, indent=2))
    finally:
        for sdk in clients.values():
            sdk.shutdown().wait(10)
        server.shutdown()
        worker.join()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--reads", type=int, default=50_000)
    parser.add_argument("--samples", type=int, default=3)
    benchmark(parser.parse_args())
