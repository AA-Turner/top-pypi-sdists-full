import aiohttp
from rich.console import Console

from worker_automate_hub.config.settings import load_env_config
from worker_automate_hub.utils.logger import logger

console = Console()


async def enviar_csv_verificar_novos_postos(
    file: bytes, filename: str, dias_publicacao: int | None = None
) -> dict:
    """
    Envia o CSV de revendedores da ANP para a Automate Hub.

    A Hub decide quais CNPJs são novos (pelo histórico do CONSULTA_ANP_NEXTA)
    e enfileira uma consulta por CNPJ. Retorna o resumo da verificação.
    """
    env_config, _ = load_env_config()

    body = aiohttp.FormData()
    body.add_field("file", file, filename=filename, content_type="text/csv")
    if dias_publicacao:
        body.add_field("diasPublicacao", str(dias_publicacao))

    headers_basic = {"Authorization": f"Basic {env_config['API_AUTHORIZATION']}"}
    url = f"{env_config['API_BASE_URL']}/anp-posto/nexta/verificar"

    async with aiohttp.ClientSession(
        connector=aiohttp.TCPConnector(ssl=False),
        timeout=aiohttp.ClientTimeout(total=600),
    ) as session:
        async with session.post(url, data=body, headers=headers_basic) as response:
            texto = await response.text()
            if response.status != 200:
                msg = f"Erro ao enviar CSV para a Automate Hub: {response.status} - {texto}"
                logger.error(msg)
                raise RuntimeError(msg)
            resultado = await response.json(content_type=None)
            logger.info(f"Resposta verificar novos postos ANP: {resultado}")
            return resultado
