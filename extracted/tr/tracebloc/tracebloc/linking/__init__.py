"""Linking a model to a dataset, the SDK half (RFC-0348 C.1).

One home for what ``User.link_model_dataset`` and ``User.upload_model`` hand
off: ``response`` (the check-model answer mapped to errors, the mismatch
diagnostics and the success state), ``answer`` (reading the link answer's
compared keys), ``regeneration`` (a converted package rebuilt for the linked
dataset), ``stored`` (linking a model the backend already stores) and
``conversion`` (``upload_model``'s front door through the converter).

The package imports nothing at load, so importing one submodule never pulls
in the others.
"""
