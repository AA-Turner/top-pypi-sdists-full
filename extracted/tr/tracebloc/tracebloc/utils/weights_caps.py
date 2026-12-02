"""The platform's caps on a model's weights, in bytes.

``check-model/`` takes weights of up to :data:`SINGLE_REQUEST_CAP_BYTES` in its
own request, and up to :data:`IN_PARTS_CAP_BYTES` sent in parts
(``tracebloc.upload.weights_parts``). The converter sizes the weights it writes
to the same caps (``tracebloc.convert.package``).
"""

#: The platform's caps (``CHECK_MODEL_MAX_WEIGHTS_BYTES`` and
#: ``CHECK_MODEL_MAX_WEIGHTS_BYTES_IN_PARTS``). It publishes them in no
#: contract, so they are restated: a drift is a refusal from the platform.
GIB = 1024**3
SINGLE_REQUEST_CAP_BYTES = 2 * GIB
IN_PARTS_CAP_BYTES = 7 * GIB
