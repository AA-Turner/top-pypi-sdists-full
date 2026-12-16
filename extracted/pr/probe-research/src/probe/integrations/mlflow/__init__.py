"""RETIRED 2026-12-15 (DESIGN.md "Retired"): `probe.integrations.mlflow.autolog()` returns False and changes nothing; the
code is parked. It was a one-customer pilot that mirrored MLflow logging into Probe. Nothing under `probe` imports this
module, so `import probe` never loads mlflow."""

from probe.integrations.mlflow.mlflow import MIRRORED_METHODS, SWITCH_ENV, autolog, log_checkpoint, stop_autolog

__all__ = ["MIRRORED_METHODS", "SWITCH_ENV", "autolog", "log_checkpoint", "stop_autolog"]
