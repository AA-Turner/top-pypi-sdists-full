"""List shipped calibration stores and summarize their contents on CPU."""

import json

from tkv import calibrations
from tkv.bundle import schema


def main() -> None:
    print(f"shipped stores (schema v{schema.SCHEMA_VERSION}): {', '.join(calibrations.names())}")

    path = calibrations.path("qwen3.5-0.8b")
    print(f"\nTKV_CALIBRATION_FILE={path}")

    store = json.loads(path.read_text())
    model = store["model"]
    print(
        f"model:   {model['path']} (head_dim {model['head_dim']}, {model['num_kv_heads']} KV heads)"
    )
    print(f"bases:   {', '.join(sorted(store['bases']))}")
    print(f"entries: {', '.join(sorted(store['calibrations']))}")
    print(f"problems found by the loader's own checks: {len(schema.store_problems(store))}")


if __name__ == "__main__":
    main()
