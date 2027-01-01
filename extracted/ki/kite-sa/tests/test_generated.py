"""The generated surface has to match the API's committed spec.

The hand-written client covered nine of thirty-four endpoints and nothing
failed to say so: `market.summary` raised AttributeError and the tests stayed
green, because they only tested what the client implemented. These two tests
are the ones that would have caught it.
"""

import hashlib
import json
import pathlib
import unittest

from kite_sa import Kite
from kite_sa import _generated

ROOT = pathlib.Path(__file__).resolve().parents[3]
SPEC = ROOT / "src" / "lib" / "api-v1" / "openapi.v1.json"
GENERATED = pathlib.Path(_generated.__file__)

METHODS = ("get", "post", "put", "patch", "delete")


class TestGenerated(unittest.TestCase):
    def test_matches_the_committed_spec(self) -> None:
        raw = SPEC.read_text()
        digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
        header = GENERATED.read_text().split("\n")[0]
        self.assertIn(
            f"(spec {digest})",
            header,
            "Out of date: run python packages/sdk-python/scripts/generate.py "
            "and commit kite_sa/_generated.py.",
        )

    def test_every_endpoint_is_reachable(self) -> None:
        """Walks the spec and resolves each operationId on a real client.

        A path the client cannot reach is the bug this package shipped with,
        so it is asserted directly rather than inferred from the file's hash.
        """
        client = Kite(api_key="test-key")
        spec = json.loads(SPEC.read_text())
        missing = []
        for path, item in spec["paths"].items():
            for method, op in item.items():
                if method not in METHODS:
                    continue
                target = client
                for part in op["operationId"].replace("-", "_").split("."):
                    target = getattr(target, part, None)
                    if target is None:
                        missing.append(f"{op['operationId']} ({method.upper()} {path})")
                        break
                else:
                    self.assertTrue(callable(target), f"{op['operationId']} is not callable")
        self.assertEqual(missing, [], f"unreachable from the client: {missing}")


if __name__ == "__main__":
    unittest.main()
