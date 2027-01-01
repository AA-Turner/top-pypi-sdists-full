"""Argenta - Consulta IE em Lotes.

A lista vem da tela do MFE (CPF/CNPJ, estado e IE atual). Para cada linha o robô chama
GET /consulta-cadastral/inscricao-estadual/:uf/:documento na Hub, que consulta a SEFAZ e
só devolve IE ativa. No fim gera um Excel e anexa ao histórico.

- Uma consulta por vez em cada servidor da SEFAZ (RS, SC e outros 15 estados são o SVRS); servidores
  diferentes rodam em paralelo. A pausa entre consultas quem controla é a Hub (PR: 10 s).
- Cada resposta é gravada num arquivo na VM. Se a execução cair, a próxima com a mesma
  lista continua de onde parou e tenta de novo o que falhou por SEFAZ fora ou bloqueio.
  Com a lista concluída e anexada, o arquivo de progresso é apagado.
- Pode levar mais de um dia: bloqueio por consumo indevido espera e tenta de novo.
"""

import asyncio
import json
import time
from datetime import datetime
from io import BytesIO
from pathlib import Path

import aiohttp
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from rich.console import Console

from worker_automate_hub.config.settings import load_env_config
from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum,
    RpaRetornoProcessoDTO,
    RpaTagDTO,
    RpaTagEnum,
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import RpaProcessoEntradaDTO

console = Console()

ENDPOINT_CONSULTA = "/consulta-cadastral/inscricao-estadual"
ENDPOINT_ARQUIVO = "/arquivo/send-file"
PASTA_PROGRESSO = Path.home() / "consulta_ie_lote"

# A Hub enfileira por servidor da SEFAZ; estes estados caem todos no SVRS.
UFS_SVRS = {"AC", "AL", "AP", "CE", "DF", "ES", "PA", "PB", "PI", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "TO"}

TIMEOUT_CONSULTA = 300  # a Hub pode estar esperando a vez da UF
ESPERAS_FALHA = [30, 60, 120, 300, 600]  # SEFAZ ou Hub fora: tenta de novo e depois MANUAL
ESPERA_BLOQUEIO = 60 * 60  # SEFAZ bloqueou por consumo: tenta de hora em hora
LIMITE_BLOQUEIO = 48 * 60 * 60

OK = "OK"
AJUSTAR = "AJUSTAR"
MANUAL = "MANUAL"
# Colunas na ordem em que a tela recebe; as do resultado vão no final.
COLUNAS = ["CPF/CNPJ", "IE atual", "Estado", "IE consultada", "Status", "Motivo"]


class ErroConfiguracao(RuntimeError):
    """Hub recusou o acesso ou a rota não existe: não adianta seguir."""


def somente_digitos_sem_zero(valor: str) -> str:
    return "".join(c for c in str(valor or "") if c.isdigit()).lstrip("0")


def sap_isento(ie_atual: str) -> bool:
    """Em branco e ISENTO valem o mesmo: o SAP não tem IE."""
    return str(ie_atual or "").strip().upper() in ("", "ISENTO")


def interpretar(item: dict, retorno: dict) -> dict:
    """Resposta 200 da Hub -> linha do Excel.

    OK: o SAP já está certo. AJUSTAR: consultou e o SAP precisa mudar para a IE consultada.
    MANUAL: não dá para decidir sozinho.
    """
    resultado = retorno.get("resultado")
    atual = item["ieAtual"]
    if resultado == "ATIVA":
        ie = str(retorno.get("inscricaoEstadual") or "")
        if sap_isento(atual):
            motivo = "SAP sem IE, SEFAZ com IE ativa"
        elif somente_digitos_sem_zero(atual) != somente_digitos_sem_zero(ie):
            motivo = "IE do SAP diferente da ativa na SEFAZ"
        else:
            return {**item, "ieConsultada": ie, "status": OK, "motivo": "IE igual à ativa na SEFAZ"}
        return {**item, "ieConsultada": ie, "status": AJUSTAR, "motivo": motivo}
    if resultado == "SEM_IE_ATIVA":
        if sap_isento(atual):
            return {**item, "ieConsultada": "ISENTO", "status": OK, "motivo": "SEFAZ sem IE ativa"}
        motivo = "SAP com IE, SEFAZ sem IE ativa"
        return {**item, "ieConsultada": "ISENTO", "status": AJUSTAR, "motivo": motivo}
    if resultado == "MULTIPLAS_ATIVAS":
        ativas = [i.get("inscricaoEstadual") for i in retorno.get("inscricoes") or [] if i.get("ativa")]
        # A do SAP é uma das ativas: está válida, não precisa mexer.
        if not sap_isento(atual) and somente_digitos_sem_zero(atual) in {somente_digitos_sem_zero(i) for i in ativas}:
            return {**item, "ieConsultada": atual, "status": OK, "motivo": "IE do SAP ativa; há outras ativas na SEFAZ"}
        return {**item, "ieConsultada": " / ".join(ativas), "status": MANUAL, "motivo": "Mais de uma IE ativa"}
    return {**item, "ieConsultada": "", "status": MANUAL, "motivo": f"Resposta inesperada da Hub: {resultado}"}


class ConsultaIeLote:
    def __init__(self, task: RpaProcessoEntradaDTO):
        self.task = task
        self.historico_id = str(getattr(task, "historico_id", "") or "").strip()
        config = task.configEntrada or {}
        self.identificador = str(config.get("identificador") or task.uuidFila)
        self.itens = [
            {
                "documento": str(i.get("documento") or "").strip(),
                "uf": str(i.get("uf") or "").strip().upper(),
                "ieAtual": str(i.get("ieAtual") or "").strip(),
            }
            for i in config.get("itens") or []
        ]
        env_config, _ = load_env_config()
        self.base_url = str(env_config.get("API_BASE_URL") or "").strip().rstrip("/")
        auth = str(env_config.get("API_AUTHORIZATION") or "").strip()
        self.headers = {"Authorization": auth if auth.lower().startswith("basic ") else f"Basic {auth}"}
        self.arquivo_progresso = PASTA_PROGRESSO / f"{self.identificador}.jsonl"
        self.resultados: dict[str, dict] = {}
        self.erro_fatal: str | None = None

    # ---------------------------------------------------------- progresso na VM

    @staticmethod
    def chave(item: dict) -> str:
        return f"{item['documento']}|{item['uf']}"

    def carregar_progresso(self) -> None:
        if not self.arquivo_progresso.exists():
            return
        for linha in self.arquivo_progresso.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(linha)
                if not r.get("transitorio"):  # SEFAZ fora ou bloqueio: consulta de novo
                    self.resultados[self.chave(r)] = r
            except (ValueError, KeyError):
                continue  # última linha pode ter ficado pela metade
        console.print(f"[PROGRESSO] {len(self.resultados)} linhas já consultadas antes.", markup=False)

    def gravar(self, resultado: dict) -> None:
        self.resultados[self.chave(resultado)] = resultado
        with self.arquivo_progresso.open("a", encoding="utf-8") as f:
            f.write(json.dumps(resultado, ensure_ascii=False) + "\n")

    # ---------------------------------------------------------- consulta

    async def consultar(self, session: aiohttp.ClientSession, item: dict) -> dict:
        url = f"{self.base_url}{ENDPOINT_CONSULTA}/{item['uf']}/{item['documento']}"
        falhas = 0
        inicio_bloqueio = None
        while True:
            try:
                async with session.get(url, headers=self.headers) as resp:
                    status = resp.status
                    try:
                        corpo = json.loads(await resp.text())
                    except ValueError:
                        corpo = {}
            except (aiohttp.ClientError, asyncio.TimeoutError) as ex:
                status, corpo = None, {"message": f"Hub não respondeu ({type(ex).__name__})"}

            corpo = corpo if isinstance(corpo, dict) else {}
            mensagem = str(corpo.get("message") or "").strip()

            if status == 200:
                return interpretar(item, corpo)
            if status in (401, 403, 404):
                raise ErroConfiguracao(f"Hub respondeu HTTP {status} em {ENDPOINT_CONSULTA}. {mensagem}".strip())
            if status in (400, 422):
                # UF sem serviço (AM, MA) ou SEFAZ que não consulta CPF (SP, PR)
                return {**item, "ieConsultada": "", "status": MANUAL, "motivo": mensagem or f"HTTP {status}"}
            if status == 429:
                inicio_bloqueio = inicio_bloqueio or time.monotonic()
                if time.monotonic() - inicio_bloqueio > LIMITE_BLOQUEIO:
                    motivo = f"Bloqueio da SEFAZ: {mensagem}"
                    return {**item, "ieConsultada": "", "status": MANUAL, "motivo": motivo, "transitorio": True}
                console.print(f"[BLOQUEIO] {item['uf']}: {mensagem}. Nova tentativa em 1 h.", markup=False)
                await asyncio.sleep(ESPERA_BLOQUEIO)
                continue

            # 5xx, timeout ou rede: SEFAZ instável ou Hub reiniciando
            if falhas >= len(ESPERAS_FALHA):
                motivo = mensagem or f"HTTP {status}"
                return {
                    **item, "ieConsultada": "", "status": MANUAL, "motivo": f"Não consultado: {motivo}", "transitorio": True
                }
            espera = ESPERAS_FALHA[falhas]
            falhas += 1
            console.print(
                f"[FALHA] {item['uf']} {item['documento']}: {mensagem or status}. "
                f"Tentativa {falhas} de {len(ESPERAS_FALHA)} em {espera} s.",
                markup=False,
            )
            await asyncio.sleep(espera)

    async def consultar_servidor(self, session, servidor: str, itens: list[dict]) -> None:
        pendentes = [i for i in itens if self.chave(i) not in self.resultados]
        console.print(f"[{servidor}] {len(pendentes)} de {len(itens)} linhas para consultar.", markup=False)
        for n, item in enumerate(pendentes, 1):
            if self.erro_fatal:
                return
            try:
                self.gravar(await self.consultar(session, item))
            except ErroConfiguracao as ex:
                self.erro_fatal = str(ex)
                return
            if n % 100 == 0:
                console.print(f"[{servidor}] {n} de {len(pendentes)}.", markup=False)

    # ---------------------------------------------------------- arquivo

    def montar_excel(self) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "Consulta IE"
        ws.append(COLUNAS)
        for celula in ws[1]:
            celula.font = Font(bold=True)
        cores = {
            AJUSTAR: PatternFill("solid", fgColor="F4CCCC"),  # vermelho: corrigir no SAP
            MANUAL: PatternFill("solid", fgColor="FFF2CC"),  # amarelo: olhar caso a caso
        }
        for item in self.itens:
            r = self.resultados.get(self.chave(item)) or {
                **item, "ieConsultada": "", "status": MANUAL, "motivo": f"Não consultado: {self.erro_fatal}",
            }
            ws.append([r["documento"], r["ieAtual"], r["uf"], r["ieConsultada"], r["status"], r["motivo"]])
            if r["status"] in cores:
                for celula in ws[ws.max_row]:
                    celula.fill = cores[r["status"]]
        for linha in ws.iter_rows(min_row=2):
            for celula in linha[:4]:
                celula.number_format = "@"  # mantém zero à esquerda
        for letra, largura in zip("ABCDEF", (18, 16, 8, 18, 10, 50)):
            ws.column_dimensions[letra].width = largura
        ws.auto_filter.ref = ws.dimensions
        ws.freeze_panes = "A2"
        buffer = BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    async def anexar(self, nome: str, conteudo: bytes) -> None:
        """Mesmo endpoint do send_file, mas falha de verdade se a Hub não receber."""
        for tentativa, espera in enumerate([0, 30, 120], 1):
            await asyncio.sleep(espera)
            form = aiohttp.FormData()
            form.add_field("uuidRelacao", self.historico_id)
            form.add_field("desArquivo", nome)
            form.add_field("tipo", "xlsx")
            form.add_field(
                "file",
                conteudo,
                filename=nome,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as s:
                    async with s.post(f"{self.base_url}{ENDPOINT_ARQUIVO}", data=form, headers=self.headers) as resp:
                        if resp.status == 200:
                            return
                        erro = f"HTTP {resp.status}: {(await resp.text())[:200]}"
            except (aiohttp.ClientError, asyncio.TimeoutError) as ex:
                erro = type(ex).__name__
            console.print(f"[ARQUIVO] Tentativa {tentativa} falhou: {erro}", markup=False)
        raise RuntimeError(f"Falha ao anexar o arquivo no histórico: {erro}")

    # ---------------------------------------------------------- execução

    async def executar(self) -> RpaRetornoProcessoDTO:
        if not self.itens:
            return falha("Nenhuma linha recebida na configEntrada.", RpaTagEnum.Negocio)
        if not self.base_url or not self.historico_id:
            return falha("API_BASE_URL, API_AUTHORIZATION ou historico_id não configurado.")

        PASTA_PROGRESSO.mkdir(parents=True, exist_ok=True)
        self.carregar_progresso()

        grupos: dict[str, list[dict]] = {}
        for item in self.itens:
            grupos.setdefault("SVRS" if item["uf"] in UFS_SVRS else item["uf"], []).append(item)
        console.print(f"[INICIO] {len(self.itens)} linhas: " + ", ".join(f"{s} {len(i)}" for s, i in grupos.items()), markup=False)

        timeout = aiohttp.ClientTimeout(total=TIMEOUT_CONSULTA)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            await asyncio.gather(*(self.consultar_servidor(session, s, i) for s, i in grupos.items()))

        conteudo = self.montar_excel()
        nome = f"consulta_ie_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        copia_local = PASTA_PROGRESSO / nome
        copia_local.write_bytes(conteudo)

        contagem = {st: sum(1 for r in self.resultados.values() if r["status"] == st) for st in (OK, AJUSTAR)}
        manual = len(self.itens) - contagem[OK] - contagem[AJUSTAR]
        resumo = (
            f"{len(self.itens)} linhas: {contagem[OK]} OK, {contagem[AJUSTAR]} AJUSTAR, {manual} MANUAL. "
            f"Arquivo {nome}."
        )

        try:
            await self.anexar(nome, conteudo)
        except RuntimeError as ex:
            return falha(f"{resumo} {ex}. Cópia na VM: {copia_local}")

        if self.erro_fatal:
            return falha(f"{resumo} Consulta interrompida: {self.erro_fatal}")
        # Lista concluída e anexada: a mesma lista enviada de novo consulta tudo outra vez.
        self.arquivo_progresso.unlink(missing_ok=True)
        console.print(f"[FIM] {resumo}", markup=False)
        return RpaRetornoProcessoDTO(sucesso=True, retorno=resumo, status=RpaHistoricoStatusEnum.Sucesso)


def falha(msg: str, tag: RpaTagEnum = RpaTagEnum.Tecnico) -> RpaRetornoProcessoDTO:
    console.print(f"[ERRO] {msg}", markup=False)
    return RpaRetornoProcessoDTO(
        sucesso=False,
        retorno=msg,
        status=RpaHistoricoStatusEnum.Falha,
        tags=[RpaTagDTO(descricao=tag)],
    )


async def consulta_ie_lote(task: RpaProcessoEntradaDTO) -> RpaRetornoProcessoDTO:
    try:
        return await ConsultaIeLote(task).executar()
    except Exception as ex:
        return falha(f"Falha na consulta de IE em lote: {type(ex).__name__}: {ex}")
