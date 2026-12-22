# This file is auto-generated. Do not edit it manually.

from .score_routes import ROUTES


class ScoreAdapter(object):
    def _execute_route(self, operation_name, request):
        route = ROUTES[operation_name]
        path = route["path"]
        query_params = {}
        body_params = {}
        known_params = set()

        for wire_name, definition in route["parameters"].items():
            api_name = definition.get("apiName") or wire_name
            known_params.add(api_name)
            known_params.add(wire_name)
            if api_name in request:
                value = request[api_name]
            elif wire_name in request:
                value = request[wire_name]
            else:
                continue

            if definition["in"] == "path":
                path = path.replace("{" + wire_name + "}", str(value))
            elif definition["in"] == "body":
                body_params[wire_name] = value
            else:
                query_params[wire_name] = value

        for name, value in request.items():
            if name not in known_params:
                query_params[name] = value

        http_method = getattr(self, route["method"].lower())
        previous_auth_method = getattr(self, "auth_method", None)
        self.auth_method = route.get("auth") or previous_auth_method

        try:
            if body_params and route.get("contentType") == "application/json":
                return http_method(path, json_fields=body_params, **query_params)
            request_params = dict(query_params)
            request_params.update(body_params)
            return http_method(path, **request_params)
        finally:
            self.auth_method = previous_auth_method


    def email_intelligence(self, email_address, account_lifecycle_event, **params):
        if email_address is None or email_address == "":
            raise ValueError("email_address cannot be null or empty")

        if account_lifecycle_event is None or account_lifecycle_event == "":
            raise ValueError("account_lifecycle_event cannot be null or empty")
        request = dict(params)
        request["email_address"] = email_address
        request["account_lifecycle_event"] = account_lifecycle_event
        return self._execute_route("submitEmailAddressForEmailIntelligence", request)
