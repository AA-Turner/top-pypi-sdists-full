from uncountable.core.environment import get_http_server_port

bind = f"0.0.0.0:{get_http_server_port()}"
workers = 1
timeout = 0
limit_request_line = 0
limit_request_field_size = 32768
accesslog = "-"
access_log_format = (
    '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" '
    "request_duration_seconds=%(L)s"
)
control_socket_disable = True
