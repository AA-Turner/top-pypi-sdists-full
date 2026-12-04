from typing import Any

import requests

from adp_operator.management.commands.common import load_licence_data, load_token_from_file


def logs_operator() -> dict[str, Any]:
    licence_data = load_licence_data()
    response = requests.get(
        f"{licence_data['user_data']['service_url']}api/v2/tail_docker_console?name=dataflow-system",
        headers={"Authorization": f"Bearer {load_token_from_file()}"},
        stream=True,
    )
    response.raise_for_status()
    for chunk in response.iter_lines():
        if chunk:
            print(chunk.decode("utf-8"))
    return {"success": True}
