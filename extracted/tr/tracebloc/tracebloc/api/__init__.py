"""Reading the platform's HTTP answers (RFC-0348 C.3).

``responses`` holds the error-message extraction and the load-failed check
that ``client``, ``fetch``, ``inference``, ``User`` and the upload and link
flows share. It replaced the root module ``tracebloc._http_utils``, which
RFC-0348 E.4 removed.
"""
