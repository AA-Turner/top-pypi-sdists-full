import asyncio
import math
import re
import subprocess
import traceback
import unicodedata
from collections import Counter, OrderedDict
from contextvars import ContextVar
from uuid import uuid4
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from datetime import datetime
from pathlib import Path

import numpy as np
import pyautogui
import pytesseract
from PIL import ImageChops, ImageEnhance, ImageOps
from pywinauto import Desktop

from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum, RpaRetornoProcessoDTO, RpaTagDTO, RpaTagEnum
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import RpaProcessoEntradaDTO
from worker_automate_hub.utils.logger import logger
from worker_automate_hub.utils.util import worker_sleep, login_autosystem, kill_all_emsys

pyautogui.PAUSE = 0.25
pyautogui.FAILSAFE = True

CAMINHO_AUTOSYSTEM = Path(r"C:\AutoSystem\main.exe")
# ASSETS_PATH = Path(r"C:\Users\automatehub\Desktop\img_leo")
ASSETS_PATH = Path("assets") / "conciliacao_saque_pague_as"

IMAGEM_CONTINUA_USANDO = ASSETS_PATH / "btn_continua_utilizando_sistema.png"
IMAGEM_BOTAO_NAO = ASSETS_PATH / "btn_nao.png"
IMAGEM_NAO_EXIBIR = ASSETS_PATH / "msg_nao_exibir.png"
IMAGEM_MENU_CONTA = ASSETS_PATH / "menu_conta.png"
IMAGEM_CONFIRMAR = ASSETS_PATH / "btn_confirmar.png"
IMAGEM_NOVO = ASSETS_PATH / "btn_novo.png"
IMAGEM_PROXIMO = ASSETS_PATH / "btn_proximo.png"
IMAGEM_CONCLUIR = ASSETS_PATH / "btn_concluir.png"
IMAGEM_SIM = ASSETS_PATH / "btn_sim.png"
IMAGEM_FECHAR_BAIXA = ASSETS_PATH / "btn_fechar_baixa.png"

TITULO_PRINCIPAL = r".*(Linx Postos Gerencial|autosystem|AutoSystem).*"
TITULO_FILTRO = r".*Filtrar Lan.amentos.*"
TITULO_QUESTAO = r"^Quest.*"
TITULO_TRANSFERENCIA = r".*TRANSFERENCIA DE DINHEIRO.*"

CONTA_FIXA = "100"

# Coordenadas da grade e parâmetros de OCR.
X_CHECKBOX = 39
Y_PRIMEIRA_LINHA = 171
ALTURA_LINHA = 20
Y_FINAL_TABELA = 568
COL_DATA = (115, 192)
COL_CLIENTE = (194, 365)
X_BORDA_NOME_CORTADO = 358
X_FIM_TEXTO_CLIENTE = 362
COL_VALOR = (750, 836)
X_BORDA_SCROLLBAR = 823
X_FIM_VALOR_COM_SCROLLBAR = 822
MIN_CARACTERES_NOME = 12
LIMIAR_SIMILARIDADE_NOME = 0.90

Y_TOPO_TABELA = 161
Y_FIM_GRADE = 565
MARGEM_LINHA_VISIVEL = 6
PERMITIR_NOME_EM_BRANCO = False
SCROLL_CLICKS = -3
MOUSE_PARADO = (450, 8)
LIMIAR_ALINHAMENTO = 3.0
X_FUNDO_DESTAQUE = 600  # faixa sempre sem texto (entre "Dias vencto." e o valor)
LIMIAR_MESMO_CONTEUDO = 0.985

TESSERACT_EXE = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
EXECUTAR_CLIQUE_LANCAMENTOS = True
TIMEOUT_SUCESSO_PASSO3 = 240.0
TOLERANCIA_JANELA_AUSENTE = 45.0


# Evidências mantidas em memória; gravadas somente em falhas.
DEBUG_DIR = Path("debug") / "conciliacao_saque_pague_as"
MAX_CAPTURAS_DEBUG = 24
_capturas_debug = ContextVar("capturas_debug", default=None)


class ErroNegocio(Exception):
    """Dados inválidos ou divergências de negócio."""


class ErroTecnico(RuntimeError):
    """Falha na execução ou validação técnica."""


def registrar_debug(imagem, nome: str) -> None:
    capturas = _capturas_debug.get()
    if capturas is None:
        return
    capturas[nome] = imagem.copy()
    capturas.move_to_end(nome)
    while len(capturas) > MAX_CAPTURAS_DEBUG:
        capturas.popitem(last=False)


def salvar_debug_falha() -> None:
    pasta = DEBUG_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    try:
        pasta.mkdir(parents=True, exist_ok=False)
        capturas = _capturas_debug.get() or {}
        for nome, imagem in capturas.items():
            try:
                imagem.save(pasta / Path(nome).name)
            except Exception as exc:
                logger.warning(f"[DEBUG][AVISO] Não foi possível salvar {nome}: {exc}")
        try:
            pyautogui.screenshot().save(pasta / "debug_erro_final.png")
        except Exception as exc:
            logger.warning(f"[DEBUG][AVISO] Captura final indisponível: {exc}")
        logger.info(f"[DEBUG] Evidências da falha: {pasta.resolve()}")
    except Exception as exc:
        logger.warning(f"[DEBUG][AVISO] Não foi possível salvar evidências: {exc}")


def sucesso(mensagem: str) -> RpaRetornoProcessoDTO:
    logger.info(f"[RESULTADO][SUCESSO] {mensagem}")
    return RpaRetornoProcessoDTO(
        sucesso=True,
        retorno=mensagem,
        status=RpaHistoricoStatusEnum.Sucesso,
    )


def falha(
    mensagem: str, tipo: RpaTagEnum = RpaTagEnum.Tecnico
) -> RpaRetornoProcessoDTO:
    if tipo == RpaTagEnum.Negocio:
        logger.warning(f"[RESULTADO][FALHA_NEGOCIO] {mensagem}")
    else:
        logger.error(f"[RESULTADO][FALHA_TECNICA] {mensagem}")

    return RpaRetornoProcessoDTO(
        sucesso=False,
        retorno=mensagem,
        status=RpaHistoricoStatusEnum.Falha,
        tags=[RpaTagDTO(descricao=tipo)],
    )


def validar_config(config: dict) -> tuple[str, str, str, list[dict]]:
    if not isinstance(config, dict):
        raise ErroNegocio("Configuração de entrada inválida.")
    empresa = str(config.get("empresa") or "").strip()
    nom_empresa = str(config.get("nomEmpresa") or "").strip()
    periodo = str(config.get("periodo") or "").strip()
    itens = config.get("lancamentos")
    if not empresa:
        raise ErroNegocio("Campo 'empresa' não informado.")
    if not nom_empresa:
        raise ErroNegocio("Campo 'nomEmpresa' não informado.")
    try:
        periodo = datetime.strptime(periodo, "%d/%m/%Y").strftime("%d/%m/%Y")
    except ValueError as exc:
        raise ErroNegocio("'periodo' deve estar em DD/MM/AAAA.") from exc
    if not isinstance(itens, list) or not itens:
        raise ErroNegocio("'lancamentos' deve ser uma lista não vazia.")
    itens_validados = []
    for i, item in enumerate(itens, 1):
        if not isinstance(item, dict) or not str(item.get("cliente") or "").strip():
            raise ErroNegocio(f"Lançamento {i}: cliente não informado.")
        if "valor" not in item or item["valor"] is None:
            raise ErroNegocio(f"Lançamento {i}: valor não informado.")
        try:
            valor = normalizar_valor(item["valor"])
        except (InvalidOperation, ValueError) as exc:
            raise ErroNegocio(f"Lançamento {i}: valor inválido.") from exc
        if not valor.is_finite() or valor <= 0:
            raise ErroNegocio(f"Lançamento {i}: valor deve ser positivo.")
        data = str(item.get("data") or periodo).strip()
        try:
            data = datetime.strptime(data, "%d/%m/%Y").strftime("%d/%m/%Y")
        except ValueError as exc:
            raise ErroNegocio(f"Lançamento {i}: data inválida DD/MM/AAAA.") from exc
        itens_validados.append({
            "cliente": str(item["cliente"]).strip(),
            "valor": valor,
            "data": data,
        })
    return empresa, nom_empresa, periodo, itens_validados


def menor_data_lancamentos(itens: list[dict], periodo: str) -> str:
    """Menor data entre os lançamentos (DD/MM/AAAA), limitada ao período."""
    formato = "%d/%m/%Y"
    datas = [datetime.strptime(item["data"], formato) for item in itens]
    datas.append(datetime.strptime(periodo, formato))
    return min(datas).strftime(formato)


def validar_imagens() -> None:
    obrigatorias = {
        "Continuar usando": IMAGEM_CONTINUA_USANDO,
        "Botão Não": IMAGEM_BOTAO_NAO,
        "Menu Contas": IMAGEM_MENU_CONTA,
        "Botão Confirmar": IMAGEM_CONFIRMAR,
        "Botão Novo": IMAGEM_NOVO,
        "Botão Próximo": IMAGEM_PROXIMO,
        "Botão Concluir": IMAGEM_CONCLUIR,
        "Botão Sim": IMAGEM_SIM,
        "Botão Fechar Baixa": IMAGEM_FECHAR_BAIXA,
    }
    ausentes = [f"{nome}: {p}" for nome, p in obrigatorias.items() if not p.is_file()]
    if ausentes:
        raise FileNotFoundError("Imagens ausentes:\n" + "\n".join(ausentes))


async def localizar_imagem(caminho: Path, descricao: str, timeout=30,
                           confidence=0.80, region=None):
    if not caminho.is_file():
        raise FileNotFoundError(f"Imagem '{descricao}' ausente: {caminho}")
    limite = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < limite:
        try:
            centro = pyautogui.locateCenterOnScreen(
                str(caminho), confidence=confidence,
                grayscale=False, region=region
            )
            if centro:
                logger.debug(f"[IMAGEM] {descricao}: X={centro.x} Y={centro.y}")
                return centro
        except pyautogui.ImageNotFoundException:
            pass
        await worker_sleep(0.8)
    return None


async def clicar_imagem(caminho: Path, descricao: str, timeout=30,
                        confidence=0.80, region=None, obrigatoria=True) -> bool:
    centro = await localizar_imagem(caminho, descricao, timeout, confidence, region)
    if not centro:
        if obrigatoria:
            raise RuntimeError(f"Não encontrou a imagem '{descricao}' em {timeout}s")
        return False
    pyautogui.click(centro.x, centro.y)
    await worker_sleep(1)
    return True


async def aguardar_janela(title=None, title_re=None, timeout=30):
    limite = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < limite:
        try:
            argumentos = {"class_name": "gdkWindowToplevel"}
            if title is not None:
                argumentos["title"] = title
            if title_re is not None:
                argumentos["title_re"] = title_re
            janela = Desktop(backend="win32").window(**argumentos)
            if janela.exists() and janela.is_visible():
                return janela
        except Exception:
            pass
        await worker_sleep(1)
    return None


async def abrir_autosystem():
    logger.info("[AUTOSYSTEM] Fechando sessões anteriores...")
    if not await kill_all_emsys():
        raise RuntimeError("Não foi possível encerrar a instância anterior")
    if not CAMINHO_AUTOSYSTEM.is_file():
        raise FileNotFoundError(f"Executável ausente: {CAMINHO_AUTOSYSTEM}")
    processo = subprocess.Popen([str(CAMINHO_AUTOSYSTEM)],
                                cwd=str(CAMINHO_AUTOSYSTEM.parent), shell=False)
    logger.info(f"[AUTOSYSTEM] Processo iniciado, PID={processo.pid}")
    await worker_sleep(10)
    await clicar_imagem(IMAGEM_CONTINUA_USANDO, "Continua Utilizando",
                        timeout=10, confidence=0.70, obrigatoria=False)
    janela = await aguardar_janela(title_re=TITULO_PRINCIPAL, timeout=60)
    if janela is None:
        raise RuntimeError("Janela principal do AutoSystem não encontrada")
    try:
        janela.restore()
    except Exception:
        pass
    janela.set_focus()
    return janela


async def fechar_aviso():
    aviso = await aguardar_janela(title="Aviso", timeout=60)
    if aviso is None:
        raise RuntimeError("A janela Aviso não apareceu")
    aviso.set_focus()
    pyautogui.press("enter")
    await worker_sleep(3)
    if aviso.exists() and aviso.is_visible():
        pyautogui.press("esc")
        await worker_sleep(2)
    if aviso.exists() and aviso.is_visible():
        raise RuntimeError("Janela Aviso permaneceu aberta")
    logger.info("[JANELAS] Aviso fechado")


async def responder_nao():
    questao = await aguardar_janela(title="Questão", timeout=120)
    if questao is None:
        logger.info("[JANELAS] Questão não apareceu; seguindo")
        return
    logger.info("[JANELAS] Fechando janela 'Questão' pelo título...")
    try:
        questao.close()
    except Exception as exc:
        raise RuntimeError(f"Não foi possível solicitar o fechamento da janela Questão: {exc}") from exc
    limite = asyncio.get_running_loop().time() + 15
    while asyncio.get_running_loop().time() < limite:
        try:
            aberta = questao.exists() and questao.is_visible()
        except Exception:
            aberta = False
        if not aberta:
            logger.info("[JANELAS] Janela Questão fechada")
            return
        await worker_sleep(1)
    raise RuntimeError("Janela Questão permaneceu aberta após a solicitação de fechamento")


async def fechar_mensageria():
    mensageria = await aguardar_janela(title="Mensageria", timeout=10)
    if mensageria is None:
        logger.info("[JANELAS] Mensageria não apareceu")
        return
    mensageria.set_focus()
    ret = mensageria.rectangle()
    regiao = (ret.left, ret.top, ret.width(), ret.height())
    if not await clicar_imagem(IMAGEM_NAO_EXIBIR, "Não Exibir", timeout=20,
                               confidence=0.70, region=regiao, obrigatoria=False):
        await clicar_imagem(IMAGEM_NAO_EXIBIR, "Não Exibir", timeout=10,
                            confidence=0.70)
    pyautogui.press("esc")
    await worker_sleep(2)
    if mensageria.exists() and mensageria.is_visible():
        pyautogui.press("esc")
        await worker_sleep(2)
    if mensageria.exists() and mensageria.is_visible():
        raise RuntimeError("Mensageria não foi fechada")
    logger.info("[JANELAS] Mensageria fechada")


async def abrir_menu_contas():
    """Clica Financeiro/Contas conforme imagens já existentes."""
    logger.info("[CONTAS] Abrindo menu...")
    await clicar_imagem(IMAGEM_MENU_CONTA, "Menu Financeiro", timeout=30)
    await worker_sleep(0.7)
    janela_filtro = await aguardar_janela(title_re=TITULO_FILTRO, timeout=40)
    if janela_filtro is None:
        raise RuntimeError("Janela 'Filtrar Lançamentos' não encontrada após clicar Contas")
    logger.info("[CONTAS] Janela Filtrar Lançamentos encontrada")
    return janela_filtro


def digitar_substituindo(texto: str):
    pyautogui.hotkey("ctrl", "a")
    pyautogui.write(str(texto), interval=0.07)


async def preencher_filtro_contas(janela, empresa: str, data_de: str, data_ate: str):
    """Preenche conta, intervalo de datas e empresa na ordem de foco."""
    logger.info(f"[CONTAS] Conta={CONTA_FIXA}; Período={data_de} a {data_ate}; Empresa={empresa}")
    await worker_sleep(1.5)
    if not janela.exists() or not janela.is_visible():
        raise RuntimeError("A janela do filtro não está mais visível")
    digitar_substituindo(CONTA_FIXA)
    pyautogui.press("tab")
    await worker_sleep(0.5)
    digitar_substituindo(data_de)
    pyautogui.press("tab")
    await worker_sleep(0.3)
    digitar_substituindo(data_ate)
    pyautogui.press("tab", presses=2, interval=0.25)
    await worker_sleep(0.3)
    digitar_substituindo(empresa)
    pyautogui.press("tab")
    await worker_sleep(1)
    ret = janela.rectangle()
    regiao = (ret.left, ret.top, ret.width(), ret.height())
    registrar_debug(pyautogui.screenshot(region=regiao), "debug_filtro_contas_antes_confirmar.png")
    logger.debug("[CONTAS] Evidência em memória: debug_filtro_contas_antes_confirmar.png")
    CONFIRMAR_FILTRO = True
    if not CONFIRMAR_FILTRO:
        logger.info("[CONTAS] CONFIRMAR_FILTRO=False: preenchido, sem clicar Confirmar")
        return False
    await clicar_imagem(IMAGEM_CONFIRMAR, "Confirmar Filtrar Lançamentos",
                        timeout=25, confidence=0.80, region=regiao)
    logger.info("[CONTAS] Confirmar clicado; aguardando tela com botão Novo")
    return True


async def abrir_novo_e_transferencia(empresa: str, periodo: str):
    """Avança do filtro confirmado à seleção de lançamentos."""
    logger.info("[MOVIMENTAÇÃO] Aguardando botão Novo...")
    await clicar_imagem(IMAGEM_NOVO, "Novo", timeout=45, confidence=0.80)
    await worker_sleep(1.2)
    logger.info("[MOVIMENTAÇÃO] Aguardando janela de motivo...")
    janela_motivo = await aguardar_janela(
        title="Informe o motivo da movimentação", timeout=30
    )
    if janela_motivo is None:
        raise RuntimeError("Janela do motivo da movimentação não encontrada.")
    pyautogui.press("down", presses=3, interval=0.30)
    await worker_sleep(0.5)
    pyautogui.press("enter")
    logger.info("[MOVIMENTAÇÃO] CX SAQUE E PAGUE (SAÍDA) confirmado.")
    janela_transferencia = await aguardar_janela(
        title_re=TITULO_TRANSFERENCIA, timeout=45
    )
    if janela_transferencia is None:
        raise RuntimeError(
            "A janela de Transferência de Dinheiro não abriu após selecionar motivo e ENTER. "
            "Verifique o foco e a opção selecionada no motivo de movimentação."
        )
    if not janela_transferencia.exists() or not janela_transferencia.is_visible():
        raise RuntimeError("A janela de Transferência não está visível.")
    await worker_sleep(1.5)
    logger.info(f"[TRANSFERÊNCIA] Informando Empresa: {empresa}")
    digitar_substituindo(empresa)
    await worker_sleep(0.35)
    logger.debug("[TRANSFERÊNCIA] TAB x10 até o campo de vencimento...")
    pyautogui.press("tab", presses=10, interval=0.20)
    await worker_sleep(0.5)
    logger.info(f"[TRANSFERÊNCIA] Preenchendo data da configuração: {periodo}")
    digitar_substituindo(periodo)
    pyautogui.press("tab")
    await worker_sleep(0.8)
    ret = janela_transferencia.rectangle()
    regiao = (ret.left, ret.top, ret.width(), ret.height())
    registrar_debug(pyautogui.screenshot(region=regiao), "debug_transferencia_antes_proximo.png")
    logger.debug("[TRANSFERÊNCIA] Evidência em memória: debug_transferencia_antes_proximo.png")
    await clicar_imagem(
        IMAGEM_PROXIMO, "Próximo - Transferência",
        timeout=30, confidence=0.80, region=regiao
    )
    await worker_sleep(2)
    if not janela_transferencia.exists() or not janela_transferencia.is_visible():
        raise RuntimeError(
            "A janela de transferência deixou de estar visível após Próximo."
        )
    ret2 = janela_transferencia.rectangle()
    registrar_debug(pyautogui.screenshot(region=(
        ret2.left, ret2.top, ret2.width(), ret2.height()
    )), "debug_transferencia_passo2.png")
    logger.info("[TRANSFERÊNCIA] Próximo clicado; aguardando seleção de lançamentos.")
    return True


def normalizar_nome(nome: str) -> str:
    texto = unicodedata.normalize("NFKD", str(nome).upper())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^A-Z0-9\s]", "", texto)
    return " ".join(texto.split())


def normalizar_valor(valor) -> Decimal:
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return Decimal(texto).quantize(Decimal("0.01"))


# Regras de comparação de nomes.
PARTICULAS_NOME = {"DA", "DE", "DO", "DAS", "DOS", "E", "D"}
MIN_LETRAS_TOKEN_CORTADO = 3

NOME_INCOMPATIVEL = 0
NOME_FLEXIVEL = 1
NOME_FORTE = 2


def tokens_nome(nome: str) -> list[str]:
    return [t for t in normalizar_nome(nome).split() if t not in PARTICULAS_NOME]


def _subsequencia(curtos, longos, casa) -> bool:
    j = 0
    for i, curto in enumerate(curtos):
        while j < len(longos) and not casa(i, curto, longos[j]):
            j += 1
        if j == len(longos):
            return False
        j += 1
    return True


def nomes_flexiveis(nome_tela: str, nome_config: str) -> bool:
    """Compara nomes na mesma ordem, permitindo partículas e o último token cortado."""
    tt, tc = tokens_nome(nome_tela), tokens_nome(nome_config)
    if len(tt) < 2 or len(tc) < 2 or tt[0] != tc[0]:
        return False
    ultimo_tela = len(tt) - 1

    def igual(tok_tela, idx_tela, tok_config):
        if tok_tela == tok_config:
            return True
        return (
            idx_tela == ultimo_tela
            and len(tok_tela) >= MIN_LETRAS_TOKEN_CORTADO
            and tok_config.startswith(tok_tela)
        )

    if _subsequencia(tt, tc, lambda i, t, c: igual(t, i, c)):
        return True
    j = 0
    for c in tc:
        while j < len(tt) and not igual(tt[j], j, c):
            j += 1
        if j == len(tt):
            return False
        j += 1
    return True


GLIFOS_HASTE = {"I", "L", "J", "1"}


def nome_cortado_com_extra(nome_tela: str, nome_config: str) -> bool:
    """Aceita um sobrenome extra apenas em nome comprovadamente cortado."""
    tt, tc = normalizar_nome(nome_tela).split(), normalizar_nome(nome_config).split()
    if len(tt) < 3 or len(tc) < 3 or tt[:2] != tc[:2]:
        return False
    if tt[0] in PARTICULAS_NOME or tt[1] in PARTICULAS_NOME:
        return False
    glifo = None
    if len(tt[-1]) == 1:
        glifo = tt.pop()
    j, extras, casados = 2, 0, 0
    ultimo = len(tt) - 1
    for i in range(2, len(tt)):
        t = tt[i]
        cortada = i == ultimo and glifo is None and len(t) >= 2
        if j < len(tc) and (t == tc[j] or (cortada and tc[j].startswith(t))):
            j += 1
            casados += 1
        else:
            extras += 1
            if extras > 1:
                return False
    if glifo is not None:
        proxima = tc[j] if j < len(tc) else ""
        if not (proxima.startswith(glifo) or glifo in GLIFOS_HASTE):
            return False
    return casados >= 1


def nivel_nome(nome_tela: str, nome_config: str, cortado: bool = False) -> int:
    tela, config = normalizar_nome(nome_tela), normalizar_nome(nome_config)
    if tela and tela == config:
        return NOME_FORTE
    if nomes_compativeis(nome_tela, nome_config) or nomes_flexiveis(nome_tela, nome_config):
        return NOME_FLEXIVEL
    if cortado and nome_cortado_com_extra(nome_tela, nome_config):
        return NOME_FLEXIVEL
    return NOME_INCOMPATIVEL


def nomes_compativeis(nome_tela: str, nome_config: str) -> bool:
    tela = normalizar_nome(nome_tela)
    config = normalizar_nome(nome_config)
    if not tela or not config:
        return False
    if tela == config:
        return True
    tokens_tela = tela.split()
    tokens_config = config.split()
    if len(tokens_config) >= 2:
        restante = iter(tokens_tela)
        if all(token in restante for token in tokens_config):
            return True
    if len(tela) < MIN_CARACTERES_NOME:
        return False
    trecho = config[: len(tela)]
    if tela == trecho:
        return True
    return SequenceMatcher(None, tela, trecho).ratio() >= LIMIAR_SIMILARIDADE_NOME


def capturar_janela_transferencia(janela, nome_arquivo: str):
    if not janela.exists() or not janela.is_visible():
        raise RuntimeError("Janela de transferência não está visível")
    ret = janela.rectangle()
    if abs(ret.width() - 896) > 5 or abs(ret.height() - 699) > 5:
        raise RuntimeError(
            f"Layout não calibrado: {ret.width()}x{ret.height()}; "
            "esperado aproximadamente 896x699. Não selecionar por coordenadas."
        )
    imagem = pyautogui.screenshot(region=(
        ret.left, ret.top, ret.width(), ret.height()
    )).convert("RGB")
    registrar_debug(imagem, nome_arquivo)
    return imagem, ret


def ler_texto_linha(imagem, x1, y1, x2, y2, tipo, votacao=False):
    """OCR com fallback e votação quando solicitada."""
    largura, altura = imagem.size
    x1, x2 = max(0, int(x1)), min(largura, int(x2))
    y1, y2 = max(0, int(y1)), min(altura, int(y2))
    if x1 >= x2 or y1 >= y2:
        raise RuntimeError(
            f"Recorte OCR inválido: tipo={tipo}, "
            f"coordenadas={(x1, y1, x2, y2)}, imagem={(largura, altura)}"
        )

    recorte = imagem.crop((x1, y1, x2, y2)).convert("RGB")
    cinza = ImageOps.grayscale(recorte)
    if tipo not in ("valor", "data"):
        pixel_nome = recorte.getpixel((min(3, recorte.width - 1), recorte.height // 2))
        base_nome = ImageOps.invert(cinza) if sum(pixel_nome) / 3 < 155 else cinza
        ampliada = ImageEnhance.Contrast(
            base_nome.resize((base_nome.width * 4, base_nome.height * 4))
        ).enhance(2.0)
        return pytesseract.image_to_string(ampliada, config="--psm 7").strip()

    whitelist = "0123456789.," if tipo == "valor" else "0123456789/"
    config_ocr = f"--psm 7 -c tessedit_char_whitelist={whitelist}"

    def interpretar(texto):
        texto = re.sub(r"\s+", "", texto.strip())
        if tipo == "data":
            try:
                return datetime.strptime(texto, "%d/%m/%Y").strftime("%d/%m/%Y")
            except ValueError:
                return None
        if not re.fullmatch(r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),[0-9]{2}", texto):
            return None
        try:
            valor = normalizar_valor(texto)
            return valor if valor > 0 else None
        except (InvalidOperation, ValueError):
            return None

    pixel_central = recorte.getpixel((min(3, recorte.width - 1), recorte.height // 2))
    fundo_escuro = sum(pixel_central) / 3 < 155
    base = ImageOps.invert(cinza) if fundo_escuro else cinza
    grande = base.resize((base.width * 5, base.height * 5))

    if not votacao:
        primeiro = interpretar(pytesseract.image_to_string(grande, config=config_ocr))
        if primeiro is not None:
            return f"{primeiro:.2f}" if tipo == "valor" else primeiro

    candidatos = []
    alternativas = [
        grande,
        ImageOps.autocontrast(grande),
        ImageOps.invert(grande),
        grande.point(lambda p: 255 if p >= 150 else 0),
        ImageOps.autocontrast(ImageOps.invert(grande)),
    ]
    parar = False
    for variante in alternativas:
        variante = ImageOps.expand(variante, border=25, fill=variante.getpixel((0, 0)))
        for psm in (7, 8, 13):
            cfg = f"--psm {psm} -c tessedit_char_whitelist={whitelist}"
            resultado = interpretar(pytesseract.image_to_string(variante, config=cfg))
            if resultado is not None:
                candidatos.append(resultado)
                if not votacao and len(candidatos) >= 2 and candidatos[-1] == candidatos[-2]:
                    parar = True
                    break
        if parar:
            break

    ordenados = Counter(candidatos).most_common()
    if not ordenados:
        return ""
    if len(ordenados) > 1 and ordenados[0][1] == ordenados[1][1]:
        return ""
    if votacao and ordenados[0][1] < 2:
        return ""
    resultado = ordenados[0][0]
    return f"{resultado:.2f}" if tipo == "valor" else resultado


def estado_checkbox(imagem, y):
    """Identifica a marcação pela cor do checkbox."""
    x = X_CHECKBOX - 4
    r, g, b = imagem.convert("RGB").getpixel((x, y))
    return (
        90 <= r <= 200
        and g < 135
        and b > 110
        and b > g
    )


def chave_ocr(registro):
    return (
        registro["data"],
        normalizar_nome(registro["cliente"]),
        normalizar_valor(registro["valor"]),
    )


def mesma_linha(a, b) -> bool:
    """Compara a identidade de duas leituras de uma linha."""
    if a["data"] != b["data"] or normalizar_valor(a["valor"]) != normalizar_valor(b["valor"]):
        return False
    na, nb = normalizar_nome(a["cliente"]), normalizar_nome(b["cliente"])
    if not na or not nb:
        return True
    n = min(len(na), len(nb), 12)
    return SequenceMatcher(None, na[:n], nb[:n]).ratio() >= 0.8


# Rolagem e alinhamento por comparação de imagens.
def mouse_fora(ret):
    pyautogui.moveTo(ret.left + MOUSE_PARADO[0], ret.top + MOUSE_PARADO[1], duration=0.1)


async def captura_estavel(janela, nome, tentativas=8):
    """Aguarda a estabilização visual da janela."""
    anterior, ret = capturar_janela_transferencia(janela, nome)
    atual = anterior
    for _ in range(tentativas):
        await worker_sleep(0.4)
        atual, ret = capturar_janela_transferencia(janela, nome)
        if ImageChops.difference(anterior, atual).getbbox() is None:
            return atual, ret
        anterior = atual
    return atual, ret


def medir_rolagem(antes, depois, max_dy=ALTURA_LINHA * 12) -> int:
    """Quantos pixels o conteúdo subiu entre as duas capturas (0 = não rolou)."""
    box = (COL_DATA[0], Y_TOPO_TABELA, COL_VALOR[1], Y_FIM_GRADE)
    A = np.asarray(ImageOps.grayscale(antes.crop(box)), dtype=np.int16)
    B = np.asarray(ImageOps.grayscale(depois.crop(box)), dtype=np.int16)
    h = A.shape[0]
    melhor_dy, melhor_diff = 0, None
    diff_zero = None
    for dy in range(0, min(max_dy, h - 80) + 1):
        diff = float(np.abs(B[: h - dy] - A[dy:]).mean())
        if dy == 0:
            diff_zero = diff
        if melhor_diff is None or diff < melhor_diff - 0.01:
            melhor_dy, melhor_diff = dy, diff
    logger.debug(f"[ROLAGEM][MEDIÇÃO] diff(dy=0)={diff_zero:.3f} | "
        f"melhor dy={melhor_dy} diff={melhor_diff:.3f}")
    if melhor_diff is None or melhor_diff > 8:
        raise RuntimeError(
            f"Não foi possível medir a rolagem (diferença mínima={melhor_diff}). "
            "Veja os debug_rolagem_*.png. Tente reduzir SCROLL_CLICKS."
        )
    return melhor_dy


def medir_deslocamento(antes, depois, max_dy=ALTURA_LINHA * 12,
                       limiar=8.0, descartar=0.15) -> tuple[int, float]:
    """Mede o deslocamento vertical, ignorando diferenças do destaque."""
    box = (COL_DATA[0], Y_TOPO_TABELA, COL_VALOR[1], Y_FIM_GRADE)
    A = np.asarray(ImageOps.grayscale(antes.crop(box)), dtype=np.int16)
    B = np.asarray(ImageOps.grayscale(depois.crop(box)), dtype=np.int16)
    h = A.shape[0]
    max_dy = min(max_dy, h - 80)

    def pontuar(diff_por_linha):
        ordenadas = np.sort(diff_por_linha)
        manter = max(1, int(len(ordenadas) * (1 - descartar)))
        return float(ordenadas[:manter].mean())

    melhor_dy, melhor_diff, diff_zero = 0, None, None
    for dy in range(-max_dy, max_dy + 1):
        if dy >= 0:
            d = np.abs(B[: h - dy] - A[dy:]).mean(axis=1)
        else:
            d = np.abs(B[-dy:] - A[: h + dy]).mean(axis=1)
        score = pontuar(d)
        if dy == 0:
            diff_zero = score
        if (
            melhor_diff is None
            or score < melhor_diff - 0.01
            or (abs(score - melhor_diff) <= 0.01 and abs(dy) < abs(melhor_dy))
        ):
            melhor_dy, melhor_diff = dy, score
    logger.debug(f"[DESLOCAMENTO][MEDIÇÃO] diff(dy=0)={diff_zero:.3f} | "
        f"melhor dy={melhor_dy} diff={melhor_diff:.3f}")
    if melhor_diff is None or melhor_diff > limiar:
        raise RuntimeError(
            f"Não foi possível medir o deslocamento da grade (diff mínima={melhor_diff:.2f})."
        )
    return melhor_dy, melhor_diff


def y_linha_destacada(imagem):
    """Centro (y) da linha roxa, a última clicada. None se não houver exatamente uma inteira."""
    faixas = []
    for y in range(Y_TOPO_TABELA, Y_FIM_GRADE):
        r, g, b = imagem.getpixel((X_FUNDO_DESTAQUE, y))[:3]
        if not (75 <= r <= 125 and g <= 85 and 95 <= b <= 160):
            continue
        if faixas and faixas[-1][1] == y - 1:
            faixas[-1][1] = y
        else:
            faixas.append([y, y])
    if len(faixas) != 1:
        return None
    inicio, fim = faixas[0]
    altura = fim - inicio + 1
    if not ALTURA_LINHA - 4 <= altura <= ALTURA_LINHA + 1:
        return None
    # A linha ocupa y-12..y+7; no fim da grade a borda de baixo pode estar cortada.
    return inicio + 12 if fim >= Y_FIM_GRADE - 1 else fim - 7


def mesmo_conteudo(img_a, y_a, img_b, y_b) -> bool:
    """Compara data, cliente e valor de duas linhas, mesmo com uma delas destacada."""
    a = np.asarray(ImageOps.grayscale(img_a), dtype=np.float64)
    b = np.asarray(ImageOps.grayscale(img_b), dtype=np.float64)

    def tinta(m, y, x1, x2):
        celula = m[y - 7: y + 6, x1:x2]
        celula = np.abs(celula - np.median(celula))
        return celula - celula.mean()

    fim_valor = min(col_valor(img_a)[1], col_valor(img_b)[1])
    for x1, x2 in (COL_DATA, (COL_CLIENTE[0], X_FIM_TEXTO_CLIENTE), (COL_VALOR[0], fim_valor)):
        ta, tb = tinta(a, y_a, x1, x2), tinta(b, y_b, x1, x2)
        if ta.shape != tb.shape:
            return False
        norma = float(np.sqrt((ta ** 2).sum() * (tb ** 2).sum()))
        if norma == 0:
            if ta.any() or tb.any():
                return False
            continue
        if float((ta * tb).sum()) / norma < LIMIAR_MESMO_CONTEUDO:
            return False
    return True


def deslocamento_pelo_destaque(antes, depois, y):
    """Quanto a linha clicada em y andou, seguindo o destaque roxo. None se não der certeza.

    medir_deslocamento só procura até 12 linhas e se confunde com linhas repetidas;
    o destaque acompanha a linha clicada em qualquer distância.
    """
    y_novo = y_linha_destacada(depois)
    if y_novo is None or not mesmo_conteudo(antes, y, depois, y_novo):
        return None
    return y - y_novo


def tem_scrollbar(imagem) -> bool:
    cinzas = 0
    total = 0
    for y in range(Y_TOPO_TABELA, Y_FIM_GRADE, 2):
        r, g, b = imagem.getpixel((X_BORDA_SCROLLBAR, y))[:3]
        total += 1
        if max(r, g, b) - min(r, g, b) <= 12 and 140 <= r <= 180:
            cinzas += 1
    return cinzas >= total * 0.95


def nome_chega_na_borda(imagem, y) -> bool:
    x1, x2 = COL_CLIENTE[0], X_FIM_TEXTO_CLIENTE
    celula = imagem.crop((x1, y - 7, x2 + 1, min(y + 7, Y_FIM_GRADE))).convert("RGB")
    fundo = Counter(
        imagem.getpixel((x, yy))[:3]
        for x in range(x1, x2 + 1)
        for yy in (y - 10, min(y + 6, Y_FIM_GRADE - 1))
    ).most_common(1)[0][0]
    for x in range(celula.width - 1, -1, -1):
        for yy in range(celula.height):
            p = celula.getpixel((x, yy))
            if sum(abs(a - b) for a, b in zip(p, fundo)) > 200:
                return x1 + x >= X_BORDA_NOME_CORTADO
    return False


def col_valor(imagem) -> tuple[int, int]:
    if tem_scrollbar(imagem):
        return COL_VALOR[0], X_FIM_VALOR_COM_SCROLLBAR
    return COL_VALOR


def y_fim_recorte(y) -> int:
    return min(y + 9, Y_FIM_GRADE)


def ler_linha_ocr(imagem, y, g, anos_permitidos):
    """Lê UMA linha pelo y atual. Retorna None se for fim da lista."""
    vx1, vx2 = col_valor(imagem)
    y2 = y_fim_recorte(y)
    dados = {
        "linha": g + 1,
        "data": ler_texto_linha(imagem, COL_DATA[0], y - 9, COL_DATA[1], y2, "data"),
        "cliente": ler_texto_linha(imagem, COL_CLIENTE[0], y - 9, COL_CLIENTE[1], y2, "cliente"),
        "valor": ler_texto_linha(imagem, vx1, y - 9, vx2, y2, "valor"),
    }
    if len(normalizar_nome(dados["cliente"])) < 3:
        dados["cliente"] = ""
    dados["cortado"] = bool(dados["cliente"]) and nome_chega_na_borda(imagem, y)
    if not dados["data"] and not dados["valor"]:
        return None
    try:
        data_lida = datetime.strptime(dados["data"], "%d/%m/%Y")
        if anos_permitidos and data_lida.year not in anos_permitidos:
            raise ValueError("ano fora da configuração")
        if normalizar_valor(dados["valor"]) <= 0:
            raise ValueError("valor não positivo")
    except (ValueError, InvalidOperation):
        registrar_debug(imagem.crop((COL_DATA[0], y - 9, COL_VALOR[1], y2)), f"debug_ocr_linha_{g + 1}.png")
        logger.warning(f"[OCR][AVISO] Linha global {g + 1} ilegível/inconclusiva: {dados}. "
            f"Será ignorada (recorte em memória: debug_ocr_linha_{g + 1}.png)")
        dados["ilegivel"] = True
        return dados
    dados["ilegivel"] = False
    return dados


# Seleção exige data e valor exatos; nomes flexíveis exigem ausência de ambiguidade.
def casamentos(reg, pendentes) -> list:
    if reg.get("ilegivel"):
        return []
    nome_em_branco = not reg["cliente"]
    valor = normalizar_valor(reg["valor"])
    mesma_data_valor = [
        (idx, it) for idx, it in pendentes
        if reg["data"] == it["data"] and valor == normalizar_valor(it["valor"])
    ]
    fortes, flexiveis = [], []
    for idx, it in mesma_data_valor:
        if PERMITIR_NOME_EM_BRANCO and nome_em_branco:
            fortes.append((idx, it))
            continue
        nivel = nivel_nome(reg["cliente"], it["cliente"], reg.get("cortado", False))
        if nivel == NOME_FORTE:
            fortes.append((idx, it))
        elif nivel == NOME_FLEXIVEL:
            flexiveis.append((idx, it))
    if fortes:
        return fortes
    if not flexiveis:
        return []
    nomes = {normalizar_nome(it["cliente"]) for _, it in flexiveis}
    if len(nomes) > 1:
        logger.warning(f"[SELEÇÃO][AMBÍGUO] Linha global {reg.get('linha')} ({reg['cliente']} | "
            f"{reg['data']} | {reg['valor']}) casa pela regra flexível com mais de uma "
            f"pessoa da config: {sorted(nomes)}. Não será marcada.")
        return []
    nome_config = flexiveis[0][1]["cliente"]
    regra = "NOME FLEXÍVEL"
    if not (
        nomes_compativeis(reg["cliente"], nome_config)
        or nomes_flexiveis(reg["cliente"], nome_config)
    ):
        regra = "NOME CORTADO"
    mensagem = (
        f"[SELEÇÃO][{regra}] Linha global {reg.get('linha')}: tela '{reg['cliente']}' x "
        f"config '{nome_config}' ({reg['data']} | {reg['valor']}, data e valor exatos)."
    )
    if regra == "NOME CORTADO":
        logger.warning(mensagem)
    else:
        logger.debug(mensagem)
    return flexiveis


def tem_pendente_parecido(reg, pendentes) -> bool:
    nome = reg.get("cliente") or ""
    if not nome:
        return False
    data_ok = not reg.get("ilegivel")
    return any(
        nivel_nome(nome, it["cliente"], reg.get("cortado", False)) != NOME_INCOMPATIVEL
        and (not data_ok or reg["data"] == it["data"])
        for _, it in pendentes
    )


async def reler_linha_votacao(janela, imagem, y, g, reg):
    nova_imagem, _ = await captura_estavel(janela, f"debug_releitura_linha_{g + 1}.png")
    leituras = []
    for img in (imagem, nova_imagem):
        vx1, vx2 = col_valor(img)
        leituras.append((
            ler_texto_linha(img, COL_DATA[0], y - 9, COL_DATA[1], y_fim_recorte(y), "data", votacao=True),
            ler_texto_linha(img, vx1, y - 9, vx2, y_fim_recorte(y), "valor", votacao=True),
        ))
    logger.debug(f"[OCR][RELEITURA] Linha global {g + 1}: antes={reg} | votação={leituras}")
    data, valor = leituras[0]
    if not data or not valor or leituras[0] != leituras[1]:
        registrar_debug(
            imagem.crop((COL_DATA[0], y - 9, COL_VALOR[1], y_fim_recorte(y))),
            f"debug_releitura_inconclusiva_{g + 1}.png",
        )
        return None
    return {**reg, "data": data, "valor": valor, "ilegivel": False, "relida": True}


async def selecionar_lancamentos_config(janela, periodo: str, itens: list[dict]):
    if not TESSERACT_EXE.is_file():
        raise FileNotFoundError(f"Tesseract não encontrado: {TESSERACT_EXE}")
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_EXE)
    if not EXECUTAR_CLIQUE_LANCAMENTOS:
        raise RuntimeError("Seleção desativada: EXECUTAR_CLIQUE_LANCAMENTOS=False")

    quantidade_esperada = len(itens)
    total_esperado = sum((normalizar_valor(i["valor"]) for i in itens), Decimal("0.00"))
    anos_permitidos = {datetime.strptime(i["data"], "%d/%m/%Y").year for i in itens}

    pendentes = list(enumerate(itens, start=1))
    selecionados = {}
    lidos = {}
    relidos = set()
    releituras_inconclusivas = set()
    scroll_px = 0
    historico_dy = []
    sem_movimento = 0
    fim_lista = False
    ref_janela = None
    max_rolagens = 300

    for pagina in range(max_rolagens + 1):
        regrab = False
        mouse_fora(janela.rectangle())
        imagem, ret = await captura_estavel(janela, f"debug_selecao_pagina_{pagina:03d}.png")

        geom = (ret.left, ret.top, ret.width(), ret.height())
        if ref_janela is None:
            ref_janela = geom
        elif ref_janela != geom:
            raise RuntimeError("A janela mudou de posição ou tamanho durante a seleção.")

        g_ini = max(0, math.ceil(
            (Y_TOPO_TABELA + 10 - Y_PRIMEIRA_LINHA + scroll_px) / ALTURA_LINHA))
        g_fim = math.floor(
            (min(Y_FIM_GRADE, imagem.height) - MARGEM_LINHA_VISIVEL - Y_PRIMEIRA_LINHA + scroll_px)
            / ALTURA_LINHA)

        logger.info(f"[SELEÇÃO] Tela {pagina + 1}: scroll_px={scroll_px}, "
            f"linhas globais {g_ini + 1}..{g_fim + 1}, pendentes={len(pendentes)}")

        for g in range(g_ini, g_fim + 1):
            if g in selecionados:
                continue
            y = Y_PRIMEIRA_LINHA + g * ALTURA_LINHA - scroll_px

            if g not in lidos:
                leitura = ler_linha_ocr(imagem, y, g, anos_permitidos)
                if leitura is None:
                    logger.debug(f"[OCR] Global {g + 1} (y={y}) vazia; rolando para continuar")
                    break
                lidos[g] = leitura
                logger.debug(f"[OCR] Global {g + 1} (y={y}): {leitura}")
            reg = lidos[g]

            if (
                g not in relidos
                and not casamentos(reg, pendentes)
                and tem_pendente_parecido(reg, pendentes)
            ):
                relidos.add(g)
                nova = await reler_linha_votacao(janela, imagem, y, g, reg)
                if nova is None:
                    releituras_inconclusivas.add(g)
                if nova is not None and casamentos(nova, pendentes):
                    logger.warning(f"[OCR][RELEITURA] Linha global {g + 1} corrigida: {reg} -> {nova}")
                    lidos[g] = reg = nova

            if reg.get("ilegivel"):
                if estado_checkbox(imagem, y):
                    raise RuntimeError(
                        f"Linha ilegível já marcada (linha global {g + 1}): {reg}."
                    )
                continue

            nome_em_branco = not reg["cliente"]
            matches = casamentos(reg, pendentes)
            marcado = estado_checkbox(imagem, y)

            if not matches:
                if marcado:
                    raise RuntimeError(
                        f"Lançamento fora da configuração já marcado (linha global {g + 1})."
                    )
                continue

            idx_item, item = matches[0]
            if nome_em_branco:
                logger.warning(f"[SELEÇÃO][ATENÇÃO] Linha global {g + 1} sem nome; casada por "
                    f"data+valor com o item {idx_item} ({item['cliente']}).")
            if not marcado:
                mouse_fora(ret)
                await worker_sleep(0.3)
                antes_clique, _ = capturar_janela_transferencia(janela, "debug_antes_clique.png")
                pyautogui.click(ret.left + X_CHECKBOX, ret.top + y)
                await worker_sleep(0.5)
                mouse_fora(ret)
                await worker_sleep(0.4)
                depois, _ = await captura_estavel(janela, "debug_selecao_durante.png")

                dy_clique = deslocamento_pelo_destaque(antes_clique, depois, y)
                if dy_clique is not None:
                    score_alinh = 0.0
                else:
                    dy_clique, score_alinh = medir_deslocamento(antes_clique, depois)
                if dy_clique != 0:
                    if score_alinh > LIMIAR_ALINHAMENTO:
                        registrar_debug(antes_clique, f"debug_grade_moveu_antes_{g + 1}.png")
                        registrar_debug(depois, f"debug_grade_moveu_depois_{g + 1}.png")
                        raise RuntimeError(
                            f"A grade se moveu {dy_clique}px ao clicar na linha global {g + 1}, "
                            f"mas o alinhamento é incerto (diff={score_alinh:.2f}). "
                            f"Veja debug_grade_moveu_*_{g + 1}.png. Conferir marcações antes de repetir."
                        )
                    logger.warning(f"[SELEÇÃO][AVISO] Grade deslocou {dy_clique}px ao clicar na linha "
                        f"global {g + 1}; scroll_px {scroll_px} -> {scroll_px + dy_clique}")
                    registrar_debug(antes_clique, f"debug_grade_moveu_antes_{g + 1}.png")
                    registrar_debug(depois, f"debug_grade_moveu_depois_{g + 1}.png")
                    scroll_px += dy_clique
                    y -= dy_clique
                    regrab = True
                    if y - 9 < Y_TOPO_TABELA or y + MARGEM_LINHA_VISIVEL > min(Y_FIM_GRADE, depois.height):
                        raise RuntimeError(
                            f"Após o deslocamento de {dy_clique}px, a linha global {g + 1} "
                            f"saiu da área visível (y={y}). Veja "
                            f"debug_grade_moveu_depois_{g + 1}.png. Conferir marcações antes de repetir."
                        )


                # Confirma o checkbox na posição corrigida, sem OCR sobre o destaque.
                if not estado_checkbox(depois, y):
                    raise RuntimeError(
                        f"Não confirmou o checkbox da linha global {g + 1} (tela {pagina + 1})."
                    )

            selecionados[g] = idx_item
            pendentes.remove((idx_item, item))
            logger.info(f"[SELEÇÃO] Item {idx_item}/{quantidade_esperada} -> linha global {g + 1}: "
                f"{reg['cliente']} | {reg['data']} | {reg['valor']}")

            if regrab:
                break

        if not pendentes:
            if len(selecionados) != quantidade_esperada:
                raise RuntimeError("Quantidade de lançamentos selecionados divergente.")
            logger.info(f"[SUCESSO] {len(selecionados)} lançamentos selecionados. "
                f"Total previsto: R$ {total_esperado}")
            return len(selecionados), total_esperado

        if regrab:
            continue


        tentativas_scroll = [
            ((600, 300), SCROLL_CLICKS),
            (((COL_CLIENTE[0] + COL_CLIENTE[1]) // 2, 330), SCROLL_CLICKS * 2),
        ]
        dy = 0
        for (px, py), cliques in tentativas_scroll:
            mouse_fora(ret)
            antes, _ = await captura_estavel(janela, f"debug_rolagem_{pagina:03d}_antes.png")
            pyautogui.moveTo(ret.left + px, ret.top + py, duration=0.2)
            await worker_sleep(0.3)
            pyautogui.scroll(cliques)
            await worker_sleep(0.8)
            mouse_fora(ret)
            await worker_sleep(0.5)
            depois, _ = await captura_estavel(janela, f"debug_rolagem_{pagina:03d}_depois.png")
            dy = medir_rolagem(antes, depois)
            logger.debug(f"[ROLAGEM] pos=({px},{py}) cliques={cliques} dy={dy}px "
                f"(acumulado={scroll_px + dy}px)")
            if dy:
                break
        historico_dy.append(dy)
        if dy == 0:
            sem_movimento += 1
            if sem_movimento >= 2:
                fim_lista = True
                break
        else:
            sem_movimento = 0
            scroll_px += dy

    logger.info(f"[SELEÇÃO] Laço encerrado: telas={pagina + 1}, scroll_px={scroll_px}, "
        f"sem_movimento={sem_movimento}, selecionados={len(selecionados)}")
    logger.debug(f"[RESUMO] dy por rolagem: {historico_dy}")
    logger.info(f"[RESUMO] {len(lidos)} linhas lidas pelo OCR (global | marcada? | dados):")
    for g_resumo in sorted(lidos):
        r_resumo = lidos[g_resumo]
        logger.debug(f"[RESUMO]  {g_resumo + 1:>3} | "
            f"{'SIM' if g_resumo in selecionados else 'não'} | "
            f"{r_resumo['data']} | {r_resumo['cliente']} | {r_resumo['valor']}")
    faltantes = "; ".join(
        f"{i}: {it['cliente']} / {it['data']} / R$ {it['valor']}" for i, it in pendentes[:15]
    )
    if not fim_lista:
        raise ErroTecnico(
            "Limite de rolagens atingido sem confirmar o fim da tabela. "
            f"Pendentes: {faltantes}. Baixa não realizada."
        )

    if (
        any(reg.get("ilegivel") for reg in lidos.values() if reg)
        or releituras_inconclusivas
    ):
        raise ErroTecnico(
            "Leitura OCR inconclusiva; não foi possível confirmar a ausência "
            f"dos lançamentos pendentes: {faltantes}. Baixa não realizada."
        )

    raise ErroNegocio(
        f"{len(pendentes)} de {quantidade_esperada} lançamentos não encontrados, "
        f"divergentes ou ambíguos no AutoSystem. Pendentes: {faltantes}. "
        "Baixa não realizada."
    )


# Conclusão e validação da baixa.
async def tratar_aviso_compensacao(timeout: float = 5.0) -> bool:
    """Se a janela Informação aparecer, fecha pelo ENTER (OK); se não, segue."""
    aviso = await aguardar_janela(title_re=r"^Informa.*o$", timeout=timeout)
    if aviso is None:
        logger.info("[COMPENSAÇÃO] Aviso não apareceu; seguindo.")
        return False
    rect = aviso.rectangle()
    registrar_debug(pyautogui.screenshot(region=(rect.left, rect.top, rect.width(), rect.height())), "debug_aviso_compensacao.png")
    logger.info("[COMPENSAÇÃO] Aviso encontrado; fechando com ENTER e seguindo.")
    try:
        aviso.set_focus()
    except Exception:
        pass
    pyautogui.press("enter")
    await worker_sleep(1)
    if aviso.exists() and aviso.is_visible():
        raise RuntimeError("O aviso de compensação permaneceu aberto; interrompendo.")
    return True


async def confirmar_baixa_com_sim():
    """Valida o diálogo específico de baixa e aciona btn_sim.png UMA vez."""
    questao = await aguardar_janela(title="Questão", timeout=30)
    if questao is None:
        raise RuntimeError(
            "Após Concluir, não apareceu a janela Questão de confirmação. "
            "Verifique a baixa antes de repetir o processo."
        )
    rect = questao.rectangle()
    regiao = (rect.left, rect.top, rect.width(), rect.height())
    imagem = pyautogui.screenshot(region=regiao).convert("RGB")
    registrar_debug(imagem, "debug_confirmacao_baixa.png")
    ampliada = imagem.resize((imagem.width * 4, imagem.height * 4))
    texto = pytesseract.image_to_string(ampliada, config="--psm 6")
    texto = normalizar_nome(texto)
    if not (
        "LANCAMENTOS" in texto
        and "BAIXADOS" in texto
        and "CONTINUAR" in texto
    ):
        raise RuntimeError(
            f"Texto de confirmação inesperado ({texto!r}). "
            "A confirmação Sim NÃO foi clicada. Verifique debug_confirmacao_baixa.png."
        )
    logger.info("[CONFIRMAÇÃO] Mensagem de baixa identificada. Clicando btn_sim.png...")
    await clicar_imagem(IMAGEM_SIM, "Sim - Confirmar baixa", timeout=20,
                        confidence=0.80, region=regiao)
    await worker_sleep(2)
    if questao.exists() and questao.is_visible():
        raise RuntimeError(
            "Após clicar em Sim, a janela Questão continuou aberta. "
            "Verifique o resultado antes de qualquer nova execução."
        )
    logger.info("[CONFIRMAÇÃO] Sim acionado; verificando retorno à tela Contas...")


def _ocr_mensagem_sucesso(imagem, recortar: bool) -> list[str]:
    """Lê a mensagem de sucesso na janela ou na tela cheia."""
    w, h = imagem.size
    if recortar:
        imagem = imagem.crop((
            max(0, int(w * 0.03)), max(0, int(h * 0.40)),
            min(w, int(w * 0.96)), min(h, int(h * 0.68))
        ))
    cinza = ImageOps.grayscale(imagem)
    escala = 5 if recortar else 1
    ampliada = ImageEnhance.Contrast(cinza.resize(
        (cinza.width * escala, cinza.height * escala)
    )).enhance(2.5)
    return [
        normalizar_nome(pytesseract.image_to_string(ampliada, config=f"--psm {psm}"))
        for psm in (6, 11)
    ]


async def validar_sucesso_passo3(janela, timeout: float = TIMEOUT_SUCESSO_PASSO3):
    """Aguarda a confirmação da baixa, inclusive se a janela for recriada."""
    logger.info("[PASSO 3] Aguardando 'Lançamentos baixados com sucesso!'...")
    loop = asyncio.get_running_loop()
    inicio = loop.time()
    limite = inicio + timeout
    ausente_desde = None
    ultima_leitura = ""
    while loop.time() < limite:
        try:
            visivel = janela.exists() and janela.is_visible()
        except Exception:
            visivel = False
        if not visivel:
            nova = await aguardar_janela(title_re=TITULO_TRANSFERENCIA, timeout=2)
            if nova is not None:
                janela, visivel = nova, True

        if visivel:
            if ausente_desde is not None:
                logger.info("[PASSO 3] Janela voltou a ficar visível.")
            ausente_desde = None
            ret = janela.rectangle()
            captura = pyautogui.screenshot(
                region=(ret.left, ret.top, ret.width(), ret.height())
            ).convert("RGB")
            registrar_debug(captura, "debug_passo3_ultima_tela.png")
            leituras = _ocr_mensagem_sucesso(captura, recortar=True)
        else:
            if ausente_desde is None:
                ausente_desde = loop.time()
                logger.warning("[PASSO 3][AVISO] Janela de transferência não está visível "
                    "(processando?). Aguardando e lendo a tela cheia...")
            captura = pyautogui.screenshot().convert("RGB")
            registrar_debug(captura, "debug_passo3_tela_cheia.png")
            leituras = _ocr_mensagem_sucesso(captura, recortar=False)

        ultima_leitura = " | ".join(leituras)
        if any("LANCAMENTOS BAIXADOS COM SUCESSO" in l for l in leituras):
            logger.info("[PASSO 3][SUCESSO] Mensagem 'Lançamentos baixados com sucesso!' confirmada.")
            registrar_debug(captura, "debug_baixa_sucesso_confirmado.png")
            return janela

        if ausente_desde is not None and loop.time() - ausente_desde > TOLERANCIA_JANELA_AUSENTE:
            raise RuntimeError(
                f"A janela de transferência ficou fechada por mais de "
                f"{TOLERANCIA_JANELA_AUSENTE:.0f}s sem a mensagem de sucesso. "
                "A baixa PODE ter sido efetivada: confira em Contas antes de repetir. "
                f"OCR: {ultima_leitura!r}. Veja debug_passo3_tela_cheia.png."
            )
        await worker_sleep(2)

    raise RuntimeError(
        "A mensagem 'Lançamentos baixados com sucesso!' não foi identificada "
        f"no Passo 3 em {timeout:.0f}s. OCR: {ultima_leitura!r}. "
        "Veja debug_passo3_ultima_tela.png e confira a baixa antes de repetir."
    )


async def fechar_passo3_sucesso(janela) -> None:
    try:
        aberta = janela.exists() and janela.is_visible()
    except Exception:
        aberta = False
    if not aberta:
        nova = await aguardar_janela(title_re=TITULO_TRANSFERENCIA, timeout=3)
        if nova is None:
            logger.info("[PASSO 3] Sucesso já confirmado e a janela já está fechada; nada a fechar.")
            return
        janela = nova
    ret = janela.rectangle()
    regiao = (ret.left, ret.top, ret.width(), ret.height())
    await clicar_imagem(
        IMAGEM_FECHAR_BAIXA, "Fechar - Passo 3", timeout=30,
        confidence=0.80, region=regiao
    )
    logger.info("[PASSO 3] Botão Fechar acionado. Validando encerramento...")
    limite = asyncio.get_running_loop().time() + 20
    while asyncio.get_running_loop().time() < limite:
        try:
            aberta = janela.exists() and janela.is_visible()
        except Exception:
            aberta = False
        if not aberta:
            logger.info("[PASSO 3] Janela fechada com sucesso.")
            return
        await worker_sleep(1)
    raise RuntimeError(
        "Mensagem de sucesso confirmada, mas a janela do Passo 3 continuou aberta. "
        "Confira antes de repetir qualquer lançamento."
    )


async def concluir_todos_lancamentos(janela, nom_empresa: str, periodo: str):
    """Próximo, Data baixa, Observação, Concluir, Sim, valida sucesso e fecha o Passo 3."""
    if not janela.exists() or not janela.is_visible():
        raise RuntimeError("Janela de transferência indisponível após seleção OCR")
    rect = janela.rectangle()
    regiao = (rect.left, rect.top, rect.width(), rect.height())
    await clicar_imagem(
        IMAGEM_PROXIMO, "Próximo - Passo 2",
        timeout=30, confidence=0.80, region=regiao
    )
    await worker_sleep(1)
    await tratar_aviso_compensacao(timeout=5)
    if not janela.exists() or not janela.is_visible():
        raise RuntimeError("Janela de transferência indisponível antes da Observação")
    logger.info(f"[DATA BAIXA] Preenchendo período da configuração: {periodo}")
    pyautogui.hotkey("ctrl", "a")
    pyautogui.press("backspace")
    pyautogui.write(periodo, interval=0.07)
    await worker_sleep(0.4)

    pyautogui.press("tab")
    await worker_sleep(0.4)
    digitar_substituindo(nom_empresa)
    await worker_sleep(0.6)

    rect = janela.rectangle()
    regiao = (rect.left, rect.top, rect.width(), rect.height())
    imagem = pyautogui.screenshot(region=regiao).convert("RGB")
    registrar_debug(imagem, "debug_data_baixa_antes_concluir.png")
    largura, altura = imagem.size
    data_lida = ler_texto_linha(
        imagem, int(largura * 0.147), int(altura * 0.655),
        int(largura * 0.238), int(altura * 0.692), "data"
    )
    if data_lida != periodo:
        raise RuntimeError(
            f"Data baixa divergente: esperada={periodo}, lida={data_lida!r}. "
            "Baixa não concluída. Confira debug_data_baixa_antes_concluir.png."
        )
    logger.info(f"[DATA BAIXA] Data da configuração confirmada: {periodo}")
    registrar_debug(pyautogui.screenshot(region=regiao), "debug_observacao_antes_concluir.png")
    logger.info(f"[OBSERVAÇÃO] Informado: {nom_empresa}")
    # A partir deste ponto, não repetir a baixa sem conferir o resultado.
    await clicar_imagem(
        IMAGEM_CONCLUIR, "Concluir", timeout=30,
        confidence=0.80, region=regiao
    )
    logger.info("[CONCLUIR] Clicado; aguardando confirmação Questão...")
    await confirmar_baixa_com_sim()
    janela = await validar_sucesso_passo3(janela, timeout=TIMEOUT_SUCESSO_PASSO3)
    await fechar_passo3_sucesso(janela)
    logger.info("[PROCESSO] Baixa confirmada e assistente finalizado.")


async def conciliacao_saque_pague_as(task: RpaProcessoEntradaDTO) -> RpaRetornoProcessoDTO:
    conclusao_iniciada = False
    token_debug = _capturas_debug.set(OrderedDict())
    try:
        config = getattr(task, "configEntrada", {}) or {}
        empresa, nom_empresa, periodo, itens = validar_config(config)
        logger.info(f"[PROCESSO] Empresa={empresa} ({nom_empresa}); período={periodo}; lançamentos={len(itens)}")
        for i, item in enumerate(itens, 1):
            logger.debug(f"[CONFIG] {i}: {item['cliente']} | {item['data']} | R$ {item['valor']}")
        validar_imagens()
        janela = await abrir_autosystem()
        logger.info("[AUTOSYSTEM] Executando login...")
        await login_autosystem(main_window=janela)
        await fechar_aviso()
        await responder_nao()
        await fechar_mensageria()
        await worker_sleep(3)
        janela_filtro = await abrir_menu_contas()
        data_de = menor_data_lancamentos(itens, periodo)
        confirmou = await preencher_filtro_contas(janela_filtro, empresa, data_de, periodo)
        if not confirmou:
            raise RuntimeError("O filtro não foi confirmado")
        await abrir_novo_e_transferencia(empresa, periodo)
        janela_transferencia = await aguardar_janela(
            title_re=TITULO_TRANSFERENCIA, timeout=20
        )
        if janela_transferencia is None:
            raise RuntimeError("Não encontrou janela para selecionar lançamentos")
        quantidade, total = await selecionar_lancamentos_config(
            janela_transferencia, periodo, itens
        )
        if quantidade != len(itens):
            raise RuntimeError("Quantidade selecionada difere da configuração")
        logger.info(f"[PROCESSO] {quantidade} lançamentos, total R$ {total}; "
                      "uma única baixa para TODOS os clientes.")
        conclusao_iniciada = True
        await concluir_todos_lancamentos(janela_transferencia, nom_empresa, periodo)
        return sucesso(
            f"{quantidade} lançamento(s), total previsto R$ {total}: "
            "mensagem 'Lançamentos baixados com sucesso!' validada "
            "no Passo 3 e janela fechada."
        )
    except ErroNegocio as exc:
        salvar_debug_falha()
        return falha(
            f"[ERRO DE NEGÓCIO] {exc}",
            tipo=RpaTagEnum.Negocio,
        )

    except Exception as exc:
        detalhes = traceback.format_exc()
        salvar_debug_falha()
        logger.error(detalhes)
        mensagem = (
            f"[ERRO TÉCNICO] {type(exc).__name__}: {exc}. "
            f"Conclusão iniciada: {conclusao_iniciada}."
        )
        if conclusao_iniciada:
            mensagem += (
                " Confirme a situação da baixa no AutoSystem antes "
                "de executar novamente."
            )
        return falha(mensagem, tipo=RpaTagEnum.Tecnico)

    finally:
        _capturas_debug.reset(token_debug)
