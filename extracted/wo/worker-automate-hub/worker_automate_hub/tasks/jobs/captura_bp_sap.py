import asyncio
import aiohttp
import json
import re
import traceback
import time
import os
import sys
import unicodedata
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from rich.console import Console
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, StaleElementReferenceException, WebDriverException,
    ElementClickInterceptedException, ElementNotInteractableException,
    NoSuchFrameException, InvalidElementStateException,
)

sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
)

from worker_automate_hub.config.settings import load_env_config
from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum, RpaRetornoProcessoDTO, RpaTagDTO, RpaTagEnum
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import RpaProcessoEntradaDTO
from worker_automate_hub.utils.credentials_manager import CredentialsManager

console = Console()

URL_LOGIN = "https://portalintegra.grupoargenta.com.br/login.php?cdlingua=4"
CHAVE_USUARIO_VAULT = "PORTAL_INTEGRA_USER"
CHAVE_SENHA_VAULT = "PORTAL_INTEGRA_PASSWORD"

UUID_PROCESSO_CAPTURA_BP = "df373b92-332c-41ef-bef1-cd0aa4646d86"
UUID_PROCESSO_CRIAR_BP = "93eb48f7-a4a3-47fc-8935-fadb090e1f3d"
ENDPOINT_CRIAR_FILA = "/fila/api"
ENDPOINT_CONSULTA_CADASTRAL = "/consulta-cadastral/completa"
PRIORIDADE_FILA = 4

# Freio para o início em produção: chamados capturados por execução. None = sem limite.
LIMITE_CAPTURAS = 1


TITULO_ALVO = "NOVO CADASTRO DE CLIENTE SIM REDE"
TEXTO_PESQUISA = "Novo Cadastro de Cliente"  # Abrange Cliente e Clientes; filtro exato abaixo.
REGEX_CODIGO_CHAMADO = re.compile(r"\b[A-Z]{2,5}-\d{3,}\b")

HEADLESS = False
TIMEOUT_PADRAO = 30

# Campos de "Informações de abertura": chave -> rótulos aceitos (normalizados).
CAMPOS_CHAMADO = {
    "cnpj": ["CNPJ", "CNPJ DA EMPRESA", "CNPJ DO CLIENTE", "CPF CNPJ", "CPF OU CNPJ"],
    "razaoSocial": ["RAZAO SOCIAL", "RAZAO SOCIAL DA EMPRESA", "NOME EMPRESARIAL"],
    "emailResponsavel": ["E MAIL DO RESPONSAVEL DA EMPRESA", "EMAIL DO RESPONSAVEL DA EMPRESA"],
    "telefoneResponsavel": ["TELEFONE DO RESPONSAVEL DA EMPRESA"],
    "tipoDocumento": ["O CADASTRO SERA CPF OU CNPJ"],
}

# Evidências gravadas somente em caso de falha.
DEBUG_DIR = Path("debug") / "captura_bp_sap"
MAX_CAPTURAS_DEBUG = 24


class ErroTecnico(RuntimeError):
    """Falha na execução ou validação técnica."""


class ErroNegocio(Exception):
    """Condição de negócio que impede o processamento do chamado atual."""


class ChamadoIgnorado(Exception):
    """Chamado fora do escopo do robô: não é capturado nem conta como falha."""


class SemChamados(Exception):
    """O quadro do portal carregou sem a opção: ela só aparece quando tem chamado."""


PESQUISA = (By.CSS_SELECTOR, "input[placeholder*='Digite aqui para pesquisar' i]")
MINHA_EQUIPE = (By.XPATH, "//*[normalize-space(text())='Minha equipe' or (normalize-space(.)='Minha equipe' and not(*))]")
EM_ATENDIMENTO_EQUIPE = (
    By.XPATH,
    "//div[contains(@class,'BLOCKCONTAINER')]"
    "[.//div[contains(@class,'DIVTITLE') and normalize-space()='Minha equipe']]"
    # Só chamado sem responsável: não pega o de outro atendente nem repete o já capturado.
    "//td[normalize-space()='Em atendimento sem responsável']",
)
# Só para dizer com quem está o chamado escolhido na configEntrada; não captura dessas listas.
EM_ATENDIMENTO_EQUIPE_TODOS = (
    By.XPATH,
    "//div[contains(@class,'BLOCKCONTAINER')]"
    "[.//div[contains(@class,'DIVTITLE') and normalize-space()='Minha equipe']]"
    "//td[normalize-space()='Em atendimento']",
)
EM_ATENDIMENTO_MEUS = (
    By.XPATH,
    "//div[contains(@class,'BLOCKCONTAINER')]"
    "[.//div[contains(@class,'DIVTITLE') and normalize-space()='Minhas demandas']]"
    "//td[normalize-space()='Em atendimento']",
)
# Com zero chamados a lista não tem tabela nem campo de pesquisa, só este texto.
LISTA_VAZIA = (By.XPATH, "//*[@id='divgridChamados']//*[not(*) and normalize-space()='Sem dados para exibir']")
BOTAO_PORTAL = (By.ID, "toolbar-home")
ATRASADOS_MEUS = (
    By.XPATH,
    "//div[contains(@class,'BLOCKCONTAINER')]"
    "[.//div[contains(@class,'DIVTITLE') and normalize-space()='Minhas demandas']]"
    "//td[normalize-space()='Atrasados']",
)
INFO_ABERTURA = (By.XPATH, "//*[normalize-space(text())='Informações de abertura' or (normalize-space(.)='Informações de abertura' and not(*))]")


# Campos de abertura e formulário HTML exibido no painel de anexos.
# Reconhece label[for], labels sem for, células vizinhas e textos somente leitura.
JS_LER_CAMPOS = r"""
return (() => {
  const sel = "input:not([type=hidden]):not([type=button]):not([type=submit]):not([type=checkbox]):not([type=radio]), select, textarea";
  const clean = t => String(t || "").replace(/\s+/g, " ").trim();
  const visible = el => !!(el.getClientRects().length && getComputedStyle(el).visibility !== "hidden");
  const plain = el => {
    if (!el) return "";
    const clone = el.cloneNode(true);
    clone.querySelectorAll("input,select,textarea,button,script,style").forEach(n => n.remove());
    return clean(clone.textContent);
  };
  const out = [];
  const add = (rotulo, valor, el, rank) => {
    rotulo = clean(rotulo); valor = clean(valor);
    if (rotulo && valor && rotulo.length < 180)
      out.push({rotulo, valor, visivel: visible(el), rank});
  };
  for (const ctrl of document.querySelectorAll(sel)) {
    const valor = ctrl.tagName === "SELECT" ? ctrl.selectedOptions[0]?.text : ctrl.value;
    if (!clean(valor)) continue;
    const labels = Array.from(ctrl.labels || []);
    for (const label of labels) add(plain(label), valor, ctrl, 0);
    const aria = ctrl.getAttribute("aria-label");
    if (aria) add(aria, valor, ctrl, 0);
    const labelled = ctrl.getAttribute("aria-labelledby");
    if (labelled) add(labelled.split(/\s+/).map(id => plain(document.getElementById(id))).join(" "), valor, ctrl, 0);
    let n = ctrl;
    for (let i = 0; n && i < 6; i++, n = n.parentElement) {
      const prev = n.previousElementSibling;
      if (prev && !prev.matches(sel) && !prev.querySelector(sel)) add(plain(prev), valor, ctrl, i + 1);
      if (n !== ctrl && n.querySelectorAll(sel).length === 1) {
        for (const lbl of n.querySelectorAll("label,th,legend")) add(plain(lbl), valor, ctrl, i + 1);
        add(plain(n), valor, ctrl, i + 2);
      }
      if (n !== ctrl && n.querySelectorAll(sel).length > 1) break;
    }
  }
  for (const label of document.querySelectorAll("label, dt, th, td, strong, b, span, div, p")) {
    if (!visible(label) || label.querySelector(sel) || label.children.length > 2) continue;
    const rotulo = plain(label);
    if (!rotulo || rotulo.length > 100) continue;
    const next = label.nextElementSibling;
    if (next && !next.querySelector(sel) && !next.matches(sel))
      add(rotulo, next.innerText || next.textContent, next, 8);
  }
  return out;
})();
"""


class CapturaBPSimRede:

    def __init__(self, task: RpaProcessoEntradaDTO):
        self.task = task
        self.driver = None
        self.step = "INIT"
        self.capturas_debug = OrderedDict()
        self.url_fila = None
        self.url_consulta = None
        self.url_noc = None
        self.headers_api = None
        # "identificador" na configEntrada (CAD-695393 ou 695393): mesma regra, só nesse chamado.
        alvo = str((getattr(task, "configEntrada", None) or {}).get("identificador") or "").strip().upper()
        self.chamado_alvo = f"CAD-{alvo}" if alvo.isdigit() else alvo or None
        # "verificarAtrasados": true avisa o NOC dos atrasados do robô antes da captura normal.
        verificar = (getattr(task, "configEntrada", None) or {}).get("verificarAtrasados")
        self.verificar_atrasados_antes = verificar is True or str(verificar).strip().lower() == "true"

        console.print("[INIT] CapturaBPSimRede inicializado.", markup=False)

    def retorno_sucesso(self, msg: str) -> RpaRetornoProcessoDTO:
        # O conteúdo dos chamados permanece no retorno do processo, não nos logs.
        console.print("[SUCESSO] Processo concluído.", markup=False)
        return RpaRetornoProcessoDTO(
            sucesso=True,
            retorno=msg,
            status=RpaHistoricoStatusEnum.Sucesso,
        )

    def retorno_erro(self, msg: str, tipos=None) -> RpaRetornoProcessoDTO:
        tipos = tipos or [RpaTagEnum.Tecnico]
        console.print("[ERRO] Processo finalizado com falhas. Consulte as etapas no retorno.", markup=False)
        return RpaRetornoProcessoDTO(
            sucesso=False,
            retorno=msg,
            status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=tipo) for tipo in tipos],
        )

    # ==========================================================
    # EVIDÊNCIAS E LOGS
    # ==========================================================

    def registrar_debug(self, nome: str) -> None:
        capturas = self.capturas_debug
        if capturas is None:
            return
        try:
            capturas[nome] = self.driver.get_screenshot_as_png()
        except Exception as exc:
            console.print(f"[DEBUG] Captura {nome} indisponível: {exc}", markup=False)
            return
        capturas.move_to_end(nome)
        while len(capturas) > MAX_CAPTURAS_DEBUG:
            capturas.popitem(last=False)

    def salvar_debug_falha(self) -> None:
        pasta = DEBUG_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
        try:
            capturas = self.capturas_debug or {}
            if not capturas:
                return
            pasta.mkdir(parents=True, exist_ok=False)
            for nome, conteudo in capturas.items():
                (pasta / Path(nome).name).write_bytes(conteudo)
            console.print(f"[DEBUG] Evidências da falha: {pasta.resolve()}", markup=False)
        except Exception as exc:
            console.print(f"[DEBUG][AVISO] Não foi possível salvar evidências: {exc}", markup=False)

    # ==========================================================
    # NORMALIZAÇÃO E FILTROS
    # ==========================================================

    def normalizar_texto(self, texto: str) -> str:
        texto = unicodedata.normalize("NFKD", str(texto or "").upper())
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        texto = re.sub(r"[^A-Z0-9\s]", " ", texto)
        return " ".join(texto.split())

    @staticmethod
    def limpar_nome(texto: str) -> str:
        """Nome para o SAP: sem acento (SÃO -> SAO) e com espaço no lugar de símbolo (S/A -> S A)."""
        texto = unicodedata.normalize("NFKD", str(texto or ""))
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        return " ".join(re.sub(r"[^A-Za-z0-9]", " ", texto).split()).upper()

    def titulo_e_alvo(self, titulo: str) -> bool:
        # Aceita "Cliente"/"Clientes" e qualquer tipo de traço entre as partes.
        return self.normalizar_texto(titulo).replace("CLIENTES", "CLIENTE") == TITULO_ALVO

    # ==========================================================
    # FUNÇÕES AUXILIARES SELENIUM
    # ==========================================================

    def elementos_visiveis(self, by, seletor):
        resultado = []
        for elemento in self.driver.find_elements(by, seletor):
            try:
                if elemento.is_displayed():
                    resultado.append(elemento)
            except StaleElementReferenceException:
                continue
        return resultado

    def entrar_frame(self, caminho):
        self.driver.switch_to.default_content()
        for indice in caminho:
            self.driver.switch_to.frame(self.driver.find_elements(By.CSS_SELECTOR, "iframe, frame")[indice])

    def caminhos_frames(self, caminho=(), profundidade=5):
        """Percorre o documento principal e os iframes (inclusive o anexo HTML)."""
        try:
            self.entrar_frame(caminho)
            total = len(self.driver.find_elements(By.CSS_SELECTOR, "iframe, frame"))
        except (WebDriverException, IndexError):
            return
        yield caminho
        if profundidade:
            for indice in range(total):
                yield from self.caminhos_frames((*caminho, indice), profundidade - 1)

    def localizar(self, by, seletor, timeout=TIMEOUT_PADRAO):
        def tentar(d):
            for caminho in self.caminhos_frames():
                try:
                    self.entrar_frame(caminho)
                    itens = self.elementos_visiveis(by, seletor)
                    if itens:
                        return caminho, itens[0]
                except (WebDriverException, IndexError):
                    continue
            return False
        return WebDriverWait(self.driver, timeout, poll_frequency=0.3).until(tentar)

    def clicar(self, elemento):
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemento)
        elemento.click()

    # ==========================================================
    # LOGIN PORTAL INTEGRA
    # ==========================================================

    def campo_editavel(self, campo) -> bool:
        try:
            return (
                campo.is_displayed()
                and campo.is_enabled()
                and not campo.get_property("readOnly")
            )
        except StaleElementReferenceException:
            return False

    def localizar_formulario_login(self):
        """Localiza usuário e senha no mesmo formulário ou frame."""
        seletor_usuario = (
            "input[type=text], input[type=email], input[type=tel], input:not([type])"
        )

        def tentar(d):
            for caminho in self.caminhos_frames():
                try:
                    self.entrar_frame(caminho)
                    senhas = self.elementos_visiveis(By.CSS_SELECTOR, "input[type=password]")
                    # Prioriza a senha editável, mas aceita readonly temporário para focar depois.
                    senhas.sort(key=lambda campo: not self.campo_editavel(campo))
                    for campo_senha in senhas:
                        formularios = campo_senha.find_elements(By.XPATH, "./ancestor::form[1]")
                        escopo = formularios[0] if formularios else d
                        usuarios = [
                            campo for campo in escopo.find_elements(By.CSS_SELECTOR, seletor_usuario)
                            if self.campo_editavel(campo)
                        ]
                        if not usuarios:
                            continue

                        def prioridade_usuario(campo):
                            identificacao = self.normalizar_texto(" ".join(
                                campo.get_attribute(atributo) or ""
                                for atributo in ("id", "name", "placeholder", "autocomplete", "aria-label")
                            ))
                            return not any(
                                parte in identificacao
                                for parte in ("LOGIN", "USUARIO", "USERNAME", "USER", "EMAIL", "E MAIL")
                            )

                        usuarios.sort(key=prioridade_usuario)
                        return caminho, usuarios[0], campo_senha
                except (WebDriverException, IndexError):
                    continue
            return False

        return WebDriverWait(self.driver, 45, poll_frequency=0.3).until(tentar)

    def digitar_credencial(self, campo, valor: str) -> None:
        """Usa eventos normais do teclado, sem clear() em inputs dinâmicos."""
        if not self.campo_editavel(campo):
            raise ErroTecnico("Campo de login ainda não está editável.")

        self.clicar(campo)
        if campo.get_property("value"):
            campo.send_keys(Keys.CONTROL, "a")
            campo.send_keys(Keys.BACKSPACE)

        campo.send_keys(valor)

        # Confirma preenchimento, sem expor a credencial nos logs.
        if campo.get_property("value") != valor:
            raise ErroTecnico("O Portal não manteve o valor digitado no campo de login.")

    def localizar_senha_editavel(self, caminho):
        """Reencontra a senha após o usuário ser preenchido e o formulário atualizar."""
        def tentar(d):
            try:
                self.entrar_frame(caminho)
                senhas = self.elementos_visiveis(By.CSS_SELECTOR, "input[type=password]")
                for senha in senhas:
                    if not senha.is_enabled():
                        continue
                    # Alguns campos vêm como readonly e são liberados ao receber foco.
                    try:
                        self.clicar(senha)
                    except (ElementClickInterceptedException, ElementNotInteractableException,
                            InvalidElementStateException, StaleElementReferenceException):
                        continue
                    if self.campo_editavel(senha):
                        return senha
            except (WebDriverException, IndexError):
                return False
            return False

        return WebDriverWait(self.driver, 30, poll_frequency=0.4).until(tentar)

    def fazer_login(self):
        vault = CredentialsManager()
        usuario = vault.get_by_key(CHAVE_USUARIO_VAULT)
        senha = vault.get_by_key(CHAVE_SENHA_VAULT)
        if not usuario or not senha:
            raise ErroTecnico("Credenciais do Portal Integra ausentes no Vault. Confira as chaves configuradas.")

        console.print("[LOGIN] Acessando Portal do Atendente...", markup=False)
        self.driver.get(URL_LOGIN)

        try:
            console.print("[LOGIN] Localizando formulário de acesso...", markup=False)
            caminho, campo_usuario, _ = self.localizar_formulario_login()

            self.digitar_credencial(campo_usuario, usuario)
            console.print("[LOGIN] Usuário preenchido.", markup=False)

            # TAB dispara o blur/change e permite que o Portal habilite a senha.
            try:
                campo_usuario.send_keys(Keys.TAB)
            except StaleElementReferenceException:
                pass

            console.print("[LOGIN] Aguardando campo de senha editável...", markup=False)
            campo_senha = self.localizar_senha_editavel(caminho)
            self.digitar_credencial(campo_senha, senha)
            console.print("[LOGIN] Senha preenchida.", markup=False)

            seletor_entrar = (
                "//button[translate(normalize-space(.),'ENTRAR','entrar')='entrar']"
                "|//input[@type='submit' and translate(@value,'ENTRAR','entrar')='entrar']"
                "|//a[translate(normalize-space(.),'ENTRAR','entrar')='entrar']"
            )

            def botao_entrar(d):
                try:
                    return next((
                        botao for botao in self.elementos_visiveis(By.XPATH, seletor_entrar)
                        if botao.is_enabled()
                    ), False)
                except StaleElementReferenceException:
                    return False

            try:
                entrar = WebDriverWait(self.driver, 5, poll_frequency=0.3).until(botao_entrar)
            except TimeoutException:
                entrar = None

            console.print("[LOGIN] Enviando formulário...", markup=False)
            if entrar:
                self.clicar(entrar)
            else:
                campo_senha.send_keys(Keys.ENTER)

            self.localizar(*MINHA_EQUIPE, timeout=45)

        except TimeoutException as exc:
            self.registrar_debug("debug_login.png")
            raise ErroTecnico(
                "Login não confirmado: formulário, campo de senha editável "
                "ou quadro Minha equipe não localizado. Confira a evidência debug_login.png."
            ) from exc
        except (InvalidElementStateException, ElementNotInteractableException,
                StaleElementReferenceException) as exc:
            self.registrar_debug("debug_login.png")
            raise ErroTecnico(
                "O formulário de login mudou durante o preenchimento. Consulte debug_login.png."
            ) from exc

        console.print("[LOGIN] Login realizado.", markup=False)

    # ==========================================================
    # LISTAGEM DOS CHAMADOS
    # ==========================================================

    def linhas_chamados(self):
        return [linha for linha in self.elementos_visiveis(By.CSS_SELECTOR, "tr")
                if linha.find_elements(By.CSS_SELECTOR, "input[type=checkbox]")
                and REGEX_CODIGO_CHAMADO.search(linha.text)]

    def assinatura_lista(self):
        return tuple(linha.text for linha in self.linhas_chamados())

    def aguardar_lista(self, caminho):
        """Espera tabela visível, ausência de indicador conhecido e estabilidade."""
        anterior = None
        repeticoes = 0
        def pronto(d):
            nonlocal anterior, repeticoes
            self.entrar_frame(caminho)
            if not self.elementos_visiveis(By.CSS_SELECTOR, "table") and not self.elementos_visiveis(*LISTA_VAZIA):
                return False
            if self.elementos_visiveis(By.CSS_SELECTOR,
                "[aria-busy=true], .dataTables_processing, .loading-overlay, .blockUI.blockOverlay"):
                anterior, repeticoes = None, 0
                return False
            atual = self.assinatura_lista()
            repeticoes = repeticoes + 1 if atual == anterior else 0
            anterior = atual
            return repeticoes >= 4
        WebDriverWait(self.driver, 45, poll_frequency=0.4,
            ignored_exceptions=(StaleElementReferenceException,)).until(pronto)

    def localizar_opcao(self, seletor, quadro, timeout=60):
        """Opção do quadro, ou SemChamados se ele terminou de carregar sem ela."""
        titulo = (By.XPATH, "//div[contains(@class,'BLOCKCONTAINER')]"
                            f"[.//div[contains(@class,'DIVTITLE') and normalize-space()='{quadro}']]")
        fim = time.monotonic() + timeout
        sem_opcao = 0
        while time.monotonic() < fim:
            try:
                return self.localizar(*seletor, timeout=1)[1]
            except TimeoutException:
                pass
            try:
                _, bloco = self.localizar(*titulo, timeout=1)
                # "Carregando" é trocado de uma vez pelas opções; sem nenhuma, não dá para saber se carregou.
                carregou = "CARREGANDO" not in self.normalizar_texto(bloco.text) and any(
                    td.text.strip() for td in bloco.find_elements(By.TAG_NAME, "td"))
            except (TimeoutException, WebDriverException):
                carregou = False
            sem_opcao = sem_opcao + 1 if carregou else 0
            if sem_opcao >= 3:
                raise SemChamados()
        raise TimeoutException()

    def abrir_em_atendimento(self, opcao="Em atendimento sem responsável",
                             seletor=EM_ATENDIMENTO_EQUIPE, quadro="Minha equipe"):
        console.print(f"[LISTA] Abrindo {opcao} de {quadro}...", markup=False)
        try:
            caminho, campo = self.localizar(*PESQUISA, timeout=1)
        except TimeoutException:
            # O título do quadro aparece antes do conteúdo, que carrega depois ("Carregando").
            try:
                alvo = self.localizar_opcao(seletor, quadro)
            except TimeoutException as exc:
                raise ErroTecnico(f"Opção {opcao} não identificada no quadro {quadro}.") from exc
            self.clicar(alvo)
            caminho, campo = self.localizar(*PESQUISA, timeout=45)
        campo.clear()
        campo.send_keys(TEXTO_PESQUISA)
        campo.send_keys(Keys.ENTER)
        self.aguardar_lista(caminho)
        self.registrar_debug("debug_lista_em_atendimento.png")
        return caminho

    def voltar_portal(self):
        self.driver.switch_to.default_content()
        self.clicar(self.driver.find_element(*BOTAO_PORTAL))

        def sem_lista(d):
            for caminho in self.caminhos_frames():
                try:
                    self.entrar_frame(caminho)
                    if self.elementos_visiveis(*PESQUISA):
                        return False
                except (WebDriverException, IndexError):
                    continue
            return True
        WebDriverWait(self.driver, 45, poll_frequency=0.5).until(sem_lista)
        self.localizar(*MINHA_EQUIPE, timeout=45)

    def alvo_na_lista(self, caminho) -> bool:
        for _ in range(500):
            self.entrar_frame(caminho)
            if self.chamado_alvo in self.listar_chamados_alvo():
                return True
            if not self.avancar_pagina(caminho):
                return False
        raise ErroTecnico("Limite de páginas excedido.")

    def verificar_atrasados(self) -> list:
        """Chamados de BP Sim Rede no nome do robô com a previsão de término estourada (lista
        Atrasados do portal); avisa o NOC. Não captura nada."""
        codigos = []
        try:
            caminho = self.abrir_em_atendimento("Atrasados", ATRASADOS_MEUS, "Minhas demandas")
        except SemChamados:
            console.print("[ATRASADOS] Nenhum chamado atrasado no robô.", markup=False)
            return codigos
        for _ in range(500):
            self.entrar_frame(caminho)
            codigos += [c for c in self.listar_chamados_alvo(todos=True) if c not in codigos]
            if not self.avancar_pagina(caminho):
                break
        console.print(f"[ATRASADOS] {len(codigos)} chamado(s) atrasado(s) no robô: {codigos}", markup=False)
        if codigos:
            self.avisar_atrasados(codigos)
        return codigos

    def avisar_atrasados(self, codigos: list) -> None:
        mensagem = (
            f"*[RPA - CADASTRO BP SIM REDE]*⏰⚠️ {len(codigos)} chamado(s) com a previsão de término "
            f"estourada no nome do robô no Portal Integra: {', '.join(sorted(codigos))}. "
            "Verificar se a criação do BP travou."
        )

        async def enviar():
            # Mesmo envio do Google Chat do worker, mas sem engolir a falha.
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.post(self.url_noc, data={"message": mensagem}, headers=self.headers_api) as response:
                    return response.status

        try:
            status = asyncio.run(enviar())
        except (aiohttp.ClientError, asyncio.TimeoutError) as ex:
            raise ErroTecnico(f"Falha ao avisar o NOC ({type(ex).__name__}).") from ex
        if not 200 <= status < 300:
            raise ErroTecnico(f"Aviso ao NOC retornou HTTP {status}.")
        console.print("[ATRASADOS] NOC avisado.", markup=False)

    def situacao_do_alvo(self) -> str:
        """Chamado escolhido fora de "sem responsável": só diz com quem está, sem capturar."""
        try:
            self.voltar_portal()
            try:
                if self.alvo_na_lista(self.abrir_em_atendimento("Em atendimento", EM_ATENDIMENTO_MEUS, "Minhas demandas")):
                    return "Chamado já está com o robô."
            except SemChamados:
                pass
            self.voltar_portal()
            caminho = self.abrir_em_atendimento("Em atendimento", EM_ATENDIMENTO_EQUIPE_TODOS)
            if self.alvo_na_lista(caminho):
                responsavel = self.responsavel_do_alvo(caminho)
                return f"Chamado está com {responsavel}." if responsavel else "Chamado está com outra pessoa."
        except SemChamados:
            pass
        except Exception as ex:
            return f"Chamado não está sem responsável; não foi possível ver com quem está ({type(ex).__name__})."
        return ("Chamado não está em atendimento na Minha equipe "
                "com o título Novo Cadastro de Cliente - Sim Rede.")

    def responsavel_do_alvo(self, caminho) -> str | None:
        """Abre o chamado só para ler o campo Responsável; não captura nem salva. None se não conseguir."""
        try:
            original, handle = self.exibir_atendimento(caminho, self.chamado_alvo)
        except Exception as ex:
            console.print(f"[SITUACAO] Não abriu {self.chamado_alvo}: {type(ex).__name__}", markup=False)
            return None
        try:
            for frame in self.caminhos_frames():
                try:
                    self.entrar_frame(frame)
                    nome = self.driver.execute_script(
                        "const e = document.getElementById('nmresponsavel'); return e ? e.value : null;"
                    )
                except (WebDriverException, IndexError):
                    continue
                if nome and nome.strip():
                    return " ".join(nome.split())
            return None
        finally:
            self.driver.switch_to.default_content()
            if handle != original:
                self.driver.close()
                self.driver.switch_to.window(original)
            else:
                self.driver.back()

    def dados_linha(self, linha):
        celulas = [c.text.strip() for c in linha.find_elements(By.XPATH, "./td")]
        codigo = next((c for c in celulas if REGEX_CODIGO_CHAMADO.fullmatch(c)), None)
        return codigo, any(self.titulo_e_alvo(c) for c in celulas)

    def listar_chamados_alvo(self, todos=False):
        codigos = []
        for linha in self.linhas_chamados():
            codigo, alvo = self.dados_linha(linha)
            if self.chamado_alvo and not todos and codigo != self.chamado_alvo:
                continue
            if codigo and alvo and codigo not in codigos:
                codigos.append(codigo)
        console.print(f"[LISTA] {len(codigos)} chamado(s) alvo na página: {codigos}", markup=False)
        return codigos

    def linha_do_chamado(self, codigo):
        def tentar(d):
            for linha in self.linhas_chamados():
                atual, alvo = self.dados_linha(linha)
                if atual == codigo and alvo:
                    return linha
            return False
        return WebDriverWait(self.driver, TIMEOUT_PADRAO,
            ignored_exceptions=(StaleElementReferenceException,)).until(tentar)

    # ==========================================================
    # CAPTURA DO ATENDIMENTO
    # ==========================================================

    def desmarcar_todos(self):
        for linha in self.linhas_chamados():
            check = linha.find_element(By.CSS_SELECTOR, "input[type=checkbox]")
            if check.is_selected():
                self.marcar_checkbox(check)

    def marcar_checkbox(self, checkbox):
        try:
            self.clicar(checkbox)
        except (ElementClickInterceptedException, ElementNotInteractableException):
            # Alguns layouts possuem checkbox customizado; dispara o clique no input real.
            self.driver.execute_script("arguments[0].click();", checkbox)

    def tratar_alerta(self, timeout=2):
        try:
            alerta = WebDriverWait(self.driver, timeout, poll_frequency=0.2).until(EC.alert_is_present())
        except TimeoutException:
            return False
        mensagem = alerta.text
        if self.usuario_ja_responsavel(mensagem):
            alerta.accept()
            raise ErroNegocio("O usuário já é responsável pelo atendimento.")
        if re.search(r"erro|falha|não foi|não é possível|sem permissão", mensagem, re.I):
            alerta.accept()
            raise ErroTecnico("Portal sinalizou erro na captura do atendimento.")
        if re.search(r"captur|atendimento|confirm|sucesso", mensagem, re.I):
            alerta.accept()
            return True
        alerta.dismiss()
        raise ErroTecnico("Alerta inesperado após captura; operação interrompida.")

    def usuario_ja_responsavel(self, mensagem: str) -> bool:
        return "O USUARIO JA E RESPONSAVEL PELO ATENDIMENTO" in self.normalizar_texto(mensagem)

    def tratar_alerta_negocio_html(self, codigo: str, timeout=5) -> None:
        """
        Trata o alerta real do Portal Integra (divAlert / q-alert-text).
        Caso o usuário já seja responsável, fecha o aviso e sinaliza erro
        de negócio para pular somente esse chamado.
        """
        def localizar(d):
            for modal in self.elementos_visiveis(By.CSS_SELECTOR, "#divAlert"):
                for texto in modal.find_elements(By.CSS_SELECTOR, ".q-alert-text"):
                    if texto.is_displayed() and self.usuario_ja_responsavel(texto.text):
                        return modal
            return False

        try:
            modal = WebDriverWait(
                self.driver, timeout, poll_frequency=0.2,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(localizar)
        except TimeoutException:
            return

        self.registrar_debug(f"debug_negocio_{codigo}.png")

        def localizar_ok(d):
            for aviso in self.elementos_visiveis(By.CSS_SELECTOR, "#divAlert"):
                botoes = aviso.find_elements(
                    By.XPATH,
                    ".//*[contains(concat(' ', normalize-space(@class), ' '), ' q-alert-buttons ')]"
                    "//*[self::button or self::a or self::input or @role='button' or not(*)]",
                )
                # Seleciona somente o botão/controle "OK" do próprio aviso.
                for botao in botoes:
                    if not botao.is_displayed() or not botao.is_enabled():
                        continue
                    legenda = botao.text or botao.get_attribute("value") or ""
                    if self.normalizar_texto(legenda) == "OK":
                        return botao
            return False

        try:
            botao = WebDriverWait(
                self.driver, 5, poll_frequency=0.2,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(localizar_ok)
            self.clicar(botao)
            WebDriverWait(
                self.driver, 5, poll_frequency=0.2,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(lambda d: not self.elementos_visiveis(By.CSS_SELECTOR, "#divAlert"))
        except (TimeoutException, WebDriverException) as exc:
            raise ErroTecnico(
                f"{codigo}: aviso de negócio identificado, mas não foi possível fechá-lo."
            ) from exc

        raise ErroNegocio("O usuário já é responsável pelo atendimento.")

    def fechar_resultado_captura(self, caminho, codigo: str, timeout=30) -> bool:
        """
        Fecha a janela "Processando" confirmada no HTML do Integra:
        div#divReplyLogContainer e button#btnCloseReplyLog.
        """
        numero = codigo.rsplit("-", 1)[-1]
        resultado_encontrado = False

        def localizar(d):
            nonlocal resultado_encontrado
            for frame in self.caminhos_frames():
                try:
                    self.entrar_frame(frame)
                    for modal in self.elementos_visiveis(By.CSS_SELECTOR, "#divReplyLogContainer"):
                        resultado_encontrado = True
                        # O modal pode surgir antes de finalizar o processamento.
                        texto = modal.text
                        achado = re.search(
                            r"Atendimentos\s+capturados\s*:\s*(.*)",
                            texto, flags=re.I | re.S,
                        )
                        if not achado:
                            continue
                        secao = re.split(r"\bFechar\b", achado.group(1), maxsplit=1, flags=re.I)[0]
                        if not re.search(rf"(?<!\d){re.escape(numero)}(?!\d)", secao):
                            continue

                        for botao in modal.find_elements(By.CSS_SELECTOR, "button#btnCloseReplyLog"):
                            if botao.is_displayed() and botao.is_enabled():
                                return frame, botao
                except (WebDriverException, IndexError):
                    continue
            return False

        try:
            try:
                frame_resultado, botao = WebDriverWait(
                    self.driver, timeout, poll_frequency=0.4,
                    ignored_exceptions=(StaleElementReferenceException,),
                ).until(localizar)
            except TimeoutException as exc:
                if resultado_encontrado:
                    raise ErroTecnico(
                        f"{codigo}: janela de resultado exibida, mas não foi possível "
                        "confirmar a captura do chamado ou localizar o botão Fechar."
                    ) from exc
                # Compatibilidade com retorno direto na lista ou alerta nativo.
                return False

            self.entrar_frame(frame_resultado)
            self.registrar_debug(f"debug_resultado_captura_{codigo}.png")
            self.clicar(botao)

            def resultado_fechado(d):
                try:
                    self.entrar_frame(frame_resultado)
                    return not self.elementos_visiveis(By.CSS_SELECTOR, "#divReplyLogContainer")
                except (NoSuchFrameException, IndexError):
                    return True

            WebDriverWait(
                self.driver, 10, poll_frequency=0.2,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(resultado_fechado)

            console.print(
                f"[CAPTURA][SUCESSO] {codigo}: atendimento confirmado. Janela fechada.",
                markup=False,
            )
            return True

        finally:
            # Retorna ao iframe da listagem antes de abrir Exibir Atendimento.
            self.entrar_frame(caminho)

    def acionar_captura(self, codigo: str) -> None:
        """
        Aciona li#optCapture direto, sem abrir o menu Ações: ele só abre com o mouse
        em cima e fecha 300 ms depois que o mouse sai.
        """
        # O Portal captura o que está em mySelectedIncident ("692305,C"), não o checkbox.
        selecionados = self.driver.execute_script(
            "return typeof mySelectedIncident === 'undefined' ? null : Array.from(mySelectedIncident);"
        )
        numero = codigo.rsplit("-", 1)[-1]
        if selecionados is None or [str(s).split(",")[0] for s in selecionados] != [numero]:
            raise ErroTecnico(f"{codigo}: seleção do Portal diferente do chamado: {selecionados}.")

        opcao = WebDriverWait(self.driver, TIMEOUT_PADRAO, poll_frequency=0.3).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#controlMenu_options li#optCapture"))
        )
        if "optDisabled" in (opcao.get_attribute("class") or ""):
            raise ErroTecnico(f"{codigo}: opção Capturar atendimento desabilitada.")
        # setTimeout: não prende o Selenium se o Portal abrir um alerta.
        self.driver.execute_script("const o = arguments[0]; setTimeout(() => o.click(), 0);", opcao)

    def capturar_atendimento(self, caminho, codigo):
        self.entrar_frame(caminho)
        self.desmarcar_todos()
        linha = self.linha_do_chamado(codigo)
        checkbox = linha.find_element(By.CSS_SELECTOR, "input[type=checkbox]")
        if not checkbox.is_selected():
            self.marcar_checkbox(checkbox)
        if not checkbox.is_selected():
            raise ErroTecnico(f"Não foi possível marcar {codigo}.")
        marcados = sum(l.find_element(By.CSS_SELECTOR, "input[type=checkbox]").is_selected()
                       for l in self.linhas_chamados())
        if marcados != 1:
            raise ErroTecnico(f"Esperado um chamado marcado; encontrados {marcados}.")
        console.print(f"[CAPTURA] {codigo}: Ações > Capturar atendimento", markup=False)
        # Revalida a seleção antes de executar uma ação que altera o atendimento.
        linha = self.linha_do_chamado(codigo)
        marcado = linha.find_element(By.CSS_SELECTOR, "input[type=checkbox]").is_selected()
        marcados = sum(l.find_element(By.CSS_SELECTOR, "input[type=checkbox]").is_selected()
                       for l in self.linhas_chamados())
        if not marcado or marcados != 1:
            raise ErroTecnico(f"{codigo}: seleção alterada antes da captura.")

        self.acionar_captura(codigo)
        console.print(f"[CAPTURA] {codigo}: opção Capturar atendimento acionada.", markup=False)
        tratou = self.tratar_alerta()
        # O aviso de responsável é um modal HTML próprio do Integra, não um alert JS.
        self.tratar_alerta_negocio_html(codigo, timeout=5)
        if not tratou:
            # Confirmação HTML opcional: somente botões de modal visível.
            def confirmar(d):
                for modal in self.elementos_visiveis(By.CSS_SELECTOR, "[role=dialog], .modal, .ui-dialog"):
                    for elemento in modal.find_elements(By.CSS_SELECTOR, "button, input[type=button], input[type=submit]"):
                        texto = elemento.text or elemento.get_attribute("value") or ""
                        if elemento.is_displayed() and self.normalizar_texto(texto) in ("SIM", "OK", "CONFIRMAR", "CAPTURAR"):
                            return elemento
                return False
            try:
                botao = WebDriverWait(self.driver, 2, poll_frequency=0.2).until(confirmar)
            except TimeoutException:
                botao = None
            if botao:
                self.clicar(botao)
                self.tratar_alerta(timeout=1)
                self.tratar_alerta_negocio_html(codigo, timeout=3)
        # O Portal mantém o modal de sucesso aberto até clicar em "Fechar".
        confirmada = self.fechar_resultado_captura(caminho, codigo)
        self.tratar_alerta_negocio_html(codigo, timeout=1)
        try:
            self.aguardar_lista(caminho)
        except TimeoutException:
            # Já capturado no portal: falhar aqui deixaria o chamado no robô e sem fila de BP.
            if not confirmada:
                raise ErroTecnico(f"{codigo}: a lista não voltou depois de capturar e o portal não confirmou a captura.")
            console.print(f"[CAPTURA][AVISO] {codigo}: capturado, mas a lista não voltou.", markup=False)
        if self.elementos_visiveis(By.CSS_SELECTOR, ".alert-danger, .toast-error, .notification-error"):
            raise ErroTecnico(f"Portal sinalizou erro ao capturar {codigo}.")
        self.registrar_debug(f"debug_captura_{codigo}.png")
        console.print(f"[CAPTURA] {codigo}: atendimento capturado; seguindo para a fila.", markup=False)

    # ==========================================================
    # ABERTURA DO ATENDIMENTO
    # ==========================================================

    def exibir_atendimento(self, caminho, codigo):
        self.entrar_frame(caminho)
        linha = self.linha_do_chamado(codigo)
        icones = linha.find_elements(By.CSS_SELECTOR,
            "[title*='Exibir Atendimento' i], [data-original-title*='Exibir Atendimento' i], "
            "[aria-label*='Exibir Atendimento' i], [alt*='Exibir Atendimento' i]")
        if not icones:
            # Na IT, o documento é o primeiro ícone depois do checkbox.
            celulas = linha.find_elements(By.XPATH, "./td")
            if len(celulas) < 2:
                raise ErroTecnico(f"Ícone Exibir Atendimento não localizado em {codigo}.")
            icones = celulas[1].find_elements(By.CSS_SELECTOR, "a, button, i, span, img, svg")
        if not icones:
            raise ErroTecnico(f"Ícone Exibir Atendimento não localizado em {codigo}.")
        original = self.driver.current_window_handle
        anteriores = set(self.driver.window_handles)
        self.clicar(icones[0])
        def pronto(d):
            novas = [h for h in d.window_handles if h not in anteriores]
            for handle in [*novas, original]:
                if handle not in d.window_handles:
                    continue
                d.switch_to.window(handle)
                for frame in self.caminhos_frames():
                    self.entrar_frame(frame)
                    if self.elementos_visiveis(*INFO_ABERTURA):
                        texto = d.find_element(By.TAG_NAME, "body").text
                        if re.search(rf"\b{re.escape(codigo)}\b", texto):
                            return handle, frame
            return False
        try:
            handle, frame = WebDriverWait(self.driver, TIMEOUT_PADRAO, poll_frequency=0.4,
                ignored_exceptions=(StaleElementReferenceException, NoSuchFrameException)).until(pronto)
            self.entrar_frame(frame)
            return original, handle
        except Exception:
            self.registrar_debug(f"debug_atendimento_{codigo}.png")
            for handle in list(self.driver.window_handles):
                if handle not in anteriores:
                    self.driver.switch_to.window(handle)
                    self.driver.close()
            self.driver.switch_to.window(original)
            raise

    # ==========================================================
    # LEITURA DOS DADOS DO CHAMADO
    # ==========================================================

    def extrair_campos(self, campos: list[dict]) -> dict:
        aliases = {self.normalizar_texto(rotulo): chave
                   for chave, rotulos in CAMPOS_CHAMADO.items() for rotulo in rotulos}
        dados = {chave: None for chave in CAMPOS_CHAMADO}
        for c in sorted(campos, key=lambda item: (not item.get("visivel"), item.get("rank", 99))):
            nome = self.normalizar_texto(c.get("rotulo"))
            chave = aliases.get(nome)
            valor = str(c.get("valor") or "").strip()
            if chave and not dados[chave] and valor and self.normalizar_texto(valor) not in ("SELECIONE", "SELECIONAR"):
                dados[chave] = valor
        if self.normalizar_texto(dados.get("tipoDocumento")) == "CPF":
            dados["cnpj"] = None
        return dados

    def ler_dados_chamado(self, codigo: str) -> dict:
        fim = time.monotonic() + TIMEOUT_PADRAO
        dados = {}
        anterior = None
        estavel = 0
        while time.monotonic() < fim:
            campos = []
            for caminho in self.caminhos_frames():
                try:
                    self.entrar_frame(caminho)
                    campos.extend(self.driver.execute_script(JS_LER_CAMPOS) or [])
                except (WebDriverException, IndexError):
                    console.print(f"[LEITURA] {codigo}: frame em carregamento.", markup=False)
            dados = self.extrair_campos(campos)
            cpf = self.normalizar_texto(dados.get("tipoDocumento")) == "CPF"
            if cpf or all(dados.get(campo) for campo in ("cnpj", "razaoSocial", "emailResponsavel", "telefoneResponsavel")):
                estavel = estavel + 1 if dados == anterior else 0
                if estavel >= 5:
                    break
            anterior = dados
            time.sleep(0.5)
        self.driver.switch_to.default_content()
        self.registrar_debug(f"debug_dados_{codigo}.png")
        lidos = [chave for chave, valor in dados.items() if valor]
        console.print(f"[LEITURA] {codigo}: campos reconhecidos: {lidos}", markup=False)
        return dados

    def montar_config_entrada(self, codigo: str, dados: dict) -> dict:
        if self.normalizar_texto(dados.get("tipoDocumento")) == "CPF":
            raise ChamadoIgnorado("Cadastro de CPF; o robô atende somente CNPJ.")

        config_entrada = {
            "identificador": codigo,
            "cnpj": re.sub(r"[^0-9]", "", str(dados.get("cnpj") or "")),
            "razaoSocial": str(dados.get("razaoSocial") or "").strip(),
            "emailResponsavel": str(dados.get("emailResponsavel") or "").strip(),
            "telefoneResponsavel": re.sub(r"[^0-9]", "", str(dados.get("telefoneResponsavel") or "")),
        }

        faltantes = [campo for campo, valor in config_entrada.items() if not valor]
        if faltantes:
            raise ErroTecnico(f"{codigo}: campos obrigatórios não localizados: {', '.join(faltantes)}.")
        if len(config_entrada["cnpj"]) != 14:
            raise ErroTecnico(f"{codigo}: CNPJ não possui 14 dígitos no formulário.")
        return config_entrada

    # ==========================================================
    # CRIAÇÃO DA FILA NO AUTOMATE HUB
    # ==========================================================
    def configurar_api(self) -> None:
        env_config, _ = load_env_config()
        base_url = str(env_config.get("API_BASE_URL") or "").strip().rstrip("/")
        authorization = str(env_config.get("API_AUTHORIZATION") or "").strip()
        if not base_url or not authorization:
            raise ErroTecnico("API_BASE_URL ou API_AUTHORIZATION não configurado no worker.")

        self.url_fila = f"{base_url}{ENDPOINT_CRIAR_FILA}"
        self.url_consulta = f"{base_url}{ENDPOINT_CONSULTA_CADASTRAL}"
        self.url_noc = f"{base_url}/google-chat"
        # O worker armazena o valor da autenticação Basic na configuração.
        basic = authorization if authorization.lower().startswith("basic ") else f"Basic {authorization}"
        self.headers_api = {"Authorization": basic}
        console.print("[API] Configuração da Hub carregada.", markup=False)

    # ==========================================================
    # CARTÃO CNPJ E INSCRIÇÃO ESTADUAL (AUTOMATE HUB)
    # ==========================================================
    async def consultar_cadastro(self, codigo: str, cnpj: str) -> dict:
        if not self.url_consulta or not self.headers_api:
            raise ErroTecnico("Configuração da API da Hub indisponível.")

        console.print(f"[CONSULTA] {codigo}: consultando cartão CNPJ e inscrição estadual.", markup=False)
        try:
            # A Hub espera a vez em cada SEFAZ, por isso o tempo maior.
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=180)) as session:
                async with session.get(f"{self.url_consulta}/{cnpj}", headers=self.headers_api) as response:
                    status = response.status
                    try:
                        retorno = json.loads(await response.text())
                    except ValueError:
                        retorno = None
        except (aiohttp.ClientError, asyncio.TimeoutError) as ex:
            raise ErroTecnico(f"{codigo}: falha ao consultar o CNPJ na Hub ({type(ex).__name__}).") from ex

        retorno = retorno if isinstance(retorno, dict) else {}
        # 400 = CNPJ inválido; 404 = CNPJ não encontrado. 404 sem "message" da consulta é rota ausente.
        mensagem = str(retorno.get("message") or "")
        if status in (400, 404) and "CNPJ" in mensagem:
            raise ErroNegocio(f"{codigo}: {mensagem}.")
        if status != 200:
            raise ErroTecnico(f"{codigo}: consulta cadastral retornou HTTP {status}. {mensagem}".strip())
        return retorno

    def completar_config_entrada(self, config_entrada: dict, cadastro: dict) -> dict:
        """Junta os dados do chamado com os da consulta. Falha se faltar algo para o SAP."""
        codigo = config_entrada["identificador"]

        # A Hub só manda a IE com uma única ativa, ou ISENTO quando a SEFAZ confirma que não há.
        inscricao = cadastro.get("inscricaoEstadual")
        if not inscricao:
            if cadastro.get("resultadoInscricaoEstadual") == "MULTIPLAS_ATIVAS":
                ativas = [
                    i.get("inscricaoEstadual") for i in cadastro.get("inscricoes") or [] if i.get("ativa")
                ]
                raise ErroNegocio(f"{codigo}: mais de uma inscrição estadual ativa, escolher manualmente: {ativas}.")
            motivo = cadastro.get("motivoInscricaoEstadual") or "motivo não informado"
            raise ErroTecnico(f"{codigo}: inscrição estadual não consultada: {motivo}.")

        endereco = dict(cadastro.get("endereco") or {})
        # O SAP recebe o CEP no formato 00000-000.
        cep = re.sub(r"[^0-9]", "", str(endereco.get("cep") or ""))
        endereco["cep"] = f"{cep[:5]}-{cep[5:]}" if len(cep) == 8 else ""

        # A razão social vai como vem da consulta. No MEI ela traz a raiz do CNPJ na
        # frente ("24.898.178 FULANO"), e o cadastro mantém assim.
        razao_social = str(cadastro.get("razaoSocial") or "").strip()
        # Sem nome fantasia no cartão, a IT manda usar o nome sem LTDA.
        nome_fantasia = str(cadastro.get("nomeFantasia") or "").strip() or re.sub(
            r"[\s,-]+LTDA\.?([\s-]+(ME|EPP))?$", "", razao_social, flags=re.I
        )
        obrigatorios = {
            "razaoSocial": razao_social,
            "cnae": cadastro.get("cnae"),
            "naturezaJuridica": cadastro.get("naturezaJuridica"),
            "inscricaoEstadual": inscricao,
            **{c: endereco.get(c) for c in ("logradouro", "numero", "bairro", "cep", "municipio", "uf")},
        }
        faltantes = [campo for campo, valor in obrigatorios.items() if not valor]
        # MEI: a Receita não divulga rua e número; sem IE, a SEFAZ também não tem endereço.
        # Não é falha do robô: o chamado fica sem responsável para o cadastro manual.
        if faltantes and set(faltantes) <= {"logradouro", "numero"} and inscricao == "ISENTO":
            raise ChamadoIgnorado(
                f"Endereço sem {', '.join(faltantes)} na Receita e sem IE na SEFAZ; cadastro manual."
            )
        if faltantes:
            raise ErroNegocio(f"{codigo}: consulta cadastral sem os campos: {', '.join(faltantes)}.")

        obrigatorios["razaoSocial"] = self.limpar_nome(razao_social)
        nome_fantasia = self.limpar_nome(nome_fantasia) or obrigatorios["razaoSocial"]

        # A razão social do cartão substitui a digitada no chamado.
        completo = {
            **config_entrada,
            **obrigatorios,
            "nomeFantasia": nome_fantasia,
            "complemento": endereco.get("complemento") or "",
            "situacaoCadastral": cadastro.get("situacaoCadastral") or "",
            "origemEndereco": cadastro.get("origemEndereco") or "",
        }
        # O SAP quer tudo em caixa alta, menos o e-mail, que vai todo em minúsculo.
        return {
            campo: (valor.strip().lower() if campo == "emailResponsavel" else valor.strip().upper())
            if isinstance(valor, str) else valor
            for campo, valor in completo.items()
        }

    async def criar_fila_bp(self, config_entrada: dict) -> None:
        if not self.url_fila or not self.headers_api:
            raise ErroTecnico("Configuração da API da Hub indisponível.")

        codigo = config_entrada["identificador"]
        payload = {
            "uuidProcesso": UUID_PROCESSO_CRIAR_BP,
            "prioridade": PRIORIDADE_FILA,
            "fkRobos": [],
            "configEntrada": config_entrada,
        }
        console.print(f"[FILA] Solicitando criação de BP: {codigo}.", markup=False)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as session:
                async with session.post(
                    self.url_fila,
                    json=payload,
                    headers=self.headers_api,
                    allow_redirects=False,
                ) as response:
                    status = response.status
                    texto = await response.text()
                    if not 200 <= status < 300:
                        raise ErroTecnico(f"{codigo}: POST /fila/api retornou HTTP {status}.")
                    try:
                        retorno = json.loads(texto)
                    except (ValueError, TypeError):
                        retorno = None
                    if retorno is False or (
                        isinstance(retorno, dict)
                        and (retorno.get("sucesso") is False or retorno.get("success") is False)
                    ):
                        raise ErroTecnico(f"{codigo}: Hub retornou falha na criação da fila.")
        except (aiohttp.ClientError, asyncio.TimeoutError) as ex:
            # Não reenviar automaticamente: a Hub pode ter recebido a requisição.
            raise ErroTecnico(
                f"{codigo}: comunicação interrompida ao criar fila. "
                "Verifique o estado na Hub antes de tentar novamente."
            ) from ex
        console.print(f"[FILA][SUCESSO] {codigo}: fila aceita pela API (HTTP {status}).", markup=False)

    # ==========================================================
    # PROCESSAMENTO INDIVIDUAL
    # ==========================================================

    def processar_chamado(self, caminho, codigo):
        self.step = "EXIBIR_ATENDIMENTO"
        original, handle = self.exibir_atendimento(caminho, codigo)
        try:
            self.step = "LER_DADOS_CHAMADO"
            dados = self.ler_dados_chamado(codigo)
            config_entrada = self.montar_config_entrada(codigo, dados)
        finally:
            if handle != original:
                self.driver.close()
                self.driver.switch_to.window(original)
            else:
                self.driver.back()

        self.step = "CONSULTAR_CADASTRO"
        cadastro = asyncio.run(self.consultar_cadastro(codigo, config_entrada["cnpj"]))
        config_entrada = self.completar_config_entrada(config_entrada, cadastro)

        # Captura só com os dados completos: chamado já capturado é pulado nas próximas
        # execuções, então uma falha na consulta não pode acontecer depois da captura.
        self.step = "CAPTURAR_ATENDIMENTO"
        self.entrar_frame(caminho)
        self.capturar_atendimento(caminho, codigo)
        return config_entrada

    def limite_atingido(self, resultado: dict) -> bool:
        """Conta também erro na captura ou na fila: nesses casos o chamado pode ter sido alterado."""
        if LIMITE_CAPTURAS is None:
            return False
        incertos = [e for e in resultado["erros"] if e["etapa"] in ("CAPTURAR_ATENDIMENTO", "CRIAR_FILA_BP")]
        return len(resultado["filas_criadas"]) + len(incertos) >= LIMITE_CAPTURAS

    # ==========================================================
    # PAGINAÇÃO
    # ==========================================================

    def avancar_pagina(self, caminho):
        self.entrar_frame(caminho)
        seletor = ("a[rel=next], button[aria-label='Próxima página'], "
                   "a[aria-label='Próxima página'], .pagination .next a, "
                   ".pagination a[title='Próxima'], .paginate_button.next, "
                   ".pagination button[title='Próxima']")
        for item in self.elementos_visiveis(By.CSS_SELECTOR, seletor):
            if not item.is_enabled() or self.driver.execute_script(
                "return !!arguments[0].closest('.disabled,[aria-disabled=true],[disabled]');", item):
                continue
            antes = self.assinatura_lista()
            self.clicar(item)
            self.aguardar_lista(caminho)
            if antes == self.assinatura_lista():
                raise ErroTecnico("Paginação não alterou a lista de chamados.")
            return True
        return False

    # ==========================================================
    # CONFIGURAÇÃO DO NAVEGADOR
    # ==========================================================

    def iniciar_driver(self):
        options = Options()
        options.add_argument("--start-maximized")
        options.set_capability("unhandledPromptBehavior", "ignore")
        if HEADLESS:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
        caminho_driver = os.getenv("CHROMEDRIVER_PATH")
        service = Service(executable_path=caminho_driver) if caminho_driver else Service()
        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(60)
        return driver


    # ==========================================================
    # FLUXO PRINCIPAL
    # ==========================================================
    async def iniciar(self) -> RpaRetornoProcessoDTO:
        # O Selenium é síncrono; mantém a interface async do worker sem bloqueá-lo.
        return await asyncio.to_thread(self.executar)

    def executar(self) -> RpaRetornoProcessoDTO:
        resultado = {"lidos": [], "filas_criadas": [], "ignorados": [], "erros": [], "erros_negocio": [], "atrasados": []}
        tentados = set()
        try:
            if self.chamado_alvo and not REGEX_CODIGO_CHAMADO.fullmatch(self.chamado_alvo):
                resultado["erros_negocio"].append({"chamado": self.chamado_alvo, "etapa": "INIT",
                                                   "erro": "Identificador inválido; use CAD-695393 ou 695393."})
                return self.retorno_erro(json.dumps(resultado, ensure_ascii=False), tipos=[RpaTagEnum.Negocio])
            if self.chamado_alvo:
                console.print(f"[INIT] Processando somente o chamado {self.chamado_alvo}.", markup=False)

            self.step = "CONFIGURAR_API"
            self.configurar_api()

            self.step = "ABRIR_NAVEGADOR"
            self.driver = self.iniciar_driver()

            self.step = "LOGIN_PORTAL"
            self.fazer_login()

            if self.verificar_atrasados_antes:
                self.step = "VERIFICAR_ATRASADOS"
                try:
                    resultado["atrasados"] = self.verificar_atrasados()
                except Exception as ex:
                    # Falha na verificação não impede a captura, mas a execução termina com falha.
                    console.print(f"[ATRASADOS][ERRO] {type(ex).__name__}: {ex}", markup=False)
                    resultado["erros"].append({"etapa": self.step, "erro": f"{type(ex).__name__}: {ex}"})
                # Fora do try: sem voltar ao portal, a captura abriria a lista de atrasados.
                self.voltar_portal()

            self.step = "ABRIR_EM_ATENDIMENTO"
            try:
                caminho = self.abrir_em_atendimento()
            except SemChamados:
                console.print("[LISTA] Nenhum chamado sem responsável na Minha equipe.", markup=False)
                caminho = None

            paginas = 0
            while caminho is not None:
                self.step = "LISTAR_CHAMADOS"
                paginas += 1
                if paginas > 500:
                    raise ErroTecnico("Limite de páginas excedido.")

                self.entrar_frame(caminho)
                codigos = self.listar_chamados_alvo()

                for codigo in codigos:
                    if self.limite_atingido(resultado):
                        break
                    if codigo in tentados:
                        continue
                    tentados.add(codigo)

                    try:
                        dados = self.processar_chamado(caminho, codigo)
                        resultado["lidos"].append(dados)
                        console.print(f"[CHAMADO][LEITURA] {codigo}: dados lidos.", markup=False)
                        self.step = "CRIAR_FILA_BP"
                        # Executado na thread do Selenium; preserva a API HTTP assíncrona do worker.
                        asyncio.run(self.criar_fila_bp(dados))
                        resultado["filas_criadas"].append(codigo)

                    except ChamadoIgnorado as ex:
                        console.print(f"[CHAMADO][IGNORADO] {codigo}: {ex}", markup=False)
                        resultado["ignorados"].append({"chamado": codigo, "motivo": str(ex)})

                    except ErroNegocio as ex:
                        console.print(
                            f"[CHAMADO][ERRO_NEGOCIO] {codigo} | Etapa: {self.step} | {ex}",
                            markup=False,
                        )
                        resultado["erros_negocio"].append({
                            "chamado": codigo,
                            "etapa": self.step,
                            "erro": str(ex),
                        })
                        console.print(
                            f"[CHAMADO][AVISO] {codigo}: ignorado. Seguindo para o próximo chamado.",
                            markup=False,
                        )

                    except Exception as ex:
                        tb = traceback.format_exc()
                        console.print(f"[CHAMADO][ERRO] {codigo} | Etapa: {self.step} | {type(ex).__name__}: {ex}", markup=False)
                        console.print(tb, markup=False)
                        self.registrar_debug(f"debug_erro_{codigo}.png")
                        resultado["erros"].append({
                            "chamado": codigo,
                            "etapa": self.step,
                            "erro": str(ex),
                        })
                        console.print(f"[AVISO] {codigo}: conferir atendimento e fila antes de reexecutar.", markup=False)

                    # Sem próximo chamado não precisa da lista, que pode ter sumido com a captura do último.
                    if self.limite_atingido(resultado):
                        break
                    self.step = "RETORNAR_LISTA"
                    try:
                        caminho, _ = self.localizar(*PESQUISA, timeout=3)
                    except TimeoutException:
                        try:
                            caminho, _ = self.localizar(*LISTA_VAZIA, timeout=1)
                        except TimeoutException:
                            try:
                                caminho = self.abrir_em_atendimento()
                            except SemChamados:
                                caminho = None
                                break

                if caminho is None:
                    break
                if self.limite_atingido(resultado):
                    console.print(f"[LIMITE] {LIMITE_CAPTURAS} captura(s) nesta execução. Encerrando.", markup=False)
                    break

                # Revê a página caso a captura atualize os atendimentos.
                self.entrar_frame(caminho)
                if any(c not in tentados for c in self.listar_chamados_alvo()):
                    continue

                self.step = "PAGINACAO"
                if not self.avancar_pagina(caminho):
                    break

            if self.chamado_alvo and self.chamado_alvo not in tentados:
                self.step = "SITUACAO_CHAMADO"
                resultado["erros_negocio"].append({
                    "chamado": self.chamado_alvo,
                    "etapa": "LISTAR_CHAMADOS",
                    "erro": self.situacao_do_alvo(),
                })

            console.print(
                f"[RESULTADO] Chamados lidos: {len(resultado['lidos'])}; "
                f"filas criadas: {len(resultado['filas_criadas'])}; "
                f"ignorados: {len(resultado['ignorados'])}; "
                f"erros de negócio: {len(resultado['erros_negocio'])}; "
                f"erros técnicos: {len(resultado['erros'])}.",
                markup=False,
            )

            retorno = json.dumps(resultado, ensure_ascii=False)
            if resultado["erros"] or resultado["erros_negocio"]:
                tipos = []
                if resultado["erros"]:
                    tipos.append(RpaTagEnum.Tecnico)
                if resultado["erros_negocio"]:
                    tipos.append(RpaTagEnum.Negocio)
                self.salvar_debug_falha()
                return self.retorno_erro(retorno, tipos=tipos)

            if not resultado["lidos"] and not resultado["ignorados"]:
                msg = "Nenhum chamado Novo Cadastro de Cliente - Sim Rede encontrado."
                if resultado["atrasados"]:
                    msg += f" Atrasados no robô, NOC avisado: {', '.join(resultado['atrasados'])}."
                console.print(f"[AVISO] {msg}", markup=False)
                return self.retorno_sucesso(msg)

            return self.retorno_sucesso(retorno)

        except Exception as ex:
            tb = traceback.format_exc()
            msg = f"Falha na captura de BP. Etapa: {self.step}. Erro: {type(ex).__name__}: {ex}"
            console.print(f"[ERRO] {msg}", markup=False)
            console.print(tb, markup=False)
            if self.driver:
                self.registrar_debug("debug_erro_geral.png")
            self.salvar_debug_falha()
            resultado["erros"].append({"etapa": self.step, "erro": msg})
            tipos = [RpaTagEnum.Tecnico]
            if resultado["erros_negocio"]:
                tipos.append(RpaTagEnum.Negocio)
            return self.retorno_erro(json.dumps(resultado, ensure_ascii=False), tipos=tipos)

        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except WebDriverException:
                    console.print("[DRIVER][AVISO] Não foi possível finalizar o Chrome.", markup=False)
                self.driver = None
            self.capturas_debug.clear()


# ==========================================================
# FUNÇÃO DE ENTRADA DO WORKER
# ==========================================================
async def captura_bp_sap(task: RpaProcessoEntradaDTO) -> RpaRetornoProcessoDTO:
    console.print("[MAIN] Iniciando captura_bp_sap (Portal Integra - Sim Rede).", markup=False)

    try:
        processor = CapturaBPSimRede(task=task)
        return await processor.iniciar()

    except Exception as ex:
        tb = traceback.format_exc()
        msg = f"Erro geral ao executar captura_bp_sap: {type(ex).__name__}: {ex}\n{tb}"
        console.print("[MAIN][ERRO] Exceção em captura_bp_sap.", markup=False)
        console.print(tb, markup=False)
        return RpaRetornoProcessoDTO(
            sucesso=False,
            retorno=msg,
            status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)],
        )

    finally:
        console.print("[MAIN] Fim do processo.", markup=False)
