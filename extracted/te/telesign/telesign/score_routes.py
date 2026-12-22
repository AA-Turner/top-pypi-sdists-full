# This file is auto-generated. Do not edit it manually.

ROUTES = {
    "submitEmailAddressForEmailIntelligence": {
        "method": "POST",
        "path": "/intelligence/email",
        "auth": "",
        "contentType": "application/x-www-form-urlencoded",
        "parameters": {
            "email_address": {
                "apiName": "email_address",
                "in": "form",
                "required": True
            },
            "account_lifecycle_event": {
                "apiName": "account_lifecycle_event",
                "in": "form",
                "required": True
            },
            "account_id": {
                "apiName": "account_id",
                "in": "form",
                "required": False
            },
            "phone_number": {
                "apiName": "phone_number",
                "in": "form",
                "required": False
            },
            "device_id": {
                "apiName": "device_id",
                "in": "form",
                "required": False
            },
            "external_id": {
                "apiName": "external_id",
                "in": "form",
                "required": False
            },
            "originating_ip": {
                "apiName": "originating_ip",
                "in": "form",
                "required": False
            },
        }
    },
}
