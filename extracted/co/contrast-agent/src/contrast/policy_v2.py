# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from typing import NotRequired

# Unfortunately, TypedDicts do not currently support arbitrary extra keys in addition to
# required keys, so we cannot use one here.
EventDict = dict
"""
Part of a v2 policy definition that contains any metadata required to build event
handler functions. At minimum, has an event `name` key.
"""


class PolicyDefinition(TypedDict):
    """
    v2 policy definition for a group of functions that share an event type. Used for
    literal contrast-defined policy.

    Try to keep this easily JSON-serializable in case we want to support receiving
    policy definitions from external sources in the future.
    """

    module: str
    method_names: list[str]
    event: EventDict

    # Optional distribution package that the module is part of.
    # Used for version resolution.
    dist_package: NotRequired[str]  # noqa: UP045 # remove noqa in python 3.11


def definitions() -> list[PolicyDefinition]:
    """
    Returns a list of all v2 policy definitions.
    """
    return (
        cmd_exec
        + file_open
        + file_delete
        + file_move
        + file_permissions
        + nosql
        + network
        + scripting
        + authn
        + authz
        + outbound_request
        + ai_usage
        + graphql_request
    )


cmd_exec: list[PolicyDefinition] = [
    {
        "module": "os",
        "method_names": ["system"],
        "event": {
            "name": "cmd-exec",
            "cmd": "command",
        },
    },
    {
        "module": "subprocess",
        "method_names": ["Popen.__init__"],
        "event": {
            "name": "cmd-exec",
            "cmd": "executable",
            "args": "args",
            "shell": "shell",
        },
    },
    {
        "module": "os",
        "method_names": ["spawnv", "spawnvp", "spawnve", "spawnvpe"],
        "event": {
            "name": "cmd-exec",
            "args": "args",
            # There could be an argument that we should include "file" as the "cmd".
            # This will often be the same as args[0] though, and we don't want the command
            # string to stutter. Using just "args" is likely to be closer to the user's
            # intent.
        },
    },
]

file_open: list[PolicyDefinition] = [
    {
        "module": "builtins",
        "method_names": ["open"],
        "event": {
            "name": "file-open",
            "file": "file",
            "flags": "mode",
        },
    },
    {
        "module": "os",
        "method_names": ["open"],
        "event": {
            "name": "file-open",
            "file": "path",
            "flags": "flags",
        },
    },
    {
        "module": "dbm.dumb",
        "method_names": ["open"],
        "event": {
            "name": "file-open",
            "file": "file",
            "flags": "flag",
            "dbm": True,
        },
    },
    {
        "module": "dbm.gnu",
        "method_names": ["open"],
        "event": {
            "name": "file-open",
            "file": "filename",
            "flags": "flags",
            "dbm": True,
        },
    },
    {
        "module": "dbm.ndbm",
        "method_names": ["open"],
        "event": {
            "name": "file-open",
            "file": "filename",
            "flags": "flags",
            "dbm": True,
        },
    },
]

file_delete: list[PolicyDefinition] = [
    {
        "module": "os",
        "method_names": ["remove", "unlink", "rmdir", "removedirs"],
        "event": {"name": "file-delete"},
    },
    {
        "module": "shutil",
        "method_names": ["rmtree"],
        "event": {"name": "file-delete"},
    },
]

file_move: list[PolicyDefinition] = [
    {
        "module": "os",
        "method_names": ["rename", "replace", "renames"],
        "event": {"name": "file-move"},
    },
    {
        "module": "shutil",
        "method_names": ["move"],
        "event": {"name": "file-move"},
    },
]

file_permissions: list[PolicyDefinition] = [
    {
        "module": "os",
        "method_names": ["chmod", "chown", "lchown"],
        "event": {"name": "file-permissions"},
    },
    {
        "module": "shutil",
        "method_names": ["chown"],
        "event": {"name": "file-permissions"},
    },
]

nosql: list[PolicyDefinition] = [
    {
        "module": "pymongo.collection",
        "method_names": [
            "Collection.find",
            "Collection.insert_one",
            "Collection.insert_many",
            "Collection._delete_retryable",
            "Collection._update_retryable",
        ],
        "event": {"name": "nosql"},
    },
]

network: list[PolicyDefinition] = [
    {
        "module": "socket",
        "method_names": ["socket.connect", "socket.connect_ex"],
        "event": {
            "name": "socket",
            "stream": "network-connect",
            "dgram": "network-udp",
        },
    },
    {
        "module": "socket",
        "method_names": ["socket.listen"],
        "event": {"name": "socket", "stream": "network-listen"},
    },
    {
        "module": "socket",
        # Sending or receiving UDP datagrams requires the socket to be bound, either
        # explicitly with bind, or implicitly by connect (above), sendto or sendmsg. We
        # report those calls rather than instrumenting every send and recv, which are
        # hot paths for TCP sockets too.
        "method_names": ["socket.bind", "socket.sendto", "socket.sendmsg"],
        "event": {"name": "socket", "dgram": "network-udp"},
    },
]

scripting: list[PolicyDefinition] = [
    {
        "module": "builtins",
        "method_names": ["exec", "eval"],
        "event": {"name": "scripting"},
    },
]

authn: list[PolicyDefinition] = [
    {
        "module": "django.contrib.auth",
        "method_names": ["authenticate", "aauthenticate"],
        "event": {
            "name": "django-authn",
            "mechanisms": ["token", "password"],
        },
    },
    {
        "module": "django.contrib.auth",
        "method_names": ["get_user", "aget_user"],
        "event": {
            "name": "django-session-authn",
            "mechanism": "token",
        },
    },
    {
        "module": "starlette.middleware.authentication",
        "method_names": ["AuthenticationMiddleware.__call__"],
        "event": {
            "name": "starlette-authn",
        },
    },
]

authz: list[PolicyDefinition] = [
    {
        "module": "django.contrib.auth.models",
        "method_names": [
            "PermissionsMixin.has_perm",
            "PermissionsMixin.ahas_perm",
            "AnonymousUser.has_perm",
            "AnonymousUser.ahas_perm",
        ],
        "event": {
            "name": "authz",
            "dac_perm": "perm",
        },
    },
    {
        "module": "django.contrib.auth.models",
        "method_names": [
            "PermissionsMixin.has_module_perms",
            "PermissionsMixin.ahas_module_perms",
        ],
        "event": {
            "name": "authz",
            "dac_perm": "app_label",
        },
    },
    {
        "module": "django.contrib.auth.models",
        "method_names": [
            "AnonymousUser.has_module_perms",
            "AnonymousUser.ahas_module_perms",
        ],
        "event": {
            "name": "authz",
            "dac_perm": "module",
        },
    },
    {
        "module": "django.contrib.auth.models",
        "method_names": ["UserManager.with_perm"],
        "event": {
            "name": "authz",
            "dac_perm": "perm",
        },
    },
    {
        "module": "starlette.authentication",
        "method_names": ["has_required_scope"],
        "event": {
            "name": "authz",
            "dac_perms": "scopes",
        },
    },
]

outbound_request: list[PolicyDefinition] = [
    {
        "module": "urllib.request",
        "method_names": ["urlopen"],
        "event": {
            "name": "outbound-request",
            "url": "url",
        },
    },
    {
        "module": "http.client",
        "method_names": ["HTTPConnection.putrequest"],
        "event": {
            "name": "outbound-request-http.client",  # special case for http.client
        },
    },
    {
        "module": "httpx._client",
        "method_names": ["BaseClient.build_request"],
        "event": {
            "name": "outbound-request",
            "url": "url",  # str | httpx.URL
        },
    },
    {
        "module": "httpx2._client",
        "method_names": ["BaseClient.build_request"],
        "event": {
            "name": "outbound-request",
            "url": "url",  # str | httpx2.URL
        },
    },
    {
        "module": "aiohttp",
        "method_names": ["ClientSession._request"],
        "event": {
            "name": "outbound-request",
            "url": "str_or_url",  # str | yarl.URL
        },
    },
    {
        "module": "requests.sessions",
        "method_names": [
            "Session.request",
        ],
        "event": {
            "name": "outbound-request",
            "url": "url",
        },
    },
]


ai_usage: list[PolicyDefinition] = (
    [
        {
            "module": module,
            "method_names": (
                sync_methods + [f"Async{method_name}" for method_name in sync_methods]
            ),
            "event": {
                "name": "ai-usage-stainless",
                "client_type_to_api_provider": {
                    "anthropic.Anthropic": "anthropic",
                    "anthropic.AsyncAnthropic": "anthropic",
                    "anthropic.lib.bedrock._client.AnthropicBedrock": "bedrock",
                    "anthropic.lib.bedrock._client.AsyncAnthropicBedrock": "bedrock",
                    "anthropic.lib.vertex._client.AnthropicVertex": "gemini",
                    "anthropic.lib.vertex._client.AsyncAnthropicVertex": "gemini",
                    "openai.OpenAI": "openai",
                    "openai.AsyncOpenAI": "openai",
                },
            },
        }
        for module, sync_methods in [
            ("anthropic.resources.completions", ["Completions.create"]),
            (
                "anthropic.resources.messages.batches",
                ["Batches.create"],
            ),
            (
                "anthropic.resources.messages.messages",
                ["Messages.create", "Messages.stream"],
            ),
            ("openai.resources.audio.speech", ["Speech.create"]),
            ("openai.resources.audio.transcriptions", ["Transcriptions.create"]),
            ("openai.resources.audio.translations", ["Translations.create"]),
            (
                "openai.resources.chat.completions.completions",
                ["Completions.create", "Completions.list", "Completions.stream"],
            ),
            ("openai.resource.batches", ["Batches.create"]),
            ("openai.resources.completions", ["Completions.create"]),
            ("openai.resources.embeddings", ["Embeddings.create"]),
            ("openai.resources.fine_tuning.jobs.jobs", ["Jobs.create"]),
            (
                "openai.resources.images",
                ["Images.create_variation", "Images.edit", "Images.generate"],
            ),
            ("openai.resources.moderations", ["Moderations.create"]),
            ("openai.resources.realtime.calls", ["Calls.accept"]),
            (
                "openai.resources.realtime.realtime",
                ["Realtime.connect", "ConnectionManager.connect"],
            ),
            ("openai.resources.videos", ["Videos.create", "Videos.create_and_poll"]),
        ]
    ]
    + [
        {
            "module": "botocore.client",
            "method_names": ["BaseClient._make_api_call"],
            "event": {"name": "aws-api-call"},
        }
    ]
    + [
        {
            "module": module,
            "method_names": (
                sync_methods + [f"Async{method_name}" for method_name in sync_methods]
            ),
            "event": {"name": "ai-usage-google-genai"},
            "dist_package": "google-genai",
        }
        for module, sync_methods in [
            (
                "google.genai.models",
                [
                    "Models.generate_content",
                    "Models.generate_content_stream",
                    "Models.generate_videos",
                    "Models.generate_images",
                    "Models.edit_image",
                    "Models.upscale_image",
                    "Models.segment_image",
                    "Models.recontext_image",
                ],
            ),
            ("google.genai.chats", ["Chats.create"]),
            ("google.genai.batches", ["Batches.create"]),
            (
                "google.genai._interactions.resources.interactions",
                ["InteractionsResource.create"],
            ),
            (
                "google.genai._gaos.google_genai",
                ["GeminiNextGenInteractions.create", "GeminiNextGenDecisions.create"],
            ),
        ]
    ]
)

graphql_request: list[PolicyDefinition] = [
    {
        "module": "ariadne.graphql",
        "method_names": ["parse_query"],
        "event": {
            "name": "graphql-request",
        },
    }
]
