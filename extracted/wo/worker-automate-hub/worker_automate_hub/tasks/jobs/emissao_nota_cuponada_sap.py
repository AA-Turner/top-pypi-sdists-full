# -*- coding: utf-8 -*-

import os
import sys
import re
import json
import time
import traceback
import unicodedata
from datetime import datetime
from typing import Optional, List
import asyncio

from rich.console import Console
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    NoSuchElementException,
    ElementClickInterceptedException,
)
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from worker_automate_hub.utils.credentials_manager import CredentialsManager

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from worker_automate_hub.models.dto.rpa_processo_entrada_dto import (
    RpaProcessoEntradaDTO,
)

from worker_automate_hub.api.client import get_config_by_name
from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum, RpaRetornoProcessoDTO, RpaTagDTO, RpaTagEnum,
)
from worker_automate_hub.models.dto.rpa_sap_dto import RpaProcessoSapDTO
from worker_automate_hub.utils.util import worker_sleep, kill_all_emsys

console = Console()


class FalhaNegocioSAP(Exception):
    pass


class FalhaNegocioDescartadoSAP(Exception):
    pass


class EmissaoNotaCuponadaSAP:
    HASH_INICIAL = 'Z_NFC-manage'
    X_CLIENT = "//input[@id='CLIENT_FIELD-inner']"
    X_LOGIN_INPUTS = 'loginInputField'
    X_LOGIN_BUTTON = 'LOGIN_SUBMIT_BLOCK'
    X_IFRAME_NFC = "//iframe[@name='application-Z_NFC-manage-iframe']"
    X_BOTAO_EXECUTAR = (
        "//*[self::button or self::a or @role='button' or contains(@class,'Button')]"
        "[normalize-space(.)='Executar' or @title='Executar' or @aria-label='Executar']"
        " | //*[normalize-space(.)='Executar']/ancestor::*"
        "[self::button or self::a or @role='button'][1]"
    )
    X_BOTAO_CRIAR_NOTA = (
        "//*[self::button or self::a or @role='button' "
        "or contains(@class,'Button') or contains(@class,'urBtn')]"
        "[normalize-space(.)='Criar Nota Fiscal Cuponada' "
        "or @title='Criar Nota Fiscal Cuponada' "
        "or @aria-label='Criar Nota Fiscal Cuponada' "
        "or contains(@lsdata,'Criar Nota Fiscal Cuponada')]"
    )
    X_CAMPO_BP_NF = "//input[@title='Código do BP da NF:']"
    X_BOTAO_AVANCAR = (
        "//*[self::button or self::a or @role='button' or contains(@class,'Button')]"
        "[contains(translate(normalize-space(.),"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
        "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),'avançar') "
        "or contains(translate(normalize-space(.),"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'avancar')]"
    )
    X_BOTAO_AVANCAR_LISTA_CUPONS = (
        "//div[@role='button' and (@title='Avançar (Entrada)' "
        "or @aria-label='Avançar (Entrada)' or @aria-label='Avançar')]"
    )
    # Novos seletores: são candidatos; os atributos efetivos devem ser validados no SAP.
    X_BOTAO_EXIBIR_LOG = (
        "//*[self::button or self::a or @role='button' "
        "or contains(@class,'Button') or contains(@class,'urBtn')]"
        "[contains(translate(normalize-space(.),"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'exibir log') "
        "or contains(translate(@title,"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'exibir log') "
        "or contains(translate(@aria-label,"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'exibir log') "
        "or contains(translate(@lsdata,"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'exibir log')]"
        " | //*[normalize-space(.)='Exibir Log']/ancestor::*"
        "[self::button or self::a or @role='button'][1]"
    )
    X_DIALOGOS_LOG = (
        "//*[@role='dialog' or contains(@class,'sapMDialog') "
        "or contains(@class,'urPW') or contains(@class,'sapUiPopup') "
        "or contains(@class,'lsPopup') or contains(@class,'urPopup')]"
    )
    PADRAO_NF_CRIADA = re.compile(r'nota\s+fiscal\s+(\d+)\s+criada\b', re.IGNORECASE)

    def __init__(self, task: RpaProcessoSapDTO, base_url: str):
        self.task = task
        self.config_entrada = self.normalizar_config_entrada(getattr(task, 'configEntrada', {}) or {})
        self.base_url = str(base_url or '').split('#')[0] + '#' + self.HASH_INICIAL
        credenciais = CredentialsManager()
        self.user = credenciais.get_by_key('SAP_USER_DRC')
        self.password = credenciais.get_by_key('SAP_PASSWORD_DRC')
        self.filial = self.get_config_value('filial')
        self.codigo_cupom = self.get_config_value('codigoCupom')
        self.codigo_cliente = self.get_config_value('codigoCliente')
        self.codigo_empresa = self.get_config_value('codigoEmpresa')
        self.identificador = self.get_config_value('identificador')
        self.valor_montante = self.get_config_value('valorMontante')
        self.data_lancamento = self.get_config_value('dataLancamento')
        self.data_compensacao = self.get_config_value('dataCompensacao')
        self.driver: Optional[webdriver.Chrome] = None
        self.numero_nota_fiscal: Optional[str] = None
        self.ultima_mensagem_status_sap: Optional[str] = None
        self._log_historico_aberto = False
        self._tipo_retorno_historico = None
        console.print('[INIT] EmissaoNotaCuponadaSAP inicializado.')
        console.print(f'[INIT] URL SAP: {self.base_url}')
        console.print(f"[INIT] Usuário SAP carregado? {'SIM' if self.user else 'NÃO'}")
        for campo in ('filial', 'codigo_cupom', 'codigo_cliente', 'codigo_empresa',
                      'identificador', 'valor_montante', 'data_lancamento', 'data_compensacao'):
            console.print(f'[INIT] {campo}={getattr(self, campo)}')

    def normalizar_config_entrada(self, config):
        if config is None:
            return {}
        if isinstance(config, dict):
            return config
        if isinstance(config, str):
            texto = config.strip()
            if not texto:
                return {}
            try:
                data = json.loads(texto)
            except Exception as e:
                raise RuntimeError(f'configEntrada veio como string, mas não é JSON válido: {e}') from e
            if not isinstance(data, dict):
                raise RuntimeError('configEntrada JSON precisa ser um objeto.')
            return data
        try:
            return vars(config)
        except Exception:
            return {}

    def get_config_value(self, chave: str, default=None):
        return self.config_entrada.get(chave, default)

    def retorno_sucesso(self, status_retorno: str) -> RpaRetornoProcessoDTO:
        console.print(f'\n[RESULTADO][SUCESSO] {status_retorno}\n')
        return RpaRetornoProcessoDTO(sucesso=True, retorno=status_retorno,
                                    status=RpaHistoricoStatusEnum.Sucesso)

    def retorno_falha_negocio(self, status_retorno: str) -> RpaRetornoProcessoDTO:
        mensagem = ('Ocorreu uma falha ao tentar criar a Nota Fiscal Cuponada, '
                    f'status retornado : {status_retorno}')
        console.print(f'\n[RESULTADO][FALHA_NEGOCIO] {mensagem}\n')
        return RpaRetornoProcessoDTO(
            sucesso=False, retorno=mensagem, status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Negocio)])

    def retorno_descartado(self, status_retorno: str) -> RpaRetornoProcessoDTO:
        mensagem = ('Ocorreu uma falha ao tentar criar a Nota Fiscal Cuponada, '
                    f'status retornado : {status_retorno}')
        console.print(f'\n[RESULTADO][DESCARTADO] {mensagem}\n')
        return RpaRetornoProcessoDTO(
            sucesso=False, retorno=mensagem, status=RpaHistoricoStatusEnum.Descartado,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Negocio)])

    def retorno_erro(self, status_retorno: str) -> RpaRetornoProcessoDTO:
        mensagem = ('Ocorreu uma falha técnica ao tentar criar a Nota Fiscal Cuponada, '
                    f'status retornado : {status_retorno}')
        console.print(f'\n[RESULTADO][ERRO_TECNICO] {mensagem}\n')
        return RpaRetornoProcessoDTO(
            sucesso=False, retorno=mensagem, status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)])

    async def iniciar(self) -> RpaRetornoProcessoDTO:
        step = 'INIT'
        try:
            step = 'VALIDAR_CONFIG'
            self.validar_config()
            step = 'ABRIR_CHROME'
            self.abrir_chrome()
            step = 'ACESSAR_SAP_Z_NFC'
            console.print(f'[SAP] URL solicitada: {self.base_url}')
            self.driver.get(self.base_url)
            await worker_sleep(3)
            console.print(f'[SAP] URL antes do login: {self.driver.current_url}')
            step = 'LOGIN'
            if not await self.login():
                return self.retorno_erro('Falha ao realizar login no SAP.')
            console.print(f'[SAP] URL após login: {self.driver.current_url}')
            console.print(f'[SAP] Título após login: {self.driver.title}')
            step = 'AGUARDAR_Z_NFC'
            await self.garantir_rotina_nfc()
            step = 'PREENCHER_PARAMETROS'
            await self.preencher_parametros()
            step = 'EXECUTAR_CONSULTA'
            await self.clicar_executar_consulta()
            step = 'TRATAR_LISTA_CUPONS_DUPLICADOS'
            await self.tratar_lista_cupons_duplicados()
            # Consulta preventiva ao histórico antes da emissão.
            step = 'EXIBIR_LOG'
            await self.clicar_exibir_log_cupom()
            # Verifica se já existe emissão registrada.
            step = 'VALIDAR_HISTORICO'
            await self.validar_log_historico_cupom()
            # Criação da nota e conferência do log final.
            step = 'CRIAR_NOTA_FISCAL_CUPONADA'
            await self.clicar_criar_nota_fiscal_cuponada()
            step = 'VALIDAR_CUPOM_JA_POSSUI_NF'
            await self.validar_cupom_ja_possui_nota_fiscal()
            step = 'PREENCHER_MODAL_NOTA'
            await self.preencher_modal_nota()
            step = 'AVANCAR_MODAL'
            await self.clicar_avancar()
            step = 'SELECIONAR_LOG_PROCESSAMENTO'
            numero_nota_fiscal = await self.selecionar_registro_log()
            console.print(f'[SAP][LOG_PROCESSAMENTO] Nota Fiscal armazenada: {numero_nota_fiscal}')
            step = 'AVANCAR_LOG_PROCESSAMENTO'
            await self.clicar_avancar()
            step = 'RETORNO_SUCESSO'
            return self.retorno_sucesso(
                'Nota Fiscal Cuponada criada com sucesso. '
                f'Filial: {self.filial}. Cupom: {self.codigo_cupom}. '
                f'Nota Fiscal: {self.numero_nota_fiscal}.')
        except FalhaNegocioDescartadoSAP as e:
            return self.retorno_descartado(str(e))
        except FalhaNegocioSAP as e:
            return self.retorno_falha_negocio(str(e))
        except Exception as e:
            tb = traceback.format_exc()
            msg = ('Falha na emissão de Nota Fiscal Cuponada no SAP. '
                   f'Etapa: {step}. Erro: {type(e).__name__}: {e}\n{tb}')
            console.print(msg)
            return self.retorno_erro(msg)

    def validar_config(self) -> None:
        if not self.user:
            raise RuntimeError('Credencial SAP_USER_DRC não encontrada.')
        if not self.password:
            raise RuntimeError('Credencial SAP_PASSWORD_DRC não encontrada.')
        obrigatorios = {
            'filial': self.filial, 'codigoCupom': self.codigo_cupom,
            'codigoCliente': self.codigo_cliente, 'codigoEmpresa': self.codigo_empresa,
            'identificador': self.identificador, 'valorMontante': self.valor_montante,
            'dataLancamento': self.data_lancamento, 'dataCompensacao': self.data_compensacao,
        }
        faltando = [k for k, v in obrigatorios.items() if v is None or str(v).strip() == '']
        if faltando:
            raise RuntimeError('Campos obrigatórios não informados: ' + ', '.join(faltando))
        self.converter_data_sap(self.data_lancamento)
        self.converter_data_sap(self.data_compensacao)

    def abrir_chrome(self) -> None:
        console.print('[CHROME] Inicializando ChromeDriver...')
        service = Service(ChromeDriverManager().install())
        options = webdriver.ChromeOptions()
        options.add_argument('--lang=pt-BR')
        options.add_argument('--log-level=3')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-infobars')
        self.driver = webdriver.Chrome(service=service, options=options)
        try:
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"})
        except Exception:
            pass
        self.driver.maximize_window()
        try:
            capabilities = self.driver.capabilities or {}
            chrome_info = capabilities.get('chrome', {}) or {}
            console.print(f"[CHROME][AMBIENTE] browserName={capabilities.get('browserName')}")
            console.print(f"[CHROME][AMBIENTE] browserVersion={capabilities.get('browserVersion')}")
            console.print(f"[CHROME][AMBIENTE] chromedriverVersion={chrome_info.get('chromedriverVersion')}")
            tamanho = self.driver.get_window_size()
            console.print(f"[CHROME][AMBIENTE] windowWidth={tamanho.get('width')} | windowHeight={tamanho.get('height')}")
        except Exception as e:
            console.print(f'[CHROME][AMBIENTE][WARN] Diagnóstico indisponível: {e}')

    async def login(self) -> bool:
        try:
            console.print('[LOGIN] Iniciando login...')
            await self.alterar_client_para_800()
            inputs = await self.aguardar_inputs_login()
            if len(inputs) < 2:
                console.print('[LOGIN][ERRO] Usuário/senha não encontrados.')
                return False
            inputs[0].clear()
            inputs[0].send_keys(self.user)
            inputs[1].clear()
            inputs[1].send_keys(self.password)
            await worker_sleep(0.5)
            botao = await self.aguardar_botao_login()
            if not botao:
                return False
            botao.click()
            console.print('[LOGIN][OK] Clique realizado via Selenium.')
            await worker_sleep(7)
            return True
        except Exception:
            console.print(traceback.format_exc())
            return False

    async def alterar_client_para_800(self) -> None:
        campo = WebDriverWait(self.driver, 30).until(
            EC.presence_of_element_located((By.XPATH, self.X_CLIENT)))
        campo.click()
        campo.send_keys(Keys.CONTROL, 'a')
        campo.send_keys(Keys.DELETE)
        campo.send_keys('800')
        await worker_sleep(0.5)
        valor = campo.get_attribute('value') or ''
        if valor.strip() != '800':
            self.driver.execute_script('''
                const el = arguments[0]; el.value = '800';
                el.dispatchEvent(new Event('input', {bubbles:true}));
                el.dispatchEvent(new Event('change', {bubbles:true}));
            ''', campo)
        valor = campo.get_attribute('value') or ''
        console.print(f'[LOGIN] Client SAP: {valor}')
        if valor.strip() != '800':
            raise RuntimeError('Não conseguiu definir SAP client 800.')

    async def aguardar_inputs_login(self):
        for tentativa in range(1, 31):
            inputs = self.driver.find_elements(By.CLASS_NAME, self.X_LOGIN_INPUTS)
            console.print(f'[LOGIN] tentativa {tentativa}/30 | inputs={len(inputs)}')
            if len(inputs) >= 2:
                return inputs
            await worker_sleep(1)
        return []

    async def aguardar_botao_login(self):
        for _ in range(10):
            botoes = self.driver.find_elements(By.ID, self.X_LOGIN_BUTTON)
            if botoes:
                return botoes[0]
            await worker_sleep(1)
        return None

    async def garantir_rotina_nfc(self, timeout: int = 90) -> None:
        console.print('[SAP] Aguardando carregamento da rotina Z_NFC...')
        await worker_sleep(8)
        url_atual = self.driver.current_url or ''
        console.print(f'[SAP] URL após autenticação: {url_atual}')
        if '#Z_NFC-manage' not in url_atual:
            console.print('[SAP][WARN] A URL após login não está na Z_NFC. Reabrindo...')
            self.driver.get(self.base_url)
            await worker_sleep(8)
            console.print(f'[SAP] URL após reabrir Z_NFC: {self.driver.current_url}')
        fim = time.monotonic() + timeout
        ultimo_titulo = ''
        while time.monotonic() < fim:
            try:
                ultimo_titulo = self.driver.title or ''
                self.driver.switch_to.default_content()
                body = self.driver.find_elements(By.TAG_NAME, 'body')
                if body:
                    texto = self.normalizar_texto(body[0].text)
                    if any(t in texto for t in ('nota fiscal', 'cuponada', 'z_nfc')):
                        console.print('[SAP] Rotina Nota Fiscal Cuponada carregada.')
                        return
                texto_frames = self.normalizar_texto(self.obter_texto_todos_frames())
                if any(t in texto_frames for t in ('nota fiscal', 'cuponada', 'programa de criacao')):
                    console.print('[SAP] Rotina Nota Fiscal Cuponada encontrada em iframe.')
                    return
            except Exception as e:
                console.print(f'[SAP][WARN] Ainda aguardando Z_NFC: {e}')
            await worker_sleep(2)
        console.print(f'[SAP][WARN] Não confirmou Z_NFC. URL={self.driver.current_url}; título={ultimo_titulo}')
        await self.debug_tela()

    async def preencher_parametros(self) -> None:
        console.print('\n' + '=' * 100)
        console.print('[SAP][PARAMETROS] INICIANDO PREENCHIMENTO DOS PARÂMETROS')
        data_operacao = self.converter_data_sap(self.data_lancamento)
        console.print(f'[SAP][PARAMETROS] Cupom fiscal: {self.codigo_cupom}')
        console.print(f'[SAP][PARAMETROS] Centro: {self.filial}')
        console.print(f'[SAP][PARAMETROS] Data inicial/final: {data_operacao}')
        console.print('[SAP][PARAMETROS] Nro. PDV e Id do cliente: NÃO PREENCHER')
        await self.preencher_por_label(['Cupom fiscal', 'Cupom fiscal:'], str(self.codigo_cupom))
        await self.preencher_por_label(['Centro', 'Centro:'], str(self.filial))
        await self.preencher_por_label(
            ['Data de operação', 'Data de operacao', 'Data de operação:', 'Data de operacao:'], data_operacao)
        await self.preencher_por_label(['até', 'ate', 'até:', 'ate:'], data_operacao)
        await worker_sleep(2)
        console.print('[SAP][PARAMETROS] PREENCHIMENTO FINALIZADO')
        await self.debug_campos_visiveis()

    def entrar_iframe_nfc(self, timeout: int = 30):
        self.driver.switch_to.default_content()
        WebDriverWait(self.driver, timeout).until(
            EC.frame_to_be_available_and_switch_to_it((By.XPATH, self.X_IFRAME_NFC)))

    async def clicar_executar_consulta(self, timeout: int = 60) -> None:
        console.print('\n[SAP][EXECUTAR] INICIANDO EXECUÇÃO DA CONSULTA')
        try:
            self.entrar_iframe_nfc(timeout)
            elemento = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, self.X_BOTAO_EXECUTAR)))
            self.scroll_elemento(elemento)
            await worker_sleep(0.5)
            elemento.click()
            console.print('[SAP][EXECUTAR][OK] Clique realizado.')
            await worker_sleep(6)
            self.capturar_e_tratar_mensagem_status_sap(origem='EXECUTAR')
        except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
            raise
        except Exception as e:
            raise RuntimeError("Não foi possível clicar em 'Executar' dentro do iframe NFC.") from e
        finally:
            self.driver.switch_to.default_content()

    def modal_bp_ja_aberto(self) -> bool:
        try:
            for campo in self.driver.find_elements(By.XPATH, self.X_CAMPO_BP_NF):
                try:
                    if campo.is_displayed():
                        console.print("[SAP][CRIAR_NOTA][ESTADO] Modal 'Código do BP da NF' aberto.")
                        return True
                except StaleElementReferenceException:
                    continue
        except Exception:
            pass
        return False

    def localizar_botao_criar_nota_real(self):
        try:
            candidatos = self.driver.find_elements(By.XPATH, self.X_BOTAO_CRIAR_NOTA)
            if not candidatos:
                candidatos = self.driver.find_elements(
                    By.XPATH,
                    "//*[contains(translate(normalize-space(.),"
                    "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
                    "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),"
                    "'criar nota fiscal cuponada')]",
                )
            validos = []
            alvo = 'criar nota fiscal cuponada'
            for elemento in candidatos:
                try:
                    if not elemento.is_displayed() or not elemento.is_enabled():
                        continue
                    tag = (elemento.tag_name or '').strip().lower()
                    eid = (elemento.get_attribute('id') or '').strip()
                    role = (elemento.get_attribute('role') or '').strip().lower()
                    titulo = self.normalizar_texto(elemento.get_attribute('title'))
                    aria = self.normalizar_texto(elemento.get_attribute('aria-label'))
                    classe = (elemento.get_attribute('class') or '').lower()
                    lsdata = self.normalizar_texto(elemento.get_attribute('lsdata'))
                    texto = self.normalizar_texto(elemento.text)
                    if eid == 'webguiPage0' or len(texto) > 200:
                        continue
                    if not (texto == alvo or titulo == alvo or aria == alvo or alvo in lsdata):
                        continue
                    clicavel = (tag in ('button', 'a') or role == 'button' or
                                'button' in classe or 'urbtn' in classe or
                                titulo == alvo or aria == alvo or alvo in lsdata)
                    if not clicavel:
                        try:
                            pai = elemento.find_element(
                                By.XPATH, "./ancestor::*[@role='button' or self::button "
                                "or self::a or contains(@class,'Button') "
                                "or contains(@class,'urBtn')][1]")
                            if (pai.is_displayed() and pai.is_enabled() and
                                (pai.get_attribute('id') or '') != 'webguiPage0' and
                                len(pai.text or '') <= 200):
                                elemento = pai
                                clicavel = True
                        except Exception:
                            pass
                    if clicavel:
                        validos.append(elemento)
                except (StaleElementReferenceException, Exception):
                    continue
            if not validos:
                return None
            for elemento in validos:
                try:
                    if self.normalizar_texto(elemento.text) == alvo:
                        return elemento
                except Exception:
                    continue
            return validos[0]
        except Exception as e:
            console.print(f'[SAP][CRIAR_NOTA][WARN] Erro ao localizar botão real: {e}')
            return None

    async def aguardar_estado_criar_nota(self, timeout_total: int = 180):
        console.print(f'[SAP][CRIAR_NOTA] AGUARDANDO TRANSIÇÃO DO SAP ({timeout_total}s)')
        inicio = time.monotonic()
        ultimo_texto = ''
        ultimo_intervalo = -1
        while time.monotonic() - inicio < timeout_total:
            try:
                self.entrar_iframe_nfc(15)
                if self.modal_bp_ja_aberto():
                    return 'MODAL_BP'
                self.capturar_e_tratar_mensagem_status_sap('AGUARDAR_CRIAR_NOTA')
                botao = self.localizar_botao_criar_nota_real()
                if botao is not None:
                    console.print("[SAP][CRIAR_NOTA][OK] Botão real localizado.")
                    return 'BOTAO_CRIAR_NOTA'
                try:
                    body = self.driver.find_element(By.TAG_NAME, 'body')
                    texto_atual = ' '.join((body.text or '').split())
                    texto_normalizado = self.normalizar_texto(texto_atual)
                    if any(t in texto_normalizado for t in (
                        'cupom ja possui nota fiscal criada',
                        'cupom selecionado ja possui nfc criada',
                        'cupom ja possui nfc criada')):
                        raise FalhaNegocioDescartadoSAP('Cupom já possui Nota Fiscal criada.')
                    if any(t in texto_normalizado for t in ('dados do cupom nao encontrados', 'cupom nao encontrado')):
                        raise FalhaNegocioSAP(self.extrair_mensagem_relevante(texto_atual))
                    if texto_atual and texto_atual != ultimo_texto:
                        ultimo_texto = texto_atual
                        console.print(f'[SAP][CRIAR_NOTA][ESTADO] Tela: {texto_atual[:1200]}')
                except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
                    raise
                except Exception:
                    pass
                intervalo = int((time.monotonic() - inicio) // 15)
                if intervalo != ultimo_intervalo:
                    ultimo_intervalo = intervalo
                    console.print(f'[SAP][CRIAR_NOTA][AGUARDANDO] Decorrido={int(time.monotonic()-inicio)}s')
            except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
                raise
            except (TimeoutException, StaleElementReferenceException, NoSuchElementException):
                pass
            except Exception as e:
                console.print(f'[SAP][CRIAR_NOTA][WARN] Erro temporário: {type(e).__name__}: {e}')
            finally:
                self.driver.switch_to.default_content()
            await worker_sleep(2)
        raise TimeoutException("O SAP não apresentou 'Criar Nota Fiscal Cuponada' nem o modal BP.")

    async def tratar_lista_cupons_duplicados(self, timeout: int = 45) -> bool:
        console.print('\n[SAP][CUPONS_DUPLICADOS] VALIDANDO LISTA DE CUPONS')
        try:
            self.entrar_iframe_nfc(timeout)
            titulo_xpath = (
                "//*[contains(translate(normalize-space(.),"
                "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
                "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),"
                "'lista de cupons conforme os parametros informados')]"
            )
            fim = time.monotonic() + timeout
            titulos_visiveis = []
            while time.monotonic() < fim:
                self.capturar_e_tratar_mensagem_status_sap('CUPONS_DUPLICADOS')
                if self.modal_bp_ja_aberto():
                    console.print('[SAP][CUPONS_DUPLICADOS] Modal BP já disponível.')
                    return False
                try:
                    titulos_visiveis = [el for el in self.driver.find_elements(By.XPATH, titulo_xpath)
                                       if el.is_displayed()]
                    if titulos_visiveis:
                        console.print('[SAP][CUPONS_DUPLICADOS][OK] Lista encontrada.')
                        break
                except Exception:
                    pass
                if self.localizar_botao_criar_nota_real() is not None:
                    console.print('[SAP][CUPONS_DUPLICADOS] Sem lista de duplicados.')
                    return False
                await worker_sleep(1)
            if not titulos_visiveis:
                console.print('[SAP][CUPONS_DUPLICADOS][WARN] Lista não identificada; seguindo para validação do log.')
                return False
            cupom_esperado = str(self.codigo_cupom or '').strip()
            cupom_sem_zeros = cupom_esperado.lstrip('0') or '0'
            linhas_correspondentes = []
            for linha in self.driver.find_elements(By.XPATH, '//tr'):
                try:
                    if not linha.is_displayed():
                        continue
                    texto_linha = (linha.text or '').strip()
                    if not texto_linha:
                        continue
                    celulas = linha.find_elements(By.XPATH, './td')
                    cupom_linha = ''
                    if len(celulas) >= 3:
                        cupom_linha = (celulas[2].text or celulas[2].get_attribute('innerText') or '').strip()
                    corresponde = False
                    if cupom_linha:
                        digitos = re.sub(r'\D', '', cupom_linha)
                        if digitos:
                            corresponde = (digitos.lstrip('0') or '0') == cupom_sem_zeros
                    if not corresponde:
                        for numero in re.findall(r'\d+', texto_linha):
                            if (numero.lstrip('0') or '0') == cupom_sem_zeros:
                                corresponde = True
                                break
                    if corresponde:
                        linhas_correspondentes.append(linha)
                except StaleElementReferenceException:
                    continue
                except Exception:
                    continue
            quantidade = len(linhas_correspondentes)
            console.print(f'[SAP][CUPONS_DUPLICADOS] Quantidade encontrada: {quantidade}')
            if not quantidade:
                raise RuntimeError(f'Lista exibida, mas nenhum registro para cupom {self.codigo_cupom}.')
            console.print('[SAP][CUPONS_DUPLICADOS] Selecionando a ÚLTIMA ocorrência.')
            linhas_correspondentes[-1].click()
            await worker_sleep(0.8)
            botao = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, self.X_BOTAO_AVANCAR_LISTA_CUPONS)))
            botao.click()
            console.print('[SAP][CUPONS_DUPLICADOS][OK] Avançar clicado.')
            await worker_sleep(4)
            return True
        except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
            raise
        except Exception as e:
            raise RuntimeError('A lista de cupons foi exibida, mas não foi possível selecionar a última linha e avançar.') from e
        finally:
            self.driver.switch_to.default_content()

    # ============================================================
    # CONSULTAR HISTÓRICO DO CUPOM ANTES DA EMISSÃO
    # ============================================================

    def _encontrar_dialogo_log(self):
        """Retorna o diálogo visível do log, no contexto do iframe NFC."""
        for janela in self.driver.find_elements(By.XPATH, self.X_DIALOGOS_LOG):
            try:
                if not janela.is_displayed():
                    continue
                texto = self.normalizar_texto(janela.text)
                atributos = self.normalizar_texto(' '.join([
                    janela.get_attribute('title') or '',
                    janela.get_attribute('aria-label') or '',
                    janela.get_attribute('lsdata') or '',
                ]))
                if 'log de processamento' in (texto + ' ' + atributos):
                    return janela
            except StaleElementReferenceException:
                continue
        return None

    def _encontrar_informacao_sem_log(self):
        """Identifica a informação do SAP sem confundir com o conteúdo da tela principal."""
        alvo = 'cupom nao possui logs de processamento'
        candidatos = self.driver.find_elements(By.XPATH, self.X_DIALOGOS_LOG)
        # Alguns componentes SAP WebGUI usam contêineres com atributos diferentes.
        candidatos += self.driver.find_elements(
            By.XPATH,
            "//*[@role='alertdialog' or @aria-modal='true' or "
            "contains(@class,'urMsg') or contains(@class,'urDialog')]"
        )
        for janela in candidatos:
            try:
                if janela.is_displayed() and alvo in self.normalizar_texto(janela.text):
                    return janela
            except StaleElementReferenceException:
                continue

        # Fallback: localizar o texto exato e limitar o escopo ao menor painel
        # visível que o contenha, mesmo quando o SAP não marca role=dialog.
        xpath_texto = (
            "//*[contains(translate(normalize-space(.),"
            "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
            "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),"
            "'cupom não possui logs de processamento')]"
        )
        for el in reversed(self.driver.find_elements(By.XPATH, xpath_texto)):
            try:
                if not el.is_displayed():
                    continue
                texto = self.normalizar_texto(el.text)
                if alvo not in texto or len(texto) > 350:
                    continue
                return el
            except StaleElementReferenceException:
                continue
        return None

    def _estado_historico(self):
        """Retorna (tipo, elemento), aguardando um dos dois retornos possíveis do SAP."""
        sem_log = self._encontrar_informacao_sem_log()
        if sem_log is not None:
            return ('SEM_LOG', sem_log)
        janela_log = self._encontrar_dialogo_log()
        if janela_log is not None:
            return ('LOG', janela_log)
        return False

    def _mensagem_sem_log_visivel(self):
        return self._encontrar_informacao_sem_log() is not None

    def _clicar_avancar_informacao(self, janela, timeout=20):
        """Confirma apenas a janela 'Informação', sem acionar botões da tela principal."""
        xpath_avancar = (
            ".//*[self::button or self::a or @role='button' "
            "or contains(@class,'Button') or contains(@class,'urBtn')]["
            "contains(translate(normalize-space(.),"
            "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
            "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),'avançar') "
            "or contains(translate(@title,"
            "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
            "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),'avançar') "
            "or contains(translate(@aria-label,"
            "'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÃÂÉÊÍÓÔÕÚÇ',"
            "'abcdefghijklmnopqrstuvwxyzáàãâéêíóôõúç'),'avançar')]"
        )
        # Procura primeiro no próprio diálogo; caso o texto esteja em um
        # elemento interno, procura em seus ancestrais, mas nunca no body inteiro.
        escopos = [janela]
        for ancestral in janela.find_elements(By.XPATH, './ancestor::*'):
            try:
                if len(self.normalizar_texto(ancestral.text)) <= 500:
                    escopos.append(ancestral)
            except StaleElementReferenceException:
                continue
        for escopo in escopos:
            for botao in escopo.find_elements(By.XPATH, xpath_avancar):
                try:
                    if botao.is_displayed() and botao.is_enabled():
                        console.print('[SAP][EXIBIR_LOG] Confirmando informação pelo botão Avançar.')
                        botao.click()
                        return
                except (StaleElementReferenceException, ElementClickInterceptedException):
                    continue
        raise RuntimeError(
            "Mensagem 'Cupom não possui logs de processamento' encontrada, "
            "mas o botão Avançar da janela de informação não foi identificado."
        )

    async def clicar_exibir_log_cupom(self, timeout: int = 60) -> None:
        console.print('\n' + '=' * 100)
        console.print('[SAP][EXIBIR_LOG] CONSULTANDO HISTÓRICO DO CUPOM')
        console.print('=' * 100)
        self._log_historico_aberto = False
        self._tipo_retorno_historico = None
        try:
            self.entrar_iframe_nfc(timeout)
            self.capturar_e_tratar_mensagem_status_sap('EXIBIR_LOG')
            botao = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, self.X_BOTAO_EXIBIR_LOG)))
            self.scroll_elemento(botao)
            botao.click()
            console.print('[SAP][EXIBIR_LOG][OK] Botão Exibir Log clicado.')
            tipo, _ = WebDriverWait(self.driver, timeout, poll_frequency=0.5).until(
                lambda _: self._estado_historico())
            self._tipo_retorno_historico = tipo
            self._log_historico_aberto = True
            if tipo == 'SEM_LOG':
                console.print('[SAP][EXIBIR_LOG] Informação: Cupom não possui logs de processamento.')
            else:
                console.print('[SAP][EXIBIR_LOG][OK] Janela Log de processamento encontrada.')
        except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
            raise
        except Exception as e:
            raise RuntimeError(
                'Não foi possível clicar em Exibir Log ou identificar o retorno do SAP: '
                f'{type(e).__name__}: {e}'
            ) from e
        finally:
            self.driver.switch_to.default_content()

    async def validar_log_historico_cupom(self, timeout: int = 60) -> None:
        console.print('\n' + '=' * 100)
        console.print('[SAP][VALIDAR_HISTORICO] VALIDANDO HISTÓRICO DO CUPOM')
        console.print('=' * 100)
        if not self._log_historico_aberto:
            raise RuntimeError('A consulta do histórico não foi confirmada.')
        try:
            self.entrar_iframe_nfc(timeout)
            tipo = self._tipo_retorno_historico
            if tipo == 'SEM_LOG':
                janela = WebDriverWait(self.driver, timeout).until(
                    lambda _: self._encontrar_informacao_sem_log())
                console.print('[SAP][VALIDAR_HISTORICO][SEM_LOG] Nenhum processamento registrado.')
                self._clicar_avancar_informacao(janela)
                WebDriverWait(self.driver, 20, poll_frequency=0.5).until(
                    lambda _: not self._mensagem_sem_log_visivel())
                self._log_historico_aberto = False
                console.print('[SAP][VALIDAR_HISTORICO][OK] Informação fechada. Continuando criação da NF.')
                return
            if tipo != 'LOG':
                raise RuntimeError(f'Retorno do histórico não reconhecido: {tipo!r}')

            janela = WebDriverWait(self.driver, timeout).until(
                lambda _: self._encontrar_dialogo_log())
            linhas = janela.find_elements(By.XPATH, './/tr')
            registros = []
            for linha in linhas:
                try:
                    if linha.is_displayed():
                        texto = ' '.join((linha.text or '').split())
                        if texto:
                            registros.append(texto)
                except StaleElementReferenceException:
                    continue
            if not registros:
                registros = [
                    ' '.join(t.split()) for t in (janela.text or '').splitlines()
                    if t.strip()
                ]
            if not registros:
                raise RuntimeError('Janela do histórico aberta, mas registros não puderam ser lidos.')

            console.print(f'[SAP][VALIDAR_HISTORICO] Registros encontrados: {len(registros)}')
            for i, texto in enumerate(registros, 1):
                console.print(f'[SAP][VALIDAR_HISTORICO][REGISTRO_{i}] {texto[:1500]}')
                match = self.PADRAO_NF_CRIADA.search(texto)
                if match:
                    numero = match.group(1)
                    mensagem = (
                        f'Nota Fiscal {numero} criada encontrada no histórico. '
                        f'Filial: {self.filial}. Cupom: {self.codigo_cupom}. '
                    )
                    console.print(f'[SAP][VALIDAR_HISTORICO][DESCARTADO] {mensagem}')
                    raise FalhaNegocioDescartadoSAP(mensagem)

            xpath_fechar = (
                ".//*[self::button or self::a or @role='button' or contains(@class,'Button') "
                "or contains(@class,'urBtn')]["
                "contains(translate(@title,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'fechar') "
                "or contains(translate(@aria-label,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'fechar') "
                "or contains(translate(@title,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'close') "
                "or contains(translate(@aria-label,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'close') "
                "or normalize-space(.)='Fechar' or normalize-space(.)='Close' "
                "or normalize-space(.)='Cancelar']"
            )
            fechou = False
            for botao in janela.find_elements(By.XPATH, xpath_fechar):
                try:
                    if botao.is_displayed() and botao.is_enabled():
                        botao.click()
                        fechou = True
                        break
                except (StaleElementReferenceException, ElementClickInterceptedException):
                    continue
            if not fechou:
                console.print('[SAP][VALIDAR_HISTORICO][WARN] Tentando fechar log com ESCAPE.')
                self.driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            WebDriverWait(self.driver, 15, poll_frequency=0.5).until(
                lambda _: self._encontrar_dialogo_log() is None)
            self._log_historico_aberto = False
            console.print('[SAP][VALIDAR_HISTORICO][OK] Log validado e fechado. Continuando criação da NF.')
        except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
            raise
        except Exception as e:
            raise RuntimeError(
                'Não foi possível validar/fechar o histórico com segurança: '
                f'{type(e).__name__}: {e}'
            ) from e
        finally:
            self.driver.switch_to.default_content()

    async def clicar_criar_nota_fiscal_cuponada(self, timeout_total: int = 180) -> None:
        console.print('\n[SAP][CRIAR_NOTA] INICIANDO ETAPA DE CRIAÇÃO DA NOTA')
        try:
            console.print(f'[SAP][CRIAR_NOTA] URL atual: {self.driver.current_url}')
            resultado = await self.aguardar_estado_criar_nota(timeout_total)
            if resultado == 'MODAL_BP':
                console.print('[SAP][CRIAR_NOTA][OK] Modal BP já aberto.')
                return
            # O retorno anterior pode vir de um iframe já abandonado no finally.
            # Reentrar no contexto e relocalizar evita StaleElementReference/NoSuchFrame.
            self.entrar_iframe_nfc(15)
            if self.modal_bp_ja_aberto():
                console.print('[SAP][CRIAR_NOTA][OK] Modal BP apareceu antes do clique.')
                return
            elemento = self.localizar_botao_criar_nota_real()
            if elemento is None:
                raise RuntimeError("O botão 'Criar Nota Fiscal Cuponada' desapareceu antes do clique.")
            console.print(
                '[SAP][CRIAR_NOTA] BOTÃO REAL => '
                f"tag='{elemento.tag_name}' | id='{elemento.get_attribute('id')}' | "
                f"title='{elemento.get_attribute('title')}' | text='{elemento.text}'")
            self.scroll_elemento(elemento)
            await worker_sleep(1)
            elemento.click()
            console.print('[SAP][CRIAR_NOTA][OK] Clique realizado.')
            inicio = time.monotonic()
            ultimo_log = -1
            while time.monotonic() - inicio < 60:
                if self.modal_bp_ja_aberto():
                    console.print('[SAP][CRIAR_NOTA][OK] Modal BP aberto após clique.')
                    return
                self.capturar_e_tratar_mensagem_status_sap('CRIAR_NOTA_POS_CLIQUE')
                try:
                    body = self.driver.find_element(By.TAG_NAME, 'body')
                    texto = self.normalizar_texto(body.text)
                    if any(t in texto for t in ('cupom ja possui nota fiscal criada',
                                                'cupom selecionado ja possui nfc criada',
                                                'cupom ja possui nfc criada')):
                        raise FalhaNegocioDescartadoSAP('Cupom já possui Nota Fiscal criada.')
                    if any(t in texto for t in ('dados do cupom nao encontrados', 'cupom nao encontrado')):
                        raise FalhaNegocioSAP(self.extrair_mensagem_relevante(body.text))
                except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
                    raise
                except Exception:
                    pass
                intervalo = int((time.monotonic() - inicio) // 10)
                if intervalo != ultimo_log:
                    ultimo_log = intervalo
                    console.print(f'[SAP][CRIAR_NOTA][POS_CLIQUE] Aguardando modal BP... {int(time.monotonic()-inicio)}s')
                await worker_sleep(2)
            raise RuntimeError("Clique realizado, mas modal 'Código do BP da NF' não abriu em 60s.")
        except (FalhaNegocioDescartadoSAP, FalhaNegocioSAP):
            raise
        except Exception as e:
            try:
                await self.debug_tela()
            except Exception:
                pass
            complemento = (f' Última mensagem SAP: {self.ultima_mensagem_status_sap}'
                           if self.ultima_mensagem_status_sap else
                           ' Nenhuma mensagem foi encontrada na barra de status SAP.')
            raise RuntimeError(
                "Não foi possível concluir a etapa 'Criar Nota Fiscal Cuponada'. "
                f'Erro: {type(e).__name__}: {e}.{complemento}') from e
        finally:
            self.driver.switch_to.default_content()

    async def validar_cupom_ja_possui_nota_fiscal(self, timeout: int = 10) -> None:
        console.print('[SAP][VALIDACAO_CUPOM] VERIFICANDO SE O CUPOM JÁ POSSUI NF')
        try:
            self.entrar_iframe_nfc(timeout)
            body = self.driver.find_element(By.TAG_NAME, 'body')
            texto = (body.text or '').strip()
            match = re.search(r'Cupom\s+j[áa]\s+possui\s+Nota\s+Fiscal\s+criada\.?',
                              texto, re.IGNORECASE)
            if match:
                mensagem = match.group(0).strip().rstrip('.') + '.'
                raise FalhaNegocioDescartadoSAP(mensagem)
            console.print('[SAP][VALIDACAO_CUPOM][OK] Cupom ainda não possui NF.')
        except FalhaNegocioDescartadoSAP:
            raise
        except Exception as e:
            console.print(f'[SAP][VALIDACAO_CUPOM][WARN] Leitura complementar não concluída: {e}')
        finally:
            self.driver.switch_to.default_content()

    async def preencher_modal_nota(self, timeout: int = 60) -> None:
        console.print('[SAP][MODAL_BP] PREENCHENDO CÓDIGO DO BP DA NF')
        try:
            self.entrar_iframe_nfc(timeout)
            campo = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, self.X_CAMPO_BP_NF)))
            console.print(f"[SAP][MODAL_BP] Valor atual: {campo.get_attribute('value') or ''}")
            campo.click()
            campo.send_keys(Keys.CONTROL, 'a')
            campo.send_keys(Keys.DELETE)
            campo.send_keys(str(self.codigo_cliente))
            await worker_sleep(0.5)
            valor_final = campo.get_attribute('value') or ''
            if valor_final.strip() != str(self.codigo_cliente).strip():
                raise RuntimeError(
                    f"Campo 'Código do BP da NF' incorreto. Esperado='{self.codigo_cliente}' | Atual='{valor_final}'.")
            console.print('[SAP][MODAL_BP][OK] Código do BP preenchido.')
        finally:
            self.driver.switch_to.default_content()

    async def clicar_avancar(self, timeout: int = 60) -> None:
        try:
            self.entrar_iframe_nfc(timeout)
            botao = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, self.X_BOTAO_AVANCAR)))
            botao.click()
            console.print('[SAP][AVANCAR][OK] Clique realizado.')
            await worker_sleep(5)
        except Exception as e:
            raise RuntimeError("Não foi possível clicar em 'Avançar' dentro do iframe.") from e
        finally:
            self.driver.switch_to.default_content()

    async def selecionar_registro_log(self, timeout: int = 60) -> str:
        console.print('[SAP][LOG_PROCESSAMENTO] VALIDANDO LOG DE PROCESSAMENTO')
        try:
            self.entrar_iframe_nfc(timeout)
            fim = time.monotonic() + timeout
            ultimo_texto_log = ''
            while time.monotonic() < fim:
                linhas = self.driver.find_elements(By.XPATH, '//tr')
                textos = []
                notas_criadas = []
                for linha in linhas:
                    try:
                        texto = (linha.text or '').strip()
                        if not texto:
                            continue
                        textos.append(texto)
                        match = self.PADRAO_NF_CRIADA.search(texto)
                        if match:
                            notas_criadas.append((linha, texto, match.group(1)))
                    except StaleElementReferenceException:
                        continue
                    except Exception:
                        continue
                if textos:
                    ultimo_texto_log = ' | '.join(textos)
                if notas_criadas:
                    linha, texto, numero = notas_criadas[-1]
                    self.numero_nota_fiscal = numero
                    console.print(f'[SAP][LOG_PROCESSAMENTO][OK] Nota Fiscal: {numero}')
                    console.print(f'[SAP][LOG_PROCESSAMENTO] Linha: {texto}')
                    linha.click()
                    await worker_sleep(1)
                    return numero
                for texto in textos:
                    mensagem = self.extrair_parceiro_nao_encontrado(texto)
                    if mensagem:
                        raise FalhaNegocioSAP(mensagem)
                for texto in textos:
                    normalizado = self.normalizar_texto(texto)
                    if any(termo in normalizado for termo in (
                        'mestre de materiais', 'nenhum documento de nota fiscal criado',
                        'classe de material')):
                        raise FalhaNegocioSAP(f'Erro de cadastro no SAP durante a criação da NF: {texto}')
                await worker_sleep(1)
            raise RuntimeError('O SAP não apresentou linha de NF criada no tempo limite. '
                               f'Último conteúdo: {ultimo_texto_log}')
        except FalhaNegocioSAP:
            raise
        except Exception as e:
            raise RuntimeError('Não foi possível localizar/selecionar a NF criada no Log de processamento.') from e
        finally:
            self.driver.switch_to.default_content()

    def extrair_parceiro_nao_encontrado(self, texto: str) -> Optional[str]:
        if not texto:
            return None
        regex = r'(Parceiro\s+\S+\s+(?:não|nao)\s+encontrado)'
        for linha in str(texto).splitlines():
            match = re.search(regex, ' '.join(linha.split()), re.IGNORECASE)
            if match:
                return match.group(1).strip()
        match = re.search(regex, str(texto), re.IGNORECASE)
        return ' '.join(match.group(1).split()) if match else None

    async def preencher_por_label(self, labels: List[str], valor: str,
                                  obrigatorio: bool = True) -> bool:
        for label in labels:
            console.print(f"[CAMPO] Procurando label '{label}'...")
            elemento = self.localizar_input_por_label_em_frames(label)
            if elemento is None:
                continue
            try:
                self.scroll_elemento(elemento)
                elemento.click()
                elemento.send_keys(Keys.CONTROL, 'a')
                elemento.send_keys(Keys.DELETE)
                elemento.send_keys(str(valor))
                await worker_sleep(0.4)
                atual = elemento.get_attribute('value') or ''
                console.print(f"[CAMPO] '{label}' => '{atual}'")
                if atual.strip() != str(valor).strip():
                    raise RuntimeError(f"Valor de '{label}' não foi confirmado: '{atual}'")
                return True
            except Exception as e:
                console.print(f"[CAMPO][WARN] Erro preenchendo '{label}': {e}")
                try:
                    # Este fallback é usado apenas quando o send_keys falhou.
                    self.driver.execute_script('''
                        arguments[0].focus(); arguments[0].value = arguments[1];
                        arguments[0].dispatchEvent(new Event('input',{bubbles:true}));
                        arguments[0].dispatchEvent(new Event('change',{bubbles:true}));
                    ''', elemento, str(valor))
                    atual = elemento.get_attribute('value') or ''
                    if atual.strip() != str(valor).strip():
                        raise RuntimeError(f"Valor JS não confirmado: '{atual}'")
                    return True
                except Exception as e2:
                    console.print(f"[CAMPO][WARN] Fallback JS falhou para '{label}': {e2}")
            finally:
                self.driver.switch_to.default_content()
        if obrigatorio:
            raise RuntimeError(f'Campo não encontrado/preenchido. Labels testados: {labels}')
        return False

    def localizar_input_por_label_em_frames(self, label_procurado: str):
        self.driver.switch_to.default_content()
        resultado = self._localizar_input_por_label_recursivo(label_procurado)
        if resultado is None:
            self.driver.switch_to.default_content()
        return resultado

    def _localizar_input_por_label_recursivo(self, label_procurado: str):
        normalizado = self.normalizar_texto(label_procurado)
        for label in self.driver.find_elements(By.XPATH, '//label'):
            try:
                if normalizado not in self.normalizar_texto(label.text):
                    continue
                id_for = label.get_attribute('for') or ''
                if id_for:
                    candidatos = self.driver.find_elements(By.ID, id_for)
                    if candidatos:
                        return candidatos[0]
                candidatos = label.find_elements(
                    By.XPATH, './/following::input[1] | .//following::textarea[1]')
                if candidatos:
                    return candidatos[0]
            except Exception:
                continue
        for elemento in self.driver.find_elements(By.XPATH, "//*[normalize-space(text())!='']"):
            try:
                if normalizado not in self.normalizar_texto(elemento.text):
                    continue
                candidatos = elemento.find_elements(
                    By.XPATH, './following::input[1] | ./following::textarea[1]')
                if candidatos:
                    return candidatos[0]
            except Exception:
                continue
        for inp in self.driver.find_elements(By.XPATH, '//input | //textarea'):
            try:
                atributos = ' '.join(inp.get_attribute(a) or '' for a in
                                    ('placeholder', 'aria-label', 'title', 'name', 'id'))
                if normalizado in self.normalizar_texto(atributos):
                    return inp
            except Exception:
                continue
        for iframe in self.driver.find_elements(By.TAG_NAME, 'iframe'):
            try:
                self.driver.switch_to.frame(iframe)
                resultado = self._localizar_input_por_label_recursivo(label_procurado)
                if resultado is not None:
                    return resultado  # mantém o contexto do iframe que contém o input
                self.driver.switch_to.parent_frame()
            except Exception:
                try:
                    self.driver.switch_to.parent_frame()
                except Exception:
                    self.driver.switch_to.default_content()
        return None

    def obter_texto_todos_frames(self) -> str:
        textos = []
        try:
            self.driver.switch_to.default_content()
            textos.append(self.driver.find_element(By.TAG_NAME, 'body').text)
        except Exception:
            pass
        try:
            self.driver.switch_to.default_content()
            textos.extend(self._obter_texto_frames_recursivo())
        except Exception:
            pass
        self.driver.switch_to.default_content()
        return '\n'.join(t for t in textos if t)

    def _obter_texto_frames_recursivo(self) -> list:
        textos = []
        for iframe in self.driver.find_elements(By.TAG_NAME, 'iframe'):
            try:
                self.driver.switch_to.frame(iframe)
                try:
                    textos.append(self.driver.find_element(By.TAG_NAME, 'body').text)
                except Exception:
                    pass
                textos.extend(self._obter_texto_frames_recursivo())
                self.driver.switch_to.parent_frame()
            except Exception:
                try:
                    self.driver.switch_to.parent_frame()
                except Exception:
                    self.driver.switch_to.default_content()
        return textos

    async def debug_tela(self) -> None:
        console.print('\n' + '=' * 100)
        console.print('[DEBUG] TEXTO COMPLETO DA TELA')
        console.print(self.obter_texto_todos_frames()[:15000])
        console.print('=' * 100)

    async def debug_campos_visiveis(self) -> None:
        console.print('\n' + '=' * 100)
        console.print('[DEBUG] INPUTS / CAMPOS')
        console.print('=' * 100)
        self.driver.switch_to.default_content()
        self._debug_inputs_recursivo(nivel=0)
        self.driver.switch_to.default_content()

    def _debug_inputs_recursivo(self, nivel: int) -> None:
        prefixo = '  ' * nivel
        inputs = self.driver.find_elements(By.XPATH, '//input | //textarea | //select')
        console.print(f'{prefixo}[FRAME NIVEL {nivel}] inputs={len(inputs)}')
        for idx, inp in enumerate(inputs[:100], start=1):
            try:
                attrs = {a: inp.get_attribute(a) for a in
                         ('id', 'name', 'type', 'placeholder', 'aria-label', 'title', 'value')}
                # Não expor credenciais em logs de debug.
                if (attrs.get('type') or '').lower() == 'password':
                    attrs['value'] = '<OCULTO>'
                console.print(f'{prefixo}[INPUT {idx}] {attrs}')
            except Exception:
                pass
        for idx, iframe in enumerate(self.driver.find_elements(By.TAG_NAME, 'iframe'), start=1):
            try:
                console.print(f"{prefixo}[IFRAME {idx}] name='{iframe.get_attribute('name')}' "
                              f"id='{iframe.get_attribute('id')}' src='{iframe.get_attribute('src')}'")
                self.driver.switch_to.frame(iframe)
                self._debug_inputs_recursivo(nivel+1)
                self.driver.switch_to.parent_frame()
            except Exception:
                try:
                    self.driver.switch_to.parent_frame()
                except Exception:
                    self.driver.switch_to.default_content()

    def obter_mensagem_status_sap(self) -> Optional[str]:
        try:
            elementos = self.driver.find_elements(By.XPATH, "//span[@id='wnd[0]/sbar_msg-txt']")
            for elemento in elementos:
                try:
                    if not elemento.is_displayed():
                        continue
                    mensagem = (elemento.text or elemento.get_attribute('innerText') or
                                elemento.get_attribute('textContent') or '')
                    mensagem = ' '.join(str(mensagem).split()).strip()
                    if mensagem:
                        return mensagem
                except StaleElementReferenceException:
                    continue
        except Exception:
            pass
        return None

    def capturar_e_tratar_mensagem_status_sap(self, origem: str = 'STATUS') -> Optional[str]:
        mensagem = self.obter_mensagem_status_sap()
        if not mensagem:
            return None
        anterior = self.ultima_mensagem_status_sap
        self.ultima_mensagem_status_sap = mensagem
        if mensagem != anterior:
            console.print(f'[SAP][{origem}][STATUS] Mensagem SAP: {mensagem}')
        normalizada = self.normalizar_texto(mensagem)
        ja_processado = (
            'cupom selecionado ja possui nfc criada', 'cupom ja possui nfc criada',
            'cupom selecionado ja possui nota fiscal criada',
            'cupom ja possui nota fiscal criada',
        )
        if any(t in normalizada for t in ja_processado):
            raise FalhaNegocioDescartadoSAP(
                f"{mensagem.rstrip(' .')}. Filial: {self.filial}. "
                f'Cupom: {self.codigo_cupom}. '
                f'Data: {self.converter_data_sap(self.data_lancamento)}.')
        nao_encontrado = ('dados do cupom nao encontrados', 'cupom nao encontrado',
                         'cupom nao foi encontrado')
        if any(t in normalizada for t in nao_encontrado):
            raise FalhaNegocioSAP(
                f"{mensagem.rstrip(' .')}. Filial: {self.filial}. "
                f'Cupom: {self.codigo_cupom}. '
                f'Data: {self.converter_data_sap(self.data_lancamento)}.')
        return mensagem

    def converter_data_sap(self, valor) -> str:
        texto = str(valor or '').strip()
        for formato in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
            try:
                return datetime.strptime(texto, formato).strftime('%d.%m.%Y')
            except ValueError:
                continue
        raise RuntimeError(f'Data inválida: {valor}')

    def normalizar_texto(self, texto) -> str:
        texto = unicodedata.normalize('NFD', str(texto or '').lower())
        texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
        return re.sub(r'\s+', ' ', texto).strip()

    def extrair_mensagem_relevante(self, texto) -> str:
        linhas = [linha.strip() for linha in str(texto or '').splitlines() if linha.strip()]
        palavras = ('erro', 'falha', 'sucesso', 'criada', 'criado', 'processado',
                    'nota fiscal', 'cupom', 'bp', 'cliente', 'invalido',
                    'nao encontrado', 'ja existe')
        relevantes = [linha for linha in linhas if any(
            palavra in self.normalizar_texto(linha) for palavra in palavras)]
        if relevantes:
            return ' | '.join(relevantes[:10])
        return ' | '.join(linhas[-10:]) if linhas else 'Nenhuma mensagem SAP capturada.'

    def scroll_elemento(self, elemento) -> None:
        try:
            self.driver.execute_script('''
                arguments[0].scrollIntoView({behavior:'instant',block:'center',inline:'center'});
            ''', elemento)
        except Exception:
            pass


async def emissao_nota_cuponada_sap(task: RpaProcessoSapDTO) -> RpaRetornoProcessoDTO:
    console.print('\n' + '=' * 100)
    console.print('[MAIN] INICIANDO ROBÔ - EMISSÃO DE NOTA FISCAL CUPONADA SAP')
    console.print('=' * 100)
    bot: Optional[EmissaoNotaCuponadaSAP] = None
    try:
        await kill_all_emsys()
        config = await get_config_by_name('SAP_Faturamento')
        base_url = config.conConfiguracao.get('baseUrl')
        if not base_url:
            raise RuntimeError('baseUrl não encontrada em SAP_Faturamento.')
        bot = EmissaoNotaCuponadaSAP(task=task, base_url=base_url)
        return await bot.iniciar()
    except Exception as ex:
        tb = traceback.format_exc()
        msg = f'Erro geral na automação SAP de emissão de Nota Fiscal Cuponada: {type(ex).__name__}: {ex}\n{tb}'
        console.print('[MAIN][ERRO]')
        console.print(tb)
        return RpaRetornoProcessoDTO(
            sucesso=False,
            retorno=('Ocorreu uma falha técnica ao tentar criar a Nota Fiscal Cuponada, '
                     f'status retornado : {msg}'),
            status=RpaHistoricoStatusEnum.Falha,
            tags=[RpaTagDTO(descricao=RpaTagEnum.Tecnico)],
        )
    finally:
        try:
            if bot and bot.driver:
                console.print('[MAIN] Fechando navegador.')
                bot.driver.quit()
                bot.driver = None
        except Exception:
            pass
        console.print('=' * 100)
        console.print('[MAIN] FIM DO ROBÔ - EMISSÃO DE NOTA FISCAL CUPONADA SAP')
        console.print('=' * 100 + '\n')
