import asyncio
import calendar
import json
import time
import traceback
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

from rich.console import Console
from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    JavascriptException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from worker_automate_hub.api.datalake_service import send_file_to_datalake

from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum,
    RpaRetornoProcessoDTO,
    RpaTagDTO,
    RpaTagEnum,
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import (
    RpaProcessoEntradaDTO,
)
from worker_automate_hub.utils.credentials_manager import CredentialsManager
from worker_automate_hub.utils.util import capture_and_send_screenshot, worker_sleep


console = Console()


# ==============================================================
# CONFIGURAÇÕES
# ==============================================================
DATALAKE_DIRECTORY = "cotas/raw"

BASE_URL = "https://canalcliente.petrobras.com.br/"
TENTATIVAS_ENTRAR = 3
HOST_PORTAL = "canalcliente.petrobras.com.br"

MESES_PT = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

# Pasta padrão dos downloads (pode ser sobrescrita por configEntrada["pasta_download"])
PASTA_DOWNLOAD_PADRAO = Path.home() / "Downloads" / "extracao_cota_petrobras"

# Preferência de opção no menu do botão Download (a primeira que existir é usada)
PREFERENCIA_FORMATO_DOWNLOAD = ["csv"]

# Empresa -> (chave do usuário, chave da senha) no CredentialsManager
CREDENCIAIS_POR_EMPRESA = {
    "SIM": ("PETROBRAS_COTA_USER_SIM", "PETROBRAS_COTA_PASSWORD_SIM"),
    "NEXTA": ("PETROBRAS_COTA_USER_NEXTA", "PETROBRAS_COTA_PASSWORD_NEXTA"),
    "CHARRUA": ("PETROBRAS_COTA_USER_CHARRUA", "PETROBRAS_COTA_PASSWORD_CHARRUA"),
}


class Seletores:
    """XPaths e caminhos usados na automação."""

    # Login
    BUTTON_ENTRAR = "//a[@href='../s/login']"
    BUTTON_NOVO_LOGIN = (
        "//a[@href='https://canalcliente.petrobras.com.br"
        "/portalcliente/services/auth/sso/AZURE_B2C_SSO']"
    )
    LOGIN_USER = "//input[@id='signInName']"
    LOGIN_PWD = "//input[@id='password']"
    LOGIN_BUTTON = "//button[@id='next']"

    # Extrato de Cota
    BUTTON_EXTRATO_COTA = "//a[contains(@href,'extrato-de-cota')]"
    PATH_EXTRATO_COTA = "s/extrato-de-cota"


# ==============================================================
# SCRIPTS JS (Shadow DOM / LWC)
# ==============================================================

class ScriptsLwc:
    """Scripts executados no navegador. Nenhum devolve WebElement."""

    # Utilitários: busca profunda em todos os shadow roots, normalização,
    BASE = r"""
        // Busca profunda. Cada chamada tem o seu próprio controle de "visitados"
        // (se fosse compartilhado, a 2ª busca do mesmo script voltaria vazia).
        function todos(root, seletor, out, vistos) {
            out = out || [];
            vistos = vistos || new Set();
            if (!root || vistos.has(root)) return out;
            vistos.add(root);
            root.querySelectorAll(seletor).forEach(e => out.push(e));
            root.querySelectorAll('*').forEach(e => { if (e.shadowRoot) todos(e.shadowRoot, seletor, out, vistos); });
            return out;
        }
        const norm = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
                                         .replace(/\s+/g, ' ').trim().toLowerCase();
        const visivel = el => el.getClientRects().length > 0
                              && getComputedStyle(el).visibility !== 'hidden'
                              && !el.disabled && el.getAttribute('aria-disabled') !== 'true';
        function rotulo(el) {
            let t = [el.getAttribute('aria-label'), el.getAttribute('placeholder'),
                     el.getAttribute('name'), el.getAttribute('title')].join(' ');
            try {
                const rn = el.getRootNode();
                if (rn && rn.host) t += ' ' + (rn.host.getAttribute('label') || rn.host.label || '');
                if (el.id && rn.querySelector) {
                    const lb = rn.querySelector('label[for="' + el.id + '"]');
                    if (lb) t += ' ' + lb.textContent;
                }
                (el.getAttribute('aria-labelledby') || '').split(' ').forEach(id => {
                    const x = id && rn.getElementById ? rn.getElementById(id) : null;
                    if (x) t += ' ' + x.textContent;
                });
            } catch (e) {}
            return norm(t);
        }
        function valorCombo(el) {
            return norm(el.getAttribute('data-value') || el.value || el.textContent);
        }
    """

    # Localizadores dos elementos do filtro de período.
    LOCALIZAR = r"""
        function localizarCombo() {
            return todos(document, '[role="combobox"]').filter(visivel)
                .find(el => /periodo|mes|referencia|competencia/.test(rotulo(el))) || null;
        }
        function localizarDatas() {
            const datas = todos(document, 'input').filter(visivel).filter(el => {
                const r = rotulo(el);
                const host = el.getRootNode().host;
                const ht = host ? host.tagName.toLowerCase() : '';
                return el.type === 'date' || /data|date|inicio|inicial|final|fim/.test(r)
                       || ht.includes('datepicker')
                       || /\d{2}\/\d{2}\/\d{4}|dd\/mm/i.test((el.value || '') + (el.placeholder || ''));
            });
            const ehIni = r => /inicio|inicial|\bde\b|start|from/.test(r);
            const ehFim = r => /\bfim\b|final|\bate\b|end|\bto\b/.test(r);
            const ini = datas.find(e => ehIni(rotulo(e))) || datas[0] || null;
            const fim = datas.find(e => e !== ini && ehFim(rotulo(e))) || datas.find(e => e !== ini) || null;
            return {ini, fim, todas: datas};
        }
        function localizarCheckboxesTodos() {
            // inputs checkbox cujo label é "Todos", na ordem da tela (Produto, Local...)
            return todos(document, 'input[type="checkbox"]').filter(el => {
                if (!el.getClientRects().length || el.disabled) return false;
                return /(^| )todos( |$)/.test(rotulo(el));
            });
        }
        function localizarBotao(texto) {
            return todos(document, 'button').filter(visivel)
                .find(b => norm(b.textContent) === texto || norm(b.getAttribute('title')) === texto) || null;
        }
        function localizarBotaoContendo(texto) {
            // ex.: botão do lightning-button-menu "Download" (texto pode vir duplicado p/ acessibilidade)
            return todos(document, 'button').filter(visivel)
                .find(b => norm(b.textContent).includes(texto) || norm(b.getAttribute('title')).includes(texto)) || null;
        }
        function localizarItensMenu() {
            return todos(document, '[role="menuitem"], [role="menuitemradio"], [role="menuitemcheckbox"]').filter(visivel);
        }
        function localizarItemMenu(preferencias) {
            const itens = localizarItensMenu();
            const prefs = String(preferencias || '').split('|').map(norm).filter(Boolean);
            for (const p of prefs) {
                const it = itens.find(i => norm(i.textContent).includes(p) || norm(i.getAttribute('title')).includes(p));
                if (it) return it;
            }
            return null;
        }
        function spinnerAtivo() {
            return todos(document, 'lightning-spinner, .slds-spinner').some(el => el.getClientRects().length > 0);
        }
        function localizarOpcao(candidatos, mesNome, ano) {
            const ops = todos(document, 'lightning-base-combobox-item, [role="option"]').filter(visivel);
            const bate = el => {
                const v = norm(el.getAttribute('data-value')), t = norm(el.textContent);
                return candidatos.includes(v) || candidatos.includes(t)
                       || (t.includes(mesNome) && t.includes(ano))
                       || (v.includes(mesNome) && v.includes(ano));
            };
            return {alvo: ops.find(bate) || null,
                    opcoes: ops.map(o => (o.getAttribute('data-value') || o.textContent).trim()).slice(0, 30)};
        }
    """

    # Detecta qual filtro de período a tela usa: combo (mês) ou datas.
    DETECTAR_PERIODO = r"""
        const combo = localizarCombo();
        if (combo) return {tipo: 'combo', rotulo: rotulo(combo), valor: valorCombo(combo),
                           expandido: combo.getAttribute('aria-expanded')};
        const d = localizarDatas();
        if (d.ini) return {tipo: 'datas', tem_fim: !!d.fim, rotulos: d.todas.map(rotulo),
                           valor_ini: d.ini.value, valor_fim: d.fim ? d.fim.value : null,
                           tipo_input: d.ini.type};
        return {tipo: null, combos_total: todos(document, '[role="combobox"]').length,
                inputs_total: todos(document, 'input').length, pagina: location.pathname};
    """

    # Estado dos checkboxes "Todos", do botão Consultar e do spinner.
    ESTADO_FILTROS = r"""
        const cks = localizarCheckboxesTodos();
        return {todos_total: cks.length, todos_marcados: cks.map(c => c.checked),
                consultar: !!localizarBotao('consultar'), carregando: spinnerAtivo(),
                download: !!localizarBotaoContendo('download'),
                itens_menu: localizarItensMenu().map(i => i.textContent.trim())};
    """

    # Executa uma ação sobre um alvo.

    ACAO = r"""
        const [alvoNome, modo, candidatos, mesNome, ano, valor] = arguments;
        let el = null, extra = {};
        if (alvoNome === 'combo') el = localizarCombo();
        else if (alvoNome === 'opcao') { const r = localizarOpcao(candidatos, mesNome, ano); el = r.alvo; extra.opcoes = r.opcoes; }
        else if (alvoNome === 'data_ini') el = localizarDatas().ini;
        else if (alvoNome === 'data_fim') el = localizarDatas().fim;
        else if (alvoNome === 'todos') { const cks = localizarCheckboxesTodos(); el = cks[Number(valor) || 0] || null; extra.total = cks.length; }
        else if (alvoNome === 'consultar') el = localizarBotao('consultar');
        else if (alvoNome === 'download') el = localizarBotaoContendo('download');
        else if (alvoNome === 'item_menu') { el = localizarItemMenu(valor); extra.itens = localizarItensMenu().map(i => i.textContent.trim()); }
        if (!el) return Object.assign({ok: false, motivo: 'nao encontrado: ' + alvoNome}, extra);

        // Checkbox SLDS: o input real é 1x1 px; o clique vai no quadradinho visível (label).
        let alvoClique = el;
        if (el.type === 'checkbox') {
            const rn = el.getRootNode();
            const lb = el.id && rn.querySelector ? rn.querySelector('label[for="' + el.id + '"]') : null;
            alvoClique = (lb && (lb.querySelector('.slds-checkbox_faux') || lb)) || el;
        }

        if (modo === 'estado') return Object.assign({ok: true, checked: !!el.checked, valor: el.value}, extra);
        alvoClique.scrollIntoView({block: 'center', inline: 'center'});
        if (modo === 'nativo') { el.click(); return Object.assign({ok: true, checked: !!el.checked}, extra); }
        if (modo === 'coords') {
            const r = alvoClique.getBoundingClientRect();
            return Object.assign({ok: true, x: Math.round(r.left + r.width / 2),
                                  y: Math.round(r.top + r.height / 2)}, extra);
        }
        if (modo === 'eventos') {
            const o = {bubbles: true, composed: true, cancelable: true, view: window};
            ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']
                .forEach(t => alvoClique.dispatchEvent(new MouseEvent(t, o)));
            return Object.assign({ok: true}, extra);
        }
        if (modo === 'focar') { el.focus(); return {ok: true}; }
        if (modo === 'set') {
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, valor);
            ['input', 'change'].forEach(t => el.dispatchEvent(new Event(t, {bubbles: true, composed: true})));
            el.dispatchEvent(new FocusEvent('blur', {bubbles: true, composed: true}));
            return {ok: true, valor: el.value};
        }
        return {ok: false, motivo: 'modo invalido'};
    """


# ==============================================================
# FUNÇÕES AUXILIARES GERAIS
# ==============================================================

def normalizar_texto(texto: Any) -> str:
    """Remove acentos, espaços extras e deixa em minúsculas."""
    texto = unicodedata.normalize("NFD", str(texto or ""))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return " ".join(texto.split()).lower()


def normalizar_config_entrada(config: Any) -> dict:
    """Aceita configEntrada como dict, JSON (str) ou objeto."""
    if config is None:
        return {}
    if isinstance(config, dict):
        return config
    if isinstance(config, str):
        resultado = json.loads(config)
        if not isinstance(resultado, dict):
            raise ValueError("configEntrada inválida.")
        return resultado
    return vars(config)


def mes_referencia_atual(hoje: Optional[datetime] = None) -> str:
    """Ex.: 'Dezembro/2026'."""
    hoje = hoje or datetime.now()
    return f"{MESES_PT[hoje.month - 1]}/{hoje.year}"


def interpretar_periodo(periodo: Any = None) -> datetime:
    """Aceita MM/AAAA ou nome do mês/AAAA; vazio usa o mês atual."""
    if periodo is None or (isinstance(periodo, str) and not periodo.strip()):
        return datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    try:
        mes, ano = str(periodo).strip().split("/")
        mes, ano = mes.strip(), ano.strip()
        if len(ano) != 4 or not ano.isascii() or not ano.isdigit():
            raise ValueError
        if mes.isascii() and mes.isdigit() and len(mes) <= 2:
            numero_mes = int(mes)
        else:
            numero_mes = [normalizar_texto(m) for m in MESES_PT].index(
                normalizar_texto(mes)
            ) + 1
        return datetime(int(ano), numero_mes, 1)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"Período inválido: {periodo!r}. Utilize MM/AAAA, ex.: 11/2026."
        ) from exc


def primeiro_e_ultimo_dia_do_mes(hoje: Optional[datetime] = None) -> tuple[datetime, datetime]:
    hoje = hoje or datetime.now()
    ultimo_dia = calendar.monthrange(hoje.year, hoje.month)[1]
    return hoje.replace(day=1), hoje.replace(day=ultimo_dia)


def candidatos_mes(mes_referencia: str) -> tuple[list[str], str, str]:
    """Formatos possíveis do mês de referência num combo (já normalizados)."""
    referencia = interpretar_periodo(mes_referencia)
    mes_nome = MESES_PT[referencia.month - 1]
    brutos = [
        mes_referencia,                           # Dezembro/2026
        f"{mes_nome} {referencia.year}",
        f"{mes_nome} de {referencia.year}",
        f"{mes_nome[:3]}/{referencia.year}",            # Dez/2026
        f"{referencia.month:02d}/{referencia.year}",          # 12/2026
        f"{referencia.month}/{referencia.year}",
        f"{referencia.year}-{referencia.month:02d}",          # 2026-12
        f"{referencia.month:02d}{referencia.year}",
        f"{referencia.year}{referencia.month:02d}",
    ]
    return [normalizar_texto(c) for c in brutos], normalizar_texto(mes_nome), str(referencia.year)


def carregar_credenciais(empresa: str) -> tuple[str, str]:
    if empresa not in CREDENCIAIS_POR_EMPRESA:
        raise ValueError(f"Empresa não configurada: {empresa}")

    chave_user, chave_pwd = CREDENCIAIS_POR_EMPRESA[empresa]
    credentials = CredentialsManager()
    user = credentials.get_by_key(chave_user)
    password = credentials.get_by_key(chave_pwd)

    if not user or not password:
        raise ValueError(f"Credenciais não localizadas para {empresa}")
    return user, password


def retorno_sucesso(mensagem: str) -> RpaRetornoProcessoDTO:
    console.print(f"[SUCESSO] {mensagem}")
    return RpaRetornoProcessoDTO(
        sucesso=True,
        retorno=mensagem,
        status=RpaHistoricoStatusEnum.Sucesso,
    )


def retorno_erro(mensagem: str) -> RpaRetornoProcessoDTO:
    console.print(f"[ERRO] {mensagem}")
    return RpaRetornoProcessoDTO(
        sucesso=False,
        retorno=mensagem,
        status=RpaHistoricoStatusEnum.Falha,
        tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)],
    )


# ==============================================================
# AUXILIARES DO NAVEGADOR (elementos comuns, fora de Shadow DOM)
# ==============================================================

class Navegador:
    """Abertura do Chrome e ações básicas por XPath."""

    def __init__(self, pasta_download: Path):
        self.driver: Optional[webdriver.Chrome] = None
        self.pasta_download = Path(pasta_download)

    def abrir(self) -> webdriver.Chrome:
        console.print("[CHROME] Inicializando navegador...")
        options = webdriver.ChromeOptions()
        options.add_argument("--lang=pt-BR")
        options.add_argument("--log-level=3")
        options.add_argument("--start-maximized")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])

        # Downloads automáticos na pasta do robô, sem perguntar onde salvar
        self.pasta_download.mkdir(parents=True, exist_ok=True)
        options.add_experimental_option("prefs", {
            "download.default_directory": str(self.pasta_download.resolve()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        })

        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options,
        )
        return self.driver

    def fechar(self):
        if self.driver:
            self.driver.quit()
            self.driver = None

    def clicar(self, xpath: str, timeout: int = 30):
        def tentar_clicar(driver):
            try:
                elemento = driver.find_element(By.XPATH, xpath)
                if elemento.is_displayed() and elemento.is_enabled():
                    elemento.click()
                    return True
                return False
            except (
                StaleElementReferenceException,
                NoSuchElementException,
                ElementClickInterceptedException,
            ):
                return False

        WebDriverWait(self.driver, timeout, poll_frequency=0.5).until(
            tentar_clicar, message=f"Não foi possível clicar no XPath: {xpath}"
        )
        console.print(f"[CLIQUE][OK] {xpath}")

    def inserir_texto(self, xpath: str, texto: str, timeout: int = 30, limpar: bool = True):
        elemento = WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, xpath))
        )
        elemento.click()
        if limpar:
            elemento.clear()
        elemento.send_keys(str(texto))

    def arquivos_baixados(self) -> set[Path]:
        return {p for p in self.pasta_download.iterdir() if p.is_file()}

    async def aguardar_novo_download(self, antes: set[Path], timeout: int = 180) -> Path:
        """Aguarda um CSV novo, não vazio, com tamanho estável."""
        limite = time.monotonic() + timeout
        tamanhos = {}
        temporarios = {".crdownload", ".tmp", ".part"}
        while time.monotonic() < limite:
            novos = self.arquivos_baixados() - antes
            em_andamento = any(p.suffix.lower() in temporarios for p in novos)
            csvs = [p for p in novos if p.suffix.lower() == ".csv"]
            outros = [p.name for p in novos if p.suffix.lower() not in temporarios | {".csv"}]
            if not em_andamento:
                if len(csvs) > 1:
                    raise RuntimeError(f"Mais de um CSV novo encontrado: {csvs}. Arquivos mantidos.")
                for arquivo in csvs:
                    try:
                        stat = arquivo.stat()
                        assinatura = (stat.st_size, stat.st_mtime_ns)
                        if stat.st_size > 0 and tamanhos.get(arquivo) == assinatura:
                            return arquivo
                        tamanhos[arquivo] = assinatura
                    except FileNotFoundError:
                        tamanhos.pop(arquivo, None)
                if outros and not csvs:
                    console.print(f"[DOWNLOAD] Arquivos não CSV detectados: {outros}", markup=False)
            else:
                tamanhos.clear()
            await asyncio.sleep(1)
        raise TimeoutException(
            f"Nenhum CSV novo e completo em {timeout}s na pasta {self.pasta_download}"
        )

    def aguardar_caminho(self, sufixo: str, timeout: int = 60):
        """Espera a URL atual terminar com o caminho informado."""
        WebDriverWait(self.driver, timeout).until(
            lambda d: urlparse(d.current_url).path.rstrip("/").endswith(sufixo)
        )


# ==============================================================
# AUXILIARES LWC (elementos dentro de Shadow DOM)
# ==============================================================

class LwcHelper:
    """Interação com componentes Salesforce LWC sem guardar WebElement."""

    def __init__(self, driver: webdriver.Chrome, mes_referencia: str):
        self.driver = driver
        self.mes_referencia = mes_referencia

    # --- execução de JS -------------------------------------------------

    def executar(self, corpo: str, *args, tentativas: int = 5) -> Any:
        """Executa o script com BASE + LOCALIZAR. Re-tenta se o LWC re-renderizar."""
        ultimo_erro = None
        for _ in range(tentativas):
            try:
                return self.driver.execute_script(
                    ScriptsLwc.BASE + ScriptsLwc.LOCALIZAR + corpo, *args
                )
            except (StaleElementReferenceException, JavascriptException) as exc:
                ultimo_erro = exc
                time.sleep(0.7)
        raise ultimo_erro

    def detectar_periodo(self) -> dict:
        return self.executar(ScriptsLwc.DETECTAR_PERIODO) or {}

    def acao(self, alvo: str, modo: str, valor: Optional[str] = None) -> dict:
        candidatos, mes_nome, ano = candidatos_mes(self.mes_referencia)
        return self.executar(ScriptsLwc.ACAO, alvo, modo, candidatos, mes_nome, ano, valor) or {}

    # --- mouse / teclado reais -----------------------------------------

    def clicar(self, alvo: str) -> dict:
        """Clique real nas coordenadas do alvo; se falhar, eventos via JS."""
        res = self.acao(alvo, "coords")
        if not res.get("ok"):
            return res
        worker_sleep(0.3)                  # deixa o scrollIntoView assentar
        res = self.acao(alvo, "coords")
        if not res.get("ok"):
            return res
        try:
            acoes = ActionBuilder(self.driver)
            acoes.pointer_action.move_to_location(res["x"], res["y"])
            acoes.pointer_action.click()
            acoes.perform()
        except Exception as exc:
            console.print(f"[LWC] Clique real falhou ({type(exc).__name__}), usando eventos JS.")
            res = self.acao(alvo, "eventos")
        return res

    def digitar_no_foco(self, texto: str):
        """Limpa o campo focado, digita o texto e sai com TAB."""
        (ActionChains(self.driver)
            .key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL)
            .send_keys(Keys.DELETE)
            .send_keys(texto)
            .send_keys(Keys.TAB)
            .perform())

    def pressionar_esc(self):
        ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()

    # --- combo de período -----------------------------------------------

    def periodo_selecionado(self, valor_combo: Any) -> bool:
        candidatos, mes_nome, ano = candidatos_mes(self.mes_referencia)
        v = normalizar_texto(valor_combo)
        return v in candidatos or (mes_nome in v and ano in v)

    def selecionar_mes_no_combo(self, timeout: int = 60) -> bool:
        if self.periodo_selecionado(self.detectar_periodo().get("valor")):
            console.print(f"[LWC] Período já estava em {self.mes_referencia}.")
            return True

        limite = time.time() + timeout
        ultimas_opcoes = None

        while time.time() < limite:
            info = self.detectar_periodo()
            if info.get("tipo") != "combo":
                time.sleep(0.5)
                continue

            # 1. Abre o dropdown (só se estiver fechado)
            if info.get("expandido") != "true":
                console.print(f"[LWC] Abrindo dropdown '{info.get('rotulo')}'...")
                self.clicar("combo")
                time.sleep(1)

            # 2. Procura a opção do mês
            res = self.acao("opcao", "coords")
            if res.get("opcoes") != ultimas_opcoes:
                ultimas_opcoes = res.get("opcoes")
                console.print(f"[LWC] Opções visíveis: {ultimas_opcoes}", markup=False)

            if res.get("ok"):
                console.print(f"[LWC] Selecionando {self.mes_referencia}...")
                self.clicar("opcao")
                time.sleep(1.5)
                if self.periodo_selecionado(self.detectar_periodo().get("valor")):
                    return True

                # Fallback: eventos JS direto na opção, se ainda visível
                if self.acao("opcao", "eventos").get("ok"):
                    time.sleep(1.5)
                    if self.periodo_selecionado(self.detectar_periodo().get("valor")):
                        return True

                console.print(
                    f"[LWC] Valor após clique: {self.detectar_periodo().get('valor')}",
                    markup=False,
                )

            time.sleep(1)

        raise TimeoutException(
            f"Não foi possível selecionar {self.mes_referencia} no combo de período. "
            f"Últimas opções vistas: {ultimas_opcoes}"
        )

    # --- campos de data -------------------------------------------------

    def ler_data(self, alvo: str) -> str:
        info = self.detectar_periodo()
        chave = "valor_ini" if alvo == "data_ini" else "valor_fim"
        return info.get(chave) or ""

    def preencher_data(self, alvo: str, data: datetime, tipo_input: str) -> str:
        texto = data.strftime("%d/%m/%Y")
        iso = data.strftime("%Y-%m-%d")

        # 1. Clica, foca e digita (input type=date nativo aceita ddmmaaaa)
        self.clicar(alvo)
        self.acao(alvo, "focar")
        time.sleep(0.3)
        self.digitar_no_foco(texto.replace("/", "") if tipo_input == "date" else texto)
        time.sleep(0.7)

        # 2. Se não pegou, força via JS
        valor = self.ler_data(alvo)
        if texto not in valor and iso not in valor:
            console.print(f"[LWC] Digitação não pegou ('{valor}'), forçando via JS...")
            self.acao(alvo, "set", iso if tipo_input == "date" else texto)
            time.sleep(0.7)
            valor = self.ler_data(alvo)

        self.pressionar_esc()            # fecha o calendário, se ficou aberto
        return valor

    # --- checkboxes "Todos" --------------------------------------------

    def estado_filtros(self) -> dict:
        return self.executar(ScriptsLwc.ESTADO_FILTROS) or {}

    def aguardar_checkboxes_todos(self, quantidade: int, timeout: int = 60) -> dict:
        ultimo: dict = {}

        def prontos(_):
            nonlocal ultimo
            ultimo = self.estado_filtros()
            return ultimo if ultimo.get("todos_total", 0) >= quantidade else False

        try:
            return WebDriverWait(self.driver, timeout, poll_frequency=1).until(prontos)
        except TimeoutException as exc:
            raise TimeoutException(
                f"Esperava {quantidade} checkbox(es) 'Todos'. Diagnóstico: {ultimo}"
            ) from exc

    def marcar_checkbox_todos(self, indice: int, tentativas: int = 3) -> bool:
        """Marca o checkbox 'Todos' de índice informado (0 = primeiro na tela)."""
        indice_str = str(indice)
        for tentativa in range(1, tentativas + 1):
            if self.acao("todos", "estado", indice_str).get("checked"):
                return True

            # 1ª tentativa: clique real no quadradinho; depois: click() nativo do input
            if tentativa == 1:
                self.clicar_indice("todos", indice_str)
            else:
                self.acao("todos", "nativo", indice_str)
            time.sleep(1)

            if self.acao("todos", "estado", indice_str).get("checked"):
                return True
            console.print(f"[LWC] 'Todos' #{indice + 1} ainda desmarcado (tentativa {tentativa}).")

        raise RuntimeError(f"Não foi possível marcar o checkbox 'Todos' #{indice + 1}.")

    def clicar_indice(self, alvo: str, valor: str) -> dict:
        """Igual a clicar(), mas para alvos que precisam de parâmetro (ex.: índice)."""
        candidatos, mes_nome, ano = candidatos_mes(self.mes_referencia)
        res = self.executar(ScriptsLwc.ACAO, alvo, "coords", candidatos, mes_nome, ano, valor) or {}
        if not res.get("ok"):
            return res
        time.sleep(0.3)
        res = self.executar(ScriptsLwc.ACAO, alvo, "coords", candidatos, mes_nome, ano, valor) or {}
        try:
            acoes = ActionBuilder(self.driver)
            acoes.pointer_action.move_to_location(res["x"], res["y"])
            acoes.pointer_action.click()
            acoes.perform()
        except Exception as exc:
            console.print(f"[LWC] Clique real falhou ({type(exc).__name__}), usando eventos JS.")
            res = self.executar(ScriptsLwc.ACAO, alvo, "eventos", candidatos, mes_nome, ano, valor) or {}
        return res

    # --- botão Download --------------------------------------------------

    def aguardar_botao_download(self, timeout: int = 180) -> dict:
        ultimo: dict = {}

        def visivel(_):
            nonlocal ultimo
            estado = self.estado_filtros()
            if estado != ultimo:
                console.print(f"[LWC] Estado da tela: {estado}", markup=False)
            ultimo = estado
            return estado if estado.get("download") and not estado.get("carregando") else False

        try:
            return WebDriverWait(self.driver, timeout, poll_frequency=1).until(visivel)
        except TimeoutException as exc:
            raise TimeoutException(
                f"Botão Download não apareceu em {timeout}s. Diagnóstico: {ultimo}"
            ) from exc

    def escolher_item_menu(self, preferencias: list[str], timeout: int = 10) -> Optional[str]:
        """Se o Download abriu um menu, clica na opção preferida. Devolve o texto clicado."""
        valor = "|".join(preferencias)
        limite = time.time() + timeout
        while time.time() < limite:
            res = self.acao("item_menu", "estado", valor)
            if res.get("ok"):
                console.print(f"[LWC] Opções do menu Download: {res.get('itens')}", markup=False)
                self.clicar_indice("item_menu", valor)
                return ", ".join(res.get("itens") or [])
            time.sleep(0.5)
        itens = self.estado_filtros().get("itens_menu") or []
        if itens:
            raise RuntimeError(f"Menu Download sem opção CSV: {itens}")
        return None   # não abriu menu: o próprio botão já iniciou o download

    # --- carregamento ---------------------------------------------------

    def aguardar_carregamento(self, timeout: int = 120):
        """Espera o spinner do Salesforce aparecer (se aparecer) e sumir."""
        time.sleep(1.5)
        WebDriverWait(self.driver, timeout, poll_frequency=1).until(
            lambda _: not self.estado_filtros().get("carregando"),
            message="A consulta não terminou de carregar (spinner ainda visível).",
        )

    def aguardar_filtro_periodo(self, timeout: int = 60) -> dict:
        """Espera o filtro de período (combo ou datas) ser renderizado."""
        ultimo: dict = {}

        def filtro_pronto(_):
            nonlocal ultimo
            try:
                ultimo = self.detectar_periodo()
            except (StaleElementReferenceException, JavascriptException) as exc:
                ultimo = {"erro": type(exc).__name__}
                return False
            return ultimo if ultimo.get("tipo") else False

        try:
            return WebDriverWait(self.driver, timeout, poll_frequency=1).until(filtro_pronto)
        except TimeoutException as exc:
            raise TimeoutException(
                f"Filtro de período não encontrado. Diagnóstico: {ultimo}"
            ) from exc


# ==============================================================
# ROBÔ
# ==============================================================

class ExtracaoCotaNex:

    def __init__(self, task: RpaProcessoEntradaDTO):
        self.task = task
        self.config_entrada = normalizar_config_entrada(getattr(task, "configEntrada", {}) or {})
        self.empresa = str(self.config_entrada.get("empresa") or "").strip().upper()
        self.data_referencia = interpretar_periodo(self.config_entrada.get("periodo"))
        self.mes_referencia = mes_referencia_atual(self.data_referencia)
        self.user, self.password = carregar_credenciais(self.empresa)

        self.pasta_download = Path(
            self.config_entrada.get("pasta_download") or PASTA_DOWNLOAD_PADRAO
        )
        self.arquivo_baixado: Optional[Path] = None
        self.arquivo_enviado: Optional[str] = None

        self.navegador = Navegador(self.pasta_download)
        self.lwc: Optional[LwcHelper] = None

        console.print(f"[INIT] Mês de referência: {self.mes_referencia}")
        console.print(f"[INIT] Extração COTA {self.empresa} inicializada.")

    @property
    def driver(self) -> Optional[webdriver.Chrome]:
        return self.navegador.driver

    # ----------------------------------------------------------
    # ETAPA 1 - ABRIR NAVEGADOR E ACESSAR PORTAL
    # ----------------------------------------------------------

    async def etapa_abrir_portal(self):
        self.navegador.abrir()
        self.lwc = LwcHelper(self.driver, self.mes_referencia)

        console.print("[PORTAL] Acessando portal Petrobras...")
        self.driver.get(BASE_URL)
        await worker_sleep(3)

    # ----------------------------------------------------------
    # ETAPA 2 - LOGIN
    # ----------------------------------------------------------

    async def etapa_login(self):
        console.print(f"[LOGIN] Iniciando login da empresa {self.empresa}")

        # O portal às vezes não termina de montar a página inicial e o "Entrar"
        # nunca aparece. Recarrega o portal e tenta de novo antes de dar falha.
        for tentativa in range(1, TENTATIVAS_ENTRAR + 1):
            console.print(f"[LOGIN] Clicando no botão Entrar (tentativa {tentativa})...")
            try:
                self.navegador.clicar(Seletores.BUTTON_ENTRAR, timeout=40)
                break
            except TimeoutException:
                if tentativa == TENTATIVAS_ENTRAR:
                    raise
                console.print("[LOGIN] Botão Entrar não apareceu. Recarregando o portal...")
                self.driver.get(BASE_URL)
                await worker_sleep(5)
        await worker_sleep(2)

        console.print("[LOGIN] Clicando no botão Novo Login...")
        self.navegador.clicar(Seletores.BUTTON_NOVO_LOGIN, timeout=60)
        await worker_sleep(3)

        console.print("[LOGIN] Inserindo usuário...")
        self.navegador.inserir_texto(Seletores.LOGIN_USER, self.user, timeout=60)
        await worker_sleep(1)

        console.print("[LOGIN] Inserindo senha...")
        self.navegador.inserir_texto(Seletores.LOGIN_PWD, self.password, timeout=60)
        await worker_sleep(1)

        console.print("[LOGIN] Confirmando login...")
        self.navegador.clicar(Seletores.LOGIN_BUTTON)

        console.print("[LOGIN] Aguardando redirecionamento...")
        WebDriverWait(self.driver, 60).until(
            lambda d: urlparse(d.current_url).hostname == HOST_PORTAL
        )
        await worker_sleep(5)

        url_atual = self.driver.current_url.lower()
        if "errorcode=csrf" in url_atual:
            raise RuntimeError("Cookie CSRF não encontrado.")
        if "error-sso-azure" in url_atual:
            raise RuntimeError("Falha na autenticação SSO.")

        console.print("[LOGIN][OK] Login realizado.")

    # ----------------------------------------------------------
    # ETAPA 3 - ABRIR EXTRATO DE COTA
    # ----------------------------------------------------------

    async def etapa_abrir_extrato(self):
        console.print("[EXTRATO] Acessando tela Extrato de Cota...")
        self.driver.switch_to.default_content()

        try:
            self.navegador.clicar(Seletores.BUTTON_EXTRATO_COTA, timeout=15)
        except TimeoutException:
            console.print("[EXTRATO] Link não encontrado no menu, navegando pela URL...")
            self.driver.get(BASE_URL + Seletores.PATH_EXTRATO_COTA)

        self.navegador.aguardar_caminho("/extrato-de-cota")
        console.print("[EXTRATO][OK] Tela aberta.")

    # ----------------------------------------------------------
    # ETAPA 4 - SELECIONAR PERÍODO (CONFIGURADO OU ATUAL)
    # ----------------------------------------------------------

    async def etapa_selecionar_periodo(self):
        info = self.lwc.aguardar_filtro_periodo()
        console.print(f"[PERIODO] Filtro detectado: {info}", markup=False)

        if info["tipo"] == "combo":
            self.lwc.selecionar_mes_no_combo()
        else:
            self._preencher_datas_do_mes(info)

        console.print(f"[PERIODO][OK] Período selecionado: {self.mes_referencia}")

    def _preencher_datas_do_mes(self, info: dict):
        data_ini, data_fim = primeiro_e_ultimo_dia_do_mes(self.data_referencia)

        console.print(f"[PERIODO] Campos de data: {info.get('rotulos')}", markup=False)
        tipo_input = info.get("tipo_input") or ""

        valor = self.lwc.preencher_data("data_ini", data_ini, tipo_input)
        console.print(f"[PERIODO] Data inicial = {valor}")

        if info.get("tem_fim"):
            valor = self.lwc.preencher_data("data_fim", data_fim, tipo_input)
            console.print(f"[PERIODO] Data final = {valor}")

    # ----------------------------------------------------------
    # ETAPA 5 - MARCAR "TODOS" (PRODUTO E LOCAL)
    # ----------------------------------------------------------

    async def etapa_marcar_todos(self):
        quantidade = 2   # 1º = Produto, 2º = Local
        estado = self.lwc.aguardar_checkboxes_todos(quantidade)
        console.print(f"[FILTROS] Checkboxes 'Todos' encontrados: {estado}", markup=False)

        for indice, nome in enumerate(["Produto", "Local"][:quantidade]):
            console.print(f"[FILTROS] Marcando 'Todos' de {nome}...")
            self.lwc.marcar_checkbox_todos(indice)
            console.print(f"[FILTROS][OK] 'Todos' de {nome} marcado.")

        estado = self.lwc.estado_filtros()
        if not all(estado.get("todos_marcados", [])[:quantidade]):
            raise RuntimeError(f"Checkboxes 'Todos' não ficaram marcados: {estado}")

    # ----------------------------------------------------------
    # ETAPA 6 - CONSULTAR
    # ----------------------------------------------------------

    async def etapa_consultar(self):
        console.print("[CONSULTA] Clicando em Consultar...")
        res = self.lwc.clicar("consultar")
        if not res.get("ok"):
            raise RuntimeError(f"Botão Consultar não encontrado: {res}")

        console.print("[CONSULTA] Aguardando resultado...")
        self.lwc.aguardar_carregamento()
        console.print("[CONSULTA][OK] Consulta concluída.")

    # ----------------------------------------------------------
    # ETAPA 7 - DOWNLOAD
    # ----------------------------------------------------------

    async def etapa_download(self):
        console.print("[DOWNLOAD] Aguardando botão Download aparecer...")
        self.lwc.aguardar_botao_download()

        antes = self.navegador.arquivos_baixados()

        console.print("[DOWNLOAD] Clicando em Download...")
        res = self.lwc.clicar("download")
        if not res.get("ok"):
            raise RuntimeError(f"Botão Download não encontrado: {res}")
        time.sleep(1)

        # O botão é um lightning-button-menu: pode abrir uma lista de formatos
        itens = self.lwc.escolher_item_menu(PREFERENCIA_FORMATO_DOWNLOAD)
        if itens:
            console.print(f"[DOWNLOAD] Opção escolhida no menu (opções: {itens}).", markup=False)

        console.print(f"[DOWNLOAD] Aguardando arquivo em {self.pasta_download}...")
        self.arquivo_baixado = await self.navegador.aguardar_novo_download(antes)
        console.print(f"[DOWNLOAD][OK] Arquivo baixado: {self.arquivo_baixado}")

    # ----------------------------------------------------------
    # ETAPA 8 - ENVIAR AO DATALAKE
    # ----------------------------------------------------------

    async def etapa_enviar_datalake(self):
        if not self.arquivo_baixado:
            raise RuntimeError("Nenhum arquivo baixado para enviar ao datalake.")

        caminho_arquivo = self.arquivo_baixado
        if caminho_arquivo.suffix.lower() != ".csv":
            raise RuntimeError(f"Arquivo não é CSV: {caminho_arquivo.name}")

        file_bytes = caminho_arquivo.read_bytes()
        if not file_bytes.strip():
            raise RuntimeError(f"CSV vazio: {caminho_arquivo}")

        # Nome dinâmico, sem espaços ou parênteses, mantendo a extensão CSV.
        agora = datetime.now()
        nome_arquivo = (
            f"extrato_cota_{self.empresa.lower()}_"
            f"{agora.strftime('%Y%m%d_%H%M%S')}.csv"
        )
        ext = "csv"

        console.print(f"[DATALAKE] Arquivo original: {caminho_arquivo.name}", markup=False)
        console.print(
            f"[DATALAKE] Enviando | directory={DATALAKE_DIRECTORY} | "
            f"filename={nome_arquivo} | extension={ext} | bytes={len(file_bytes)}",
            markup=False,
        )
        try:
            resultado = await send_file_to_datalake(
                directory=DATALAKE_DIRECTORY,
                file=file_bytes,
                filename=nome_arquivo,
                file_extension=ext,
            )
            # O serviço compartilhado retorna None no sucesso e DTO na falha.
            if resultado is not None and not getattr(resultado, "sucesso", False):
                raise RuntimeError(getattr(resultado, "retorno", str(resultado)))
        except Exception as e:
            # Preserva o erro HTTP original mesmo quando o serviço falha ao tratá-lo.
            erro = e
            detalhes = []
            vistos = set()
            while erro is not None and id(erro) not in vistos:
                vistos.add(id(erro))
                detalhes.append(f"{type(erro).__name__}: {erro}")
                erro = erro.__cause__ or erro.__context__
            raise RuntimeError(
                f"Erro ao enviar CSV ao datalake: {' | '.join(detalhes)} "
                f"- Arquivo mantido em {caminho_arquivo}"
            ) from e

        self.arquivo_enviado = nome_arquivo
        console.print(f"[DATALAKE][OK] CSV enviado: {nome_arquivo}", markup=False)
        try:
            caminho_arquivo.unlink()
            console.print(f"[DOWNLOAD][OK] Arquivo local removido: {caminho_arquivo}", markup=False)
        except OSError as e:
            console.print(
                f"[DOWNLOAD][AVISO] CSV enviado, mas não foi possível remover o arquivo local: {e}",
                markup=False,
            )
    
    # ----------------------------------------------------------
    # FLUXO PRINCIPAL
    # ----------------------------------------------------------

    async def iniciar(self) -> RpaRetornoProcessoDTO:
        etapas = [
            ("ABRIR_PORTAL", self.etapa_abrir_portal),
            ("LOGIN", self.etapa_login),
            ("ABRIR_EXTRATO", self.etapa_abrir_extrato),
            ("SELECIONAR_PERIODO", self.etapa_selecionar_periodo),
            ("MARCAR_TODOS", self.etapa_marcar_todos),
            ("CONSULTAR", self.etapa_consultar),
            ("DOWNLOAD", self.etapa_download),
            ("ENVIAR_DATALAKE", self.etapa_enviar_datalake),
            # Próximas etapas entram aqui
        ]

        etapa_atual = "INIT"
        try:
            for nome, executar in etapas:
                etapa_atual = nome
                console.print(f"\n[ETAPA] {nome}")
                await executar()

            return retorno_sucesso(
                f"Extrato de cota de {self.empresa} - {self.mes_referencia} "
                f"enviado ao datalake: {DATALAKE_DIRECTORY}/{self.arquivo_enviado}"
            )

        except Exception as e:
            tb = traceback.format_exc()
            await self.enviar_print_navegador(f"Falha na etapa {etapa_atual}")
            return retorno_erro(f"Falha na etapa {etapa_atual}: {e}\n{tb}")

    async def enviar_print_navegador(self, descricao: str) -> None:
        """Print da página antes de fechar o Chrome. O print que o worker tira
        depois da falha pega a tela já sem o navegador."""
        uuid_historico = getattr(self.task, "historico_id", None)
        if not self.driver or not uuid_historico:
            return
        try:
            imagem = self.driver.get_screenshot_as_png()
            await capture_and_send_screenshot(uuid_historico, descricao, imagem=imagem)
        except Exception as e:
            console.print(f"[PRINT] Não foi possível enviar o print do navegador: {e}")


# ==============================================================
# EXECUÇÃO DO ROBÔ
# ==============================================================

async def extracao_cota_nex(task: RpaProcessoEntradaDTO) -> RpaRetornoProcessoDTO:
    console.print("[MAIN] Iniciando extração de cotas.")
    bot = None

    try:
        bot = ExtracaoCotaNex(task)
        return await bot.iniciar()

    except Exception as e:
        console.print(traceback.format_exc())
        return RpaRetornoProcessoDTO(
            sucesso=False,
            retorno=f"Erro geral na extração de cotas: {e}",
            status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)],
        )

    finally:
        # Finalizar o robô.
        if bot:
            bot.navegador.fechar()
        console.print("[MAIN] Fim do processo.")
