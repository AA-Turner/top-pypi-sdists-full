"""Run a sandbox job with ``python -m lazaret_ml.worker JOB``."""

import sys

from lazaret_ml.worker.main import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
