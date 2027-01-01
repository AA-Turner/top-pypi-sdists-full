import asyncio
import time
import traceback
from pathlib import Path
from typing import Optional

from rich.console import Console
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from worker_automate_hub.api.anp_posto_service import (
    enviar_csv_verificar_novos_postos,
)
from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum,
    RpaRetornoProcessoDTO,
    RpaTagDTO,
    RpaTagEnum,
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import (
    RpaProcessoEntradaDTO,
)

console = Console()

URL_PAGINA_PADRAO = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
    "dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos"
)
URL_CSV_PADRAO = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/"
    "arquivos-dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos/"
    "dados-cadastrais-revendedores-varejistas-combustiveis-automoveis.csv"
)
XPATH_LINK_CSV = (
    "//a[contains(@href, 'dados-cadastrais-revendedores-varejistas') "
    "and contains(@href, '.csv')]"
)
PASTA_DOWNLOAD = Path.home() / "Downloads" / "verificar_novos_postos_anp"
TEMPORARIOS = {".crdownload", ".tmp", ".part"}


def retorno_erro(mensagem: str) -> RpaRetornoProcessoDTO:
    console.print(f"[ERRO] {mensagem}", style="bold red")
    return RpaRetornoProcessoDTO(
        sucesso=False,
        retorno=mensagem,
        status=RpaHistoricoStatusEnum.Falha,
        tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)],
    )


def abrir_chrome(pasta: Path) -> webdriver.Chrome:
    pasta.mkdir(parents=True, exist_ok=True)
    options = webdriver.ChromeOptions()
    options.add_argument("--lang=pt-BR")
    options.add_argument("--log-level=3")
    options.add_argument("--start-maximized")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option(
        "prefs",
        {
            "download.default_directory": str(pasta.resolve()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        },
    )
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )


def arquivos(pasta: Path) -> set[Path]:
    return {p for p in pasta.iterdir() if p.is_file()}


async def aguardar_csv(pasta: Path, antes: set[Path], timeout: int = 300) -> Path:
    """Espera um CSV novo, não vazio e com tamanho estável."""
    limite = time.monotonic() + timeout
    anterior: dict[Path, tuple[int, int]] = {}
    while time.monotonic() < limite:
        novos = arquivos(pasta) - antes
        if not any(p.suffix.lower() in TEMPORARIOS for p in novos):
            for csv in (p for p in novos if p.suffix.lower() == ".csv"):
                stat = csv.stat()
                assinatura = (stat.st_size, stat.st_mtime_ns)
                if stat.st_size > 0 and anterior.get(csv) == assinatura:
                    return csv
                anterior[csv] = assinatura
        await asyncio.sleep(1)
    raise TimeoutException(f"CSV da ANP não baixado em {timeout}s ({pasta})")


async def baixar_csv(url_pagina: str) -> Path:
    # limpa CSVs antigos de execuções anteriores
    PASTA_DOWNLOAD.mkdir(parents=True, exist_ok=True)
    for antigo in PASTA_DOWNLOAD.glob("*.csv"):
        antigo.unlink(missing_ok=True)

    driver: Optional[webdriver.Chrome] = None
    try:
        driver = abrir_chrome(PASTA_DOWNLOAD)
        antes = arquivos(PASTA_DOWNLOAD)

        console.print(f"[ANP] Abrindo {url_pagina}")
        driver.get(url_pagina)
        try:
            link = WebDriverWait(driver, 60).until(
                EC.presence_of_element_located((By.XPATH, XPATH_LINK_CSV))
            )
            href = link.get_attribute("href")
            console.print(f"[ANP] Link do CSV: {href}")
            driver.get(href)
        except TimeoutException:
            console.print("[ANP] Link não localizado na página, usando URL padrão")
            driver.get(URL_CSV_PADRAO)

        caminho = await aguardar_csv(PASTA_DOWNLOAD, antes)
        console.print(f"[ANP] CSV baixado: {caminho} ({caminho.stat().st_size} bytes)")
        return caminho
    finally:
        if driver:
            driver.quit()


async def verificar_novos_postos_anp(
    task: RpaProcessoEntradaDTO,
) -> RpaRetornoProcessoDTO:
    console.print("[MAIN] Iniciando verificação de novos postos ANP.")
    config = task.configEntrada or {}
    caminho: Optional[Path] = None
    try:
        caminho = await baixar_csv(config.get("url_pagina") or URL_PAGINA_PADRAO)

        conteudo = caminho.read_bytes()
        primeira_linha = conteudo.split(b"\n", 1)[0].upper()
        if b"CNPJ" not in primeira_linha:
            return retorno_erro(
                "Arquivo baixado não parece o CSV de revendedores (sem coluna CNPJ)"
            )

        resultado = await enviar_csv_verificar_novos_postos(
            conteudo,
            caminho.name,
            dias_publicacao=(
                int(config["diasPublicacao"])
                if str(config.get("diasPublicacao", "")).isdigit()
                else None
            ),
        )

        mensagem = (
            f"{resultado.get('totalArquivo')} postos no arquivo, "
            f"{resultado.get('publicadosNoPeriodo')} publicados nos últimos "
            f"{resultado.get('diasPublicacao')} dias, "
            f"{resultado.get('jaConsultados')} já consultados, "
            f"{resultado.get('jaEmFila')} já na fila, "
            f"{resultado.get('filasCriadas')} consultas enfileiradas"
        )
        console.print(f"[SUCESSO] {mensagem}", style="bold green")
        return RpaRetornoProcessoDTO(
            sucesso=True,
            retorno=mensagem,
            status=RpaHistoricoStatusEnum.Sucesso,
        )

    except Exception as e:
        console.print(traceback.format_exc())
        return retorno_erro(f"Erro ao verificar novos postos ANP: {e}")

    finally:
        if caminho and caminho.exists():
            try:
                caminho.unlink()
            except Exception as e:
                console.print(f"[ANP] Não foi possível remover {caminho}: {e}")
        console.print("[MAIN] Fim do processo.")
