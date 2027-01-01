# -*- coding: utf-8 -*-
import asyncio
import json
import logging
import os
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

import requests
from pydantic import BaseModel
from rich.console import Console
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoSuchFrameException,
)
from webdriver_manager.chrome import ChromeDriverManager

from worker_automate_hub.utils.credentials_manager import CredentialsManager
from worker_automate_hub.api.client import get_config_by_name
from worker_automate_hub.config.settings import load_env_config
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import RpaProcessoEntradaDTO
from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum, RpaRetornoProcessoDTO, RpaTagDTO, RpaTagEnum,
)

LOG = logging.getLogger(__name__)
console = Console()
UUID_FINALIZACAO = "3870c798-9799-4fe3-9a00-29a477da716d"


class FalhaNegocio(Exception):
    pass


class ConfigEntradaBP(BaseModel):
    identificador: str
    cnpj: str
    razaoSocial: str
    nomeFantasia: str | None = ""
    logradouro: str
    numero: str | None = ""
    complemento: str = ""
    bairro: str
    cep: str
    municipio: str
    uf: str
    telefoneResponsavel: str
    emailResponsavel: str | None = ""
    inscricaoEstadual: str | None = ""
    cnae: str
    naturezaJuridica: str
    situacaoCadastral: str = ""
    origemEndereco: str = ""
    setorAtividade: str | int | None = "40"

    def preparar(self):
        # Área de vendas: setor parametrizável, padrão 40 para entradas antigas.
        setor = "" if self.setorAtividade is None else str(self.setorAtividade).strip()
        self.setorAtividade = setor or "40"
        if not re.fullmatch(r"[0-9]{2}", self.setorAtividade):
            raise FalhaNegocio("configEntrada.setorAtividade deve conter dois dígitos.")
        # IT linha 18: nome fantasia ausente ou nulo usa razão social sem LTDA.
        self.nomeFantasia = (self.nomeFantasia or "").strip()
        # IT 24: ausência de inscrição estadual deve ser cadastrada como ISENTO.
        ie = (self.inscricaoEstadual or "").strip()
        self.inscricaoEstadual = "ISENTO" if ie.upper() in ("", "ISENTO", "ISENTA") else ie
        # Número ausente, nulo ou indicação explícita de sem número.
        numero = (self.numero or "").strip()
        if normalizar(numero) in ("", "s/n", "s.n.", "s.n", "sn", "sem numero", "-"):
            numero = "SN"
        self.numero = numero
        # E-mail é opcional; ausente, nulo ou somente espaços equivale a vazio.
        self.emailResponsavel = (self.emailResponsavel or "").strip()
        for campo in type(self).model_fields if hasattr(type(self), "model_fields") else self.__fields__:
            setattr(self, campo, getattr(self, campo).strip())
        # Padronizar endereço para o SAP em letras maiúsculas.
        self.logradouro = self.logradouro.upper()
        self.bairro = self.bairro.upper()
        self.municipio = self.municipio.upper()
        self.cnpj = re.sub(r"\D", "", self.cnpj)
        if len(self.cnpj) != 14:
            raise FalhaNegocio("CNPJ deve conter 14 dígitos.")
        self.cnae = re.sub(r"\D", "", self.cnae)
        self.naturezaJuridica = re.sub(r"\D", "", self.naturezaJuridica)
        cep = re.sub(r"\D", "", self.cep)
        if len(cep) != 8 or len(self.cnae) != 7 or len(self.naturezaJuridica) != 4:
            raise FalhaNegocio("CEP, CNAE ou natureza jurídica inválidos.")
        self.cep = cep[:5] + "-" + cep[5:]
        self.uf = self.uf.upper()
        if self.uf not in "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split():
            raise FalhaNegocio("UF inválida.")
        if not self.nomeFantasia or set(self.nomeFantasia) == {"*"}:
            self.nomeFantasia = re.sub(r"\s+LTDA\.?$", "", self.razaoSocial, flags=re.I).strip()
        for campo in ("identificador", "razaoSocial", "nomeFantasia", "logradouro",
                      "numero", "bairro", "municipio", "telefoneResponsavel"):
            if not getattr(self, campo):
                raise FalhaNegocio(f"configEntrada.{campo} está vazio.")
        return self


def payload_finalizacao(identificador, codigo_bp):
    if not re.fullmatch(r"\d+", str(codigo_bp)):
        raise ValueError("Código BP ausente ou inválido.")
    return {"uuidProcesso": UUID_FINALIZACAO, "prioridade": 4, "fkRobos": [],
            "configEntrada": {"identificador": identificador, "codigoBp": str(codigo_bp)}}


class FilaHub:
    """Usa a mesma configuração Basic do worker e do robô de captura BP."""

    def __init__(self):
        env_config, _ = load_env_config()
        self.url = str(env_config.get("API_BASE_URL") or "").strip().rstrip("/")
        authorization = str(env_config.get("API_AUTHORIZATION") or "").strip()
        if urlsplit(self.url).scheme != "https" or not urlsplit(self.url).hostname or not authorization:
            raise RuntimeError("API_BASE_URL HTTPS ou API_AUTHORIZATION não configurado no worker.")
        self.auth = authorization if authorization.lower().startswith("basic ") else f"Basic {authorization}"

    def enviar(self, payload):
        codigo = payload["configEntrada"]["identificador"]
        bp = payload["configEntrada"]["codigoBp"]
        console.print(f"[FILA] Solicitando finalização do atendimento {codigo}, BP {bp}.", markup=False)
        try:
            resposta = requests.post(
                self.url + "/fila/api",
                json=payload,
                headers={"Authorization": self.auth, "Accept": "application/json"},
                timeout=120,
                allow_redirects=False,
            )
        except requests.RequestException as exc:
            # O servidor pode ter recebido o POST: nunca repetir automaticamente.
            raise RuntimeError(
                "Comunicação interrompida ao criar fila de finalização. "
                "Verificar o estado na Hub antes de reenviar."
            ) from exc
        if not 200 <= resposta.status_code < 300:
            raise RuntimeError(f"POST /fila/api retornou HTTP {resposta.status_code}.")
        try:
            retorno = resposta.json()
        except (ValueError, TypeError):
            retorno = None
        if retorno is False or (
            isinstance(retorno, dict)
            and (retorno.get("sucesso") is False or retorno.get("success") is False)
        ):
            raise RuntimeError("Hub retornou falha na criação da fila de finalização.")
        console.print(
            f"[FILA][OK] Atendimento {codigo}, BP {bp}: fila aceita pela Hub (HTTP {resposta.status_code}).",
            markup=False,
        )



def literal(s):
    if "'" not in s:
        return "'" + s + "'"
    if '"' not in s:
        return '"' + s + '"'
    chunks = s.split("'")
    return "concat(" + ', "\'", '.join("'" + x + "'" for x in chunks) + ")"


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.casefold())
                   if not unicodedata.combining(c))


class SAPBP:
    """Interface Selenium; substituições específicas podem vir de JSON de XPaths.

    Os campos de grade e confirmação de gravação exigem XPaths verificados no DOM
    do SAP 800. Nenhum índice global ou clique por coordenada é utilizado.
    """
    HASH_INICIAL = "Shell-home"
    X_FUNCAO_BP = (
        "//input[contains(@lsdata,'cmbBUS_JOEL_MAIN-PARTNER_ROLE') "
        "and @aria-haspopup='true' and not(@disabled) "
        "and not(@aria-disabled='true')]"
    )
    X_CODIGO_BP = "//input[contains(@lsdata,'BUS_JOEL_MAIN-CHANGE_NUMBER')]"
    X_CLIENT = "//input[@id='CLIENT_FIELD-inner']"
    X_LOGIN_INPUTS = "loginInputField"
    X_LOGIN_BUTTON = "LOGIN_SUBMIT_BLOCK"

    def __init__(self, config, base_url: str):
        self.cfg = config
        # Reaproveita a base configurada na Hub; muda apenas o destino do app.
        self.base_url = str(base_url or "").split("#")[0] + "#" + self.HASH_INICIAL
        self.driver = None
        self.codigo_bp = None
        self.etapa = "inicialização"
        self.gravacao_iniciada = False
        self.finalizado = False
        self.fila_enviada = False
        self.sessao_autenticada = False
        self.logout_tentado = False
        self.sessao_encerrada = False
        self.gravacao_parcial_confirmada = False
        self.xpaths = {}
        arquivo = os.environ.get("SAP_BP_XPATHS")
        if arquivo:
            self.xpaths = json.loads(Path(arquivo).read_text(encoding="utf-8"))

    def localizar(self, chave, xpath=None, timeout=30, editavel=False):
        xpath = self.xpaths.get(chave, xpath)
        if not xpath:
            raise RuntimeError(f"Seletor SAP não validado: {chave}")
        def procurar(driver):
            elementos = [e for e in driver.find_elements(By.XPATH, xpath)
                         if e.is_displayed() and (not editavel or
                         (e.is_enabled() and e.get_attribute("readonly") is None))]
            if len(elementos) > 1:
                raise RuntimeError(f"Seletor ambíguo: {chave} ({len(elementos)} elementos)")
            return elementos[0] if elementos else False
        try:
            return WebDriverWait(self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)).until(procurar)
        except TimeoutException as exc:
            raise RuntimeError(f"Elemento não encontrado: {chave}") from exc

    def campo_xpath(self, *rotulos):
        partes = []
        for rotulo in rotulos:
            for r in (rotulo, rotulo + ":", rotulo + ":*"):
                l = literal(r)
                partes.extend([
                    f"//*[@title={l} or @aria-label={l}][self::input or self::textarea or self::select or @role='combobox']",
                    f"//input[@id=//label[normalize-space(.)={l}]/@for]",
                    f"//*[@aria-labelledby=//*[@id and normalize-space(.)={l}]/@id][self::input or self::select or @role='combobox']",
                ])
        return " | ".join(partes)

    def botao_xpath(self, *rotulos):
        cond = " or ".join(f"normalize-space(.)={literal(r)} or @title={literal(r)} or @aria-label={literal(r)}" for r in rotulos)
        return "//*[self::button or @role='button' or @role='tab' or @role='option' or self::a][" + cond + "]"

    def clicar(self, chave, *rotulos):
        el = self.localizar(chave, self.botao_xpath(*rotulos) if rotulos else None, editavel=True)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.click()

    def preencher(self, chave, valor, *rotulos, xpath=None, aceitar_truncamento=False):
        el = self.localizar(chave, xpath or (self.campo_xpath(*rotulos) if rotulos else None), editavel=True)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.click()
        el.send_keys(Keys.CONTROL, "a")
        el.send_keys(str(valor))
        atual = el.get_attribute("value")
        if atual is None or atual.strip() != str(valor):
            valor_retido = (atual or "").strip()
            if (
                aceitar_truncamento
                and chave in ("bairro", "complemento")
                and valor_retido
                and str(valor).startswith(valor_retido)
                and len(valor_retido) < len(str(valor))
            ):
                console.print(
                    f"[CADASTRO][WARN] {chave}: SAP reteve {len(valor_retido)} "
                    f"de {len(str(valor))} caracteres: {valor_retido!r}. "
                    "Continuando cadastro.",
                    markup=False,
                )
            else:
                raise RuntimeError(f"Campo não reteve o valor informado: {chave}")
        el.send_keys(Keys.TAB)

    def preencher_celula_sap(self, chave, valor, xpath):
        # No WebGUI, células de tabela podem ser spans com role=textbox.
        # O editor real pode surgir somente depois do clique.
        esperado = str(valor).strip()
        campo = self.localizar(chave, xpath, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", campo
        )
        campo.click()

        def editor_ativo(d):
            return d.execute_script("""
                const celula = arguments[0], ativo = document.activeElement;
                if (!ativo || !ativo.isConnected) return null;
                const td = celula.closest('td');
                const mesmaCelula = ativo === celula || celula.contains(ativo)
                    || (td && ativo.closest('td') === td);
                if (!mesmaCelula || ativo.readOnly || ativo.disabled) return null;
                return ativo;
            """, self.localizar(chave, xpath, timeout=3))

        espera = WebDriverWait(
            self.driver, 15, ignored_exceptions=(StaleElementReferenceException,)
        )
        try:
            editor = espera.until(editor_ativo)
            editor.send_keys(Keys.CONTROL, "a")
            editor.send_keys(Keys.DELETE)
            editor.send_keys(esperado)
            editor.send_keys(Keys.TAB)
        except (TimeoutException, ElementNotInteractableException,
                StaleElementReferenceException) as exc:
            raise RuntimeError(f"Não conseguiu editar a célula SAP: {chave}") from exc

        def valor_confirmado(d):
            # Após TAB, o SAP pode trocar o editor por um novo span.
            campo = self.localizar(chave, xpath, timeout=3)
            valor_atual = campo.get_attribute("value")
            if valor_atual is not None:
                return valor_atual.strip() == esperado
            texto = (campo.text or campo.get_attribute("textContent") or "").strip()
            if texto:
                return texto == esperado
            # Alguns spans não têm texto DOM; o WebGUI mantém o valor em lsdata.
            dados = campo.get_attribute("lsdata") or ""
            match = re.search(r'"value"\s*:\s*"([^"]*)"', dados)
            return bool(match and match.group(1).strip() == esperado)

        try:
            espera.until(valor_confirmado)
        except TimeoutException as exc:
            raise RuntimeError(f"Célula SAP não reteve o valor {esperado}: {chave}") from exc

    def limitar_texto_sap(self, chave, valor, xpath, limite_padrao, palavras_completas=False):
        # Não altera a configEntrada nem corta campos de identificação fiscal.
        campo = self.localizar(chave, xpath, editavel=True)
        limite = limite_padrao
        try:
            max_length = int(campo.get_attribute("maxlength") or 0)
            if max_length > 0:
                limite = max_length
        except (TypeError, ValueError):
            pass
        texto = str(valor).strip()
        limitado = texto[:limite].rstrip()
        if palavras_completas and len(texto) > limite:
            limitado = self.separar_linha_nome(texto, limite)[0]
            # Evitar parêntese aberto quando a descrição for abreviada.
            if limitado.count("(") > limitado.count(")"):
                limitado = self.separar_linha_nome(texto, limite - 1)[0].rstrip(" (")
                if limitado.count("(") > limitado.count(")"):
                    limitado += ")"
        if limitado != texto:
            console.print(
                f"[CADASTRO] {chave}: texto limitado de {len(texto)} para "
                f"{len(limitado)} caracteres (máximo SAP: {limite}).",
                markup=False,
            )
        return limitado

    def preencher_nome_organizacao(self, valor, xpath, chave="nome"):
        # A troca de agrupamento pode recriar os campos do WebGUI.
        esperado = str(valor).strip()
        time.sleep(1)
        ultimo_valor = ""
        ultimo_erro = None
        for tentativa in range(1, 4):
            try:
                el = self.localizar(chave, xpath, editavel=True)
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'});", el)
                el.click()
                time.sleep(0.3)
                el = self.localizar(chave, xpath, editavel=True)
                el.send_keys(Keys.CONTROL, "a")
                el.send_keys(Keys.DELETE)
                time.sleep(0.3)
                el = self.localizar(chave, xpath, editavel=True)
                if (el.get_property("value") or "").strip():
                    el.clear()
                    time.sleep(0.2)
                    el = self.localizar(chave, xpath, editavel=True)
                el.click()
                el.send_keys(esperado)
                time.sleep(0.5)

                def valor_confirmado(d):
                    nonlocal ultimo_valor
                    campo = self.localizar(chave, xpath, timeout=3, editavel=True)
                    ultimo_valor = str(campo.get_property("value") or "").strip()
                    return campo if ultimo_valor == esperado else False

                campo = WebDriverWait(
                    self.driver, 5, ignored_exceptions=(StaleElementReferenceException,)
                ).until(valor_confirmado)
                campo.send_keys(Keys.TAB)
                time.sleep(0.7)
                # Confirma novamente após a validação do campo pelo SAP.
                WebDriverWait(
                    self.driver, 8, ignored_exceptions=(StaleElementReferenceException,)
                ).until(valor_confirmado)
                console.print(f"[CADASTRO][OK] {chave} confirmado: {ultimo_valor}", markup=False)
                return
            except (TimeoutException, StaleElementReferenceException,
                    ElementClickInterceptedException, ElementNotInteractableException,
                    RuntimeError) as exc:
                ultimo_erro = exc
                console.print(
                    f"[CADASTRO][WARN] {chave} tentativa {tentativa}/3: "
                    f"valor encontrado={ultimo_valor!r}; erro={type(exc).__name__}",
                    markup=False,
                )
                time.sleep(0.7)

        raise RuntimeError(
            f"{chave}: campo não reteve o valor. Esperado={esperado!r}; "
            f"encontrado={ultimo_valor!r}."
        ) from ultimo_erro

    @staticmethod
    def limpar_nome_sap(valor):
        # Somente letras ASCII, números e espaços; sem alterar a configEntrada.
        texto = unicodedata.normalize("NFKD", str(valor))
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        texto = re.sub(r"[^A-Za-z0-9\s]", " ", texto)
        return " ".join(texto.split())

    @staticmethod
    def separar_linha_nome(restante, limite, palavras_completas=True):
        if len(restante) <= limite:
            return restante, ""
        corte = limite
        if palavras_completas:
            espaco = restante.rfind(" ", 0, limite + 1)
            if espaco > 0:
                corte = espaco
        return restante[:corte].rstrip(), restante[corte:].lstrip()

    def resumir_nome_fantasia(self, nome, limite):
        # O nome que já cabe não sofre abreviações.
        if len(nome) <= limite:
            return nome
        abreviacoes = {
            "COMERCIO": "COM", "COMERCIAL": "COM",
            "REPRESENTACAO": "REP", "REPRESENTACOES": "REP",
            "TRANSPORTADORA": "TRANSP", "TRANSPORTADORAS": "TRANSP",
            "TRANSPORTE": "TRANSP", "TRANSPORTES": "TRANSP",
            "DISTRIBUIDORA": "DISTRIB", "DISTRIBUIDORAS": "DISTRIB",
            "DISTRIBUICAO": "DISTRIB",
            "INDUSTRIA": "IND", "INDUSTRIAS": "IND",
            "IMPORTACAO": "IMP", "EXPORTACAO": "EXP",
            "SERVICOS": "SERV", "PRESTADORA": "PREST",
            "CONSTRUTORA": "CONSTR", "CONSTRUCOES": "CONSTR",
            "ADMINISTRACAO": "ADMIN", "ADMINISTRADORA": "ADMIN",
            "EMPREENDIMENTOS": "EMPREEND", "CONSULTORIA": "CONSULT",
        }
        conectivos = {"DE", "DA", "DO", "DAS", "DOS", "E"}
        palavras = nome.split()
        # Remover sufixo societário apenas se houver excesso de caracteres.
        if len(palavras) > 2 and [p.upper() for p in palavras[-2:]] == ["S", "A"]:
            palavras = palavras[:-2]
        elif len(palavras) > 1 and palavras[-1].upper() in {"LTDA", "LIMITADA", "EIRELI", "ME", "EPP", "SA"}:
            palavras = palavras[:-1]
        if len(" ".join(palavras)) <= limite:
            return " ".join(palavras)

        sem_conectivos = [p for p in palavras if p.upper() not in conectivos]
        if sem_conectivos:
            palavras = sem_conectivos
        if len(" ".join(palavras)) <= limite:
            return " ".join(palavras)

        # Abreviar apenas termos genéricos, na ordem original, até caber.
        originais = palavras[:]
        for i, palavra in enumerate(originais):
            abreviada = abreviacoes.get(palavra.upper())
            if abreviada:
                palavras[i] = abreviada
                candidato = " ".join(palavras)
                if len(candidato) <= limite:
                    return candidato

        candidato = " ".join(palavras)
        # Se começa por uma atividade genérica e continua longo, preservar
        # uma palavra distintiva do final (por exemplo, SILVA ou SOUZA).
        if originais[0].upper() in abreviacoes:
            distintivos = [
                i for i, p in enumerate(originais)
                if p.upper() not in abreviacoes and p.upper() not in conectivos
                and len(palavras[i]) <= limite
            ]
            if distintivos:
                escolhidos = {distintivos[-1]}
                for i in range(len(palavras)):
                    tentativa = escolhidos | {i}
                    texto = " ".join(palavras[j] for j in sorted(tentativa))
                    if len(texto) <= limite:
                        escolhidos = tentativa
                return " ".join(palavras[j] for j in sorted(escolhidos))

        # Sem termos genéricos, preservar o início e palavras completas.
        comum, _ = self.separar_linha_nome(candidato, limite)
        return comum

    def nome_fantasia_compartilhado(self, nome_fantasia, xpath_vocativo, xpath_termo_1):
        # Usar o menor maxlength para manter os dois campos idênticos.
        limites = []
        for chave, xpath, padrao in (
            ("vocativo", xpath_vocativo, 50),
            ("termo_cadastro_1", xpath_termo_1, 20),
        ):
            campo = self.localizar(chave, xpath, editavel=True)
            try:
                limite = int(campo.get_attribute("maxlength") or padrao)
                if limite <= 0:
                    limite = padrao
            except (TypeError, ValueError):
                limite = padrao
            limites.append(limite)
        nome = self.limpar_nome_sap(nome_fantasia)
        if not nome:
            raise FalhaNegocio("Nome fantasia sem letras ou números válidos para o SAP.")
        comum = self.resumir_nome_fantasia(nome, min(limites))
        if comum != nome:
            console.print(
                f"[CADASTRO] Nome fantasia ajustado para {min(limites)} caracteres: {comum}",
                markup=False,
            )
        return comum

    def preencher_nome_completo(self, razao_social):
        nome = self.limpar_nome_sap(razao_social).upper()
        if not nome:
            raise FalhaNegocio("Razão social sem letras ou números válidos para o SAP.")
        restante = nome
        campos = []
        for i in range(1, 5):
            if not restante:
                break
            chave = "nome" if i == 1 else f"nome_{i}"
            xpath = f"//input[contains(@lsdata,'txtBUT000-NAME_ORG{i}')]"
            campo = self.localizar(chave, xpath, editavel=True)
            try:
                limite = int(campo.get_attribute("maxlength") or 40)
                if limite <= 0:
                    limite = 40
            except (TypeError, ValueError):
                limite = 40
            linha, restante = self.separar_linha_nome(restante, limite)
            campos.append((chave, xpath, limite, linha))

        if restante:
            # Se manter palavras inteiras desperdiçou espaço, aproveitar os
            # limites de todas as linhas antes de concluir que não cabe.
            restante = nome
            ajustados = []
            for chave, xpath, limite, _ in campos:
                linha, restante = self.separar_linha_nome(
                    restante, limite, palavras_completas=False
                )
                if linha:
                    ajustados.append((chave, xpath, limite, linha))
            if restante:
                raise FalhaNegocio(
                    "Razão social não cabe nas quatro linhas de Nome do SAP."
                )
            campos = ajustados
            console.print("[CADASTRO] Nome longo: necessário dividir palavras para caber nas quatro linhas.")

        for i, (chave, xpath, _, linha) in enumerate(campos, 1):
            self.etapa = f"18: preencher Nome da organização - linha {i}"
            console.print(f"[CADASTRO] Nome linha {i}: {linha}", markup=False)
            self.preencher_nome_organizacao(linha, xpath, chave=chave)
        console.print("[CADASTRO][OK] Nome da organização completo preenchido.")

    def escolher(self, chave, opcao, *rotulos, prefixo=False):
        el = self.localizar(chave, self.campo_xpath(*rotulos), editavel=True)
        if el.tag_name.lower() == "select":
            opcoes = [o for o in Select(el).options if (o.text.strip().startswith(opcao)
                      if prefixo else o.text.strip() == opcao)]
            if len(opcoes) != 1:
                raise RuntimeError(f"Opção ausente ou ambígua: {chave}")
            opcoes[0].click()
        else:
            el.click()
            l = literal(opcao)
            cond = f"starts-with(normalize-space(.),{l})" if prefixo else f"normalize-space(.)={l}"
            # O controle SAP usa opções renderizadas dinamicamente.
            self.localizar(chave + "_opcao", f"//*[@role='option' or @role='listitem'][{cond}]", editavel=True).click()

    def abrir_chrome(self):
        console.print("[CHROME] Inicializando ChromeDriver...")
        service = Service(ChromeDriverManager().install())
        options = webdriver.ChromeOptions()
        options.add_argument("--lang=pt-BR")
        options.add_argument("--log-level=3")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-infobars")
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.maximize_window()
        try:
            capabilities = self.driver.capabilities or {}
            chrome_info = capabilities.get("chrome", {}) or {}
            console.print(f"[CHROME] browserVersion={capabilities.get('browserVersion')}")
            console.print(f"[CHROME] chromedriverVersion={chrome_info.get('chromedriverVersion')}")
        except Exception:
            pass

    def alterar_client_para_800(self):
        # Mesmo campo utilizado pela EmissaoNotaCuponadaSAP.
        campo = WebDriverWait(self.driver, 30).until(
            EC.presence_of_element_located((By.XPATH, self.X_CLIENT)))
        if (campo.get_attribute("value") or "").strip() != "800":
            campo.click()
            campo.send_keys(Keys.CONTROL, "a")
            campo.send_keys(Keys.DELETE)
            campo.send_keys("800")
            time.sleep(0.5)
            if (campo.get_attribute("value") or "").strip() != "800":
                self.driver.execute_script("""
                    const el = arguments[0]; el.value = '800';
                    el.dispatchEvent(new Event('input', {bubbles:true}));
                    el.dispatchEvent(new Event('change', {bubbles:true}));
                """, campo)
        valor = (campo.get_attribute("value") or "").strip()
        console.print(f"[LOGIN] Client SAP: {valor}")
        if valor != "800":
            raise RuntimeError("Não conseguiu definir SAP client 800.")

    def aguardar_inputs_login(self):
        for tentativa in range(1, 31):
            inputs = [
                el for el in self.driver.find_elements(By.CLASS_NAME, self.X_LOGIN_INPUTS)
                if el.is_displayed() and el.is_enabled()
                and el.get_attribute("id") != "CLIENT_FIELD-inner"
            ]
            console.print(f"[LOGIN] tentativa {tentativa}/30 | inputs={len(inputs)}")
            if len(inputs) >= 2:
                return inputs
            time.sleep(1)
        raise RuntimeError("Usuário/senha não encontrados na tela do SAP.")

    def aguardar_botao_login(self):
        for _ in range(10):
            botoes = [
                el for el in self.driver.find_elements(By.ID, self.X_LOGIN_BUTTON)
                if el.is_displayed() and el.is_enabled()
            ]
            if botoes:
                return botoes[0]
            time.sleep(1)
        raise RuntimeError("Botão de login SAP não encontrado.")

    def login(self, usuario, senha):
        console.print("[LOGIN] Iniciando login...")
        self.etapa = "10: definir client SAP 800"
        self.alterar_client_para_800()
        self.etapa = "10: localizar usuário e senha"
        inputs = self.aguardar_inputs_login()
        # Preserva a ordem do robô de referência e, quando disponível,
        # identifica explicitamente o input de senha.
        senhas = [el for el in inputs if el.get_attribute("type") == "password"]
        campo_senha = senhas[0] if len(senhas) == 1 else inputs[1]
        campo_usuario = next((el for el in inputs
                              if el != campo_senha and el.get_attribute("type") != "password"), None)
        if campo_usuario is None:
            raise RuntimeError("Campo de usuário SAP não identificado.")
        campo_usuario.clear()
        campo_usuario.send_keys(usuario)
        campo_senha.clear()
        campo_senha.send_keys(senha)
        time.sleep(0.5)
        self.etapa = "10: clicar login"
        self.aguardar_botao_login().click()
        console.print("[LOGIN] Clique realizado via Selenium.")
        time.sleep(7)
        console.print(f"[SAP] URL após login: {self.driver.current_url}")
        console.print(f"[SAP] Título após login: {self.driver.title}")
        # Clique, por si só, não confirma autenticação.
        def tela_login_fechada(d):
            return not any(el.is_displayed() for el in
                           d.find_elements(By.ID, self.X_LOGIN_BUTTON))
        self.etapa = "10: confirmar autenticação"
        try:
            WebDriverWait(self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)).until(tela_login_fechada)
        except TimeoutException as exc:
            raise RuntimeError("A tela de login continua aberta. Verificar credenciais, client e mensagem SAP.") from exc

    def iniciar(self):
        self.etapa = "10: carregar credenciais DRC"
        cm = CredentialsManager()
        usuario = cm.get_by_key("SAP_USER_DRC")
        senha = cm.get_by_key("SAP_PASSWORD_DRC")
        console.print(f"[INIT] Credencial SAP_USER_DRC carregada? {'SIM' if usuario else 'NÃO'}")
        console.print(f"[INIT] Credencial SAP_PASSWORD_DRC carregada? {'SIM' if senha else 'NÃO'}")
        if not usuario or not senha:
            raise RuntimeError("Credenciais SAP DRC ausentes.")
        self.etapa = "10: abrir Chrome"
        self.abrir_chrome()
        self.etapa = "10: acessar SAP"
        console.print(f"[SAP] URL solicitada: {self.base_url}")
        self.driver.get(self.base_url)
        time.sleep(3)
        console.print(f"[SAP] URL antes do login: {self.driver.current_url}")
        self.login(usuario, senha)
        self.sessao_autenticada = True
        self.etapa = "11: acessar aplicativo de parceiro de negócios"
        self.driver.switch_to.default_content()
        self.abrir_app_bp()
        self.etapa = "11: localizar iframe do BP"
        # O iframe exato é específico do BP, não da Nota Fiscal Cuponada.
        iframe = self.localizar("iframe_bp", "//iframe[contains(@name,'BusinessPartner') or contains(@id,'BusinessPartner')]", timeout=90)
        self.driver.switch_to.frame(iframe)
        console.print("[SAP][OK] Rotina BP carregada.")

    def abrir_app_bp(self):
        # Acesso direto após autenticação, como no robô de nota fiscal.
        # Reaproveita o servidor da sessão SAP, sem depender do tile.
        base = urlsplit(self.driver.current_url or self.base_url)
        if base.scheme != "https" or not base.hostname:
            raise RuntimeError("URL da sessão SAP inválida.")
        parametros = [
            (chave, valor)
            for chave, valor in parse_qsl(base.query, keep_blank_values=True)
            if chave not in ("sap-client", "sap-language", "appState")
        ]
        parametros.extend([("sap-client", "800"), ("sap-language", "PT")])
        url_app = urlunsplit((
            base.scheme,
            base.netloc,
            "/sap/bc/ui2/flp",
            urlencode(parametros),
            "BusinessPartner-maintain?sap-ui-tech-hint=GUI",
        ))
        console.print(f"[SAP] Acessando diretamente a rotina BP: {url_app}", markup=False)
        self.driver.get(url_app)
        try:
            WebDriverWait(self.driver, 45).until(
                lambda d: "BusinessPartner-maintain" in (d.current_url or "")
            )
        except TimeoutException as exc:
            raise RuntimeError("SAP não navegou para BusinessPartner-maintain.") from exc
        console.print("[SAP] URL da rotina BP confirmada; aguardando iframe.")

    def conferir_lista_pesquisa(self, chave, xpath, esperado):
        # Os combos WebGUI têm readonly por design. Ler antes de selecionar.
        campo = self.localizar(chave, xpath)
        atual = (campo.get_attribute("value") or "").strip()
        console.print(f"[BUSCA] {chave}: {atual}")
        if atual == esperado:
            console.print(f"[BUSCA][OK] {chave} já está correto.")
            return

        console.print(f"[BUSCA] Alterando {chave} para {esperado}...")
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
        # O ícone de expansão fica na célula ao lado do input.
        setas = campo.find_elements(
            By.XPATH,
            "./ancestor::td[1]/following-sibling::td[contains(@class,'lsField__helpcontainer')][1]",
        )
        setas = [el for el in setas if el.is_displayed() and el.is_enabled()]
        if len(setas) == 1:
            setas[0].click()
        else:
            campo.click()

        valor = literal(esperado)
        controle = campo.get_attribute("aria-controls")
        caminhos = []
        if controle:
            cid = literal(controle)
            caminhos.append(
                f"//*[@id={cid}]//*[@role='option' and "
                f"(normalize-space(.)={valor} or @title={valor} or @aria-label={valor})]"
            )
            caminhos.append(
                f"//*[@id={cid}]//*[normalize-space(text())={valor}]"
            )
        caminhos.append(
            f"//*[@role='option' or @role='listitem']["
            f"normalize-space(.)={valor} or @title={valor} or @aria-label={valor}]"
        )
        opcao_customizada = self.xpaths.get(chave + "_opcao")
        if opcao_customizada:
            caminhos.insert(0, opcao_customizada)

        def localizar_opcao(d):
            for caminho in caminhos:
                itens = [el for el in d.find_elements(By.XPATH, caminho)
                         if el.is_displayed() and el.is_enabled()]
                if len(itens) == 1:
                    return itens[0]
            return False
        try:
            opcao = WebDriverWait(
                self.driver, 20, ignored_exceptions=(StaleElementReferenceException,)
            ).until(localizar_opcao)
            opcao.click()
        except TimeoutException as exc:
            raise RuntimeError(f"Não encontrou a opção {esperado} no campo {chave}.") from exc

        # O SAP pode recriar o input após a seleção: localizar novamente.
        try:
            WebDriverWait(
                self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: (self.localizar(chave, xpath, timeout=3)
                              .get_attribute("value") or "").strip() == esperado)
        except TimeoutException as exc:
            raise RuntimeError(f"Não confirmou {esperado} no campo {chave}.") from exc
        console.print(f"[BUSCA][OK] {chave}: {esperado}")

    def pesquisar(self):
        self.etapa = "12–14: verificar filtros e buscar CNPJ"
        xpath_pesquisa = (
            "//input[@title='Seleção dos objetos de pesquisa' or "
            "@aria-controls='BUS_LOCA_SRCH01-SEARCH_TYPESAPLBUS_LOCATOR']"
        )
        xpath_para = (
            "//input[@title='Seleção das características de pesquisa' or "
            "@aria-controls='BUS_LOCA_SRCH01-SEARCH_IDSAPLBUS_LOCATOR']"
        )
        self.conferir_lista_pesquisa("pesquisa", xpath_pesquisa, "Parceiro de negócios")
        self.conferir_lista_pesquisa("pesquisar_para", xpath_para, "Termo de pesquisa")

        # Título e nome técnico do input verificados no DevTools.
        self.etapa = "12: preencher termo de pesquisa 2"
        xpath_cnpj = (
            "//input[@title='Termo de pesquisa 2 para parceiro de negócios' or "
            "contains(@lsdata,'txtBUS_JOEL_SEARCH-SEARCH2')]"
        )
        campo = self.localizar("termo_busca_2", xpath_cnpj, editavel=True)
        self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
        campo.click()
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(self.cfg.cnpj)
        if (campo.get_attribute("value") or "").strip() != self.cfg.cnpj:
            raise RuntimeError("Termo pesq.2 não reteve o CNPJ da configEntrada.")
        campo.send_keys(Keys.TAB)
        campo = self.localizar("termo_busca_2", xpath_cnpj)
        if (campo.get_attribute("value") or "").strip() != self.cfg.cnpj:
            raise RuntimeError("SAP alterou o CNPJ após sair do campo.")
        console.print(f"[BUSCA][OK] Termo pesq.2: {self.cfg.cnpj}")

        self.etapa = "12–14: executar busca e verificar duplicidade"
        console.print("[BUSCA] Clicando em Início...")
        # Identificador técnico do botão WebGUI confirmado no DevTools.
        xpath_inicio = "//div[@role='button' and contains(@lsdata,'btnBUS_LOCA_SRCH01-GO')]"
        botao_inicio = self.localizar("inicio_busca", xpath_inicio, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", botao_inicio)
        botao_inicio.click()
        console.print("[BUSCA] Clique em Início enviado; aguardando resultado.")
        msg_xpath = self.xpaths.get("nenhum_bp",
            "//*[normalize-space(text())='Nenhum parceiro de negócio encontrado' or "
            "normalize-space(text())='Nenhum parceiro de negócios encontrado']")
        resultado_xpath = self.xpaths.get(
            "bp_encontrado",
            "//td[@role='gridcell' and contains(@lsdata,'cntlSCREEN_1080_CONTAINER') "
            "and contains(@lsdata,'cell[0]')]",
        )

        def resultado(d):
            # O aviso explícito de ausência tem prioridade sobre linhas antigas.
            if any(e.is_displayed() for e in d.find_elements(By.XPATH, msg_xpath)):
                return "ausente"
            for celula in d.find_elements(By.XPATH, resultado_xpath):
                if not celula.is_displayed():
                    continue
                pn = (celula.text or celula.get_attribute("textContent") or
                      celula.get_attribute("value") or "").strip()
                # A primeira coluna (PN) precisa conter um código numérico.
                # Uma linha vazia, cabeçalho ou placeholder não é resultado.
                if re.fullmatch(r"\d+", pn):
                    console.print(f"[BUSCA] Parceiro existente encontrado. PN: {pn}")
                    return "existente"
            return False
        try:
            encontrado = WebDriverWait(
                self.driver, 60, ignored_exceptions=(StaleElementReferenceException,)
            ).until(resultado)
        except TimeoutException as exc:
            raise RuntimeError("Busca inconclusiva: nenhum cadastro será iniciado.") from exc
        if encontrado == "existente":
            console.print("[BUSCA][FALHA_NEGOCIO] Parceiro já cadastrado!")
            raise FalhaNegocio("Parceiro já cadastrado!")
        self.aguardar_avancar_sem_parceiro(msg_xpath)

    def aguardar_avancar_sem_parceiro(self, msg_xpath):
        self.etapa = "13: aguardar janela de parceiro não encontrado"
        console.print("[BUSCA] Parceiro não encontrado. Aguardando janela...")
        wait = WebDriverWait(
            self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)
        )

        def mensagem_visivel(d):
            return any(el.is_displayed() for el in d.find_elements(By.XPATH, msg_xpath))

        try:
            wait.until(mensagem_visivel)
        except TimeoutException as exc:
            raise RuntimeError("Janela de parceiro não encontrado não ficou disponível.") from exc

        # O WebGUI pode renderizar a mensagem antes de habilitar o rodapé.
        time.sleep(2)
        xpath_avancar = self.xpaths.get(
            "avancar_busca", self.botao_xpath("Avançar", "Avançar (Entrada)")
        )

        def clicar_quando_pronto(d):
            if not mensagem_visivel(d):
                return False
            botoes = [
                el for el in d.find_elements(By.XPATH, xpath_avancar)
                if el.is_displayed() and el.is_enabled()
                and el.get_attribute("aria-disabled") != "true"
            ]
            if len(botoes) != 1:
                return False
            try:
                botoes[0].click()
                return True
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException):
                return False

        try:
            wait.until(clicar_quando_pronto)
            console.print("[BUSCA] Clique em Avançar enviado; aguardando fechar a janela.")
            wait.until(lambda d: not mensagem_visivel(d))
        except TimeoutException as exc:
            raise RuntimeError("Não foi possível avançar ou fechar a janela do SAP.") from exc
        console.print("[BUSCA][OK] Janela fechada. Prosseguindo para Organização.")

    def abrir_organizacao(self):
        self.etapa = "15: abrir criação de organização"
        xpath_organizacao = "//div[@role='button' and @title='Criar organização (Ctrl+F5)']"
        console.print("[SAP] Aguardando botão Organização...")
        botao = self.localizar("organizacao", xpath_organizacao, timeout=60, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", botao)
        botao.click()
        console.print("[SAP] Clique em Organização enviado.")

    def abrir_outros_campos_endereco(self):
        self.etapa = "19: abrir Outros campos do endereço"
        xpath_botao = self.xpaths.get(
            "expandir_endereco", "(//div[@role='button' and @title='Outros campos'])[1]"
        )
        # O input Supl. é um marcador conhecido da área expandida,
        # mesmo quando a configEntrada não contém complemento.
        xpath_marcador = self.xpaths.get(
            "complemento", "//input[contains(@lsdata,'txtADDR1_DATA-HOUSE_NUM2')]"
        )

        def campos_abertos(d):
            return any(el.is_displayed() for el in
                       d.find_elements(By.XPATH, xpath_marcador))

        def clicar_quando_pronto(d):
            # Não clicar novamente se o primeiro clique já abriu os campos.
            if campos_abertos(d):
                return "aberto"
            if d.execute_script("return document.readyState") != "complete":
                return False
            botoes = [
                el for el in d.find_elements(By.XPATH, xpath_botao)
                if el.is_displayed() and el.is_enabled()
                and el.get_attribute("aria-disabled") != "true"
            ]
            if len(botoes) != 1:
                return False
            botao = botoes[0]
            try:
                d.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'nearest'});",
                    botao,
                )
                # Aguardar a área do botão ficar livre de máscaras de carregamento.
                livre = d.execute_script("""
                    const el = arguments[0], r = el.getBoundingClientRect();
                    const alvo = document.elementFromPoint(
                        r.left + r.width / 2, r.top + r.height / 2
                    );
                    return !!alvo && (alvo === el || el.contains(alvo));
                """, botao)
                if not livre:
                    return False
                if campos_abertos(d):
                    return "aberto"
                botao.click()
                return "clicado"
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException):
                return False

        def marcador_pronto(d):
            # A tela pode ser reconstruída logo após o clique.
            return any(el.is_displayed() and el.is_enabled()
                       and el.get_attribute("readonly") is None
                       for el in d.find_elements(By.XPATH, xpath_marcador))

        espera = WebDriverWait(
            self.driver, 60, ignored_exceptions=(StaleElementReferenceException,)
        )
        # O TAB do campo Região pode disparar uma atualização do WebGUI.
        time.sleep(2)
        ultimo_erro = None
        for tentativa in range(1, 4):
            console.print(f"[CADASTRO] Abrindo Outros campos ({tentativa}/3)...")
            try:
                resultado = espera.until(clicar_quando_pronto)
                if resultado == "clicado":
                    console.print("[CADASTRO] Clique enviado; aguardando expansão do endereço...")
                WebDriverWait(
                    self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)
                ).until(campos_abertos)
                # Não avançar enquanto o campo recém-renderizado não estiver editável.
                espera.until(marcador_pronto)
                time.sleep(1)
                espera.until(marcador_pronto)
                console.print("[CADASTRO][OK] Outros campos abertos e disponíveis.")
                return
            except TimeoutException as exc:
                ultimo_erro = exc
                console.print("[CADASTRO] Aguardando nova tentativa de expansão...")
        raise RuntimeError(
            "Não foi possível confirmar a abertura de Outros campos do endereço "
            "(campo Supl. não ficou disponível após 3 tentativas)."
        ) from ultimo_erro

    def cadastrar_dados_gerais(self):
        self.etapa = "16: selecionar Agrupamento"
        c = self.cfg
        xpath_agrupamento = (
            "//input[@title='Agrupamento de parceiros de negócios' or "
            "contains(@lsdata,'cmbBUS_JOEL_MAIN-CREATION_GROUP')]"
        )
        console.print("[CADASTRO] Selecionando Agrupamento: Parceiros pessoa juridica...")

        # Combo readonly: abrir a lista, escolher a opção e conferir o value.
        self.conferir_lista_pesquisa(
            "agrupamento", xpath_agrupamento, "Parceiros pessoa juridica"
        )
        console.print("[CADASTRO][OK] Agrupamento: Parceiros pessoa juridica")

        self.etapa = "18: preencher Nome da organização"
        self.preencher_nome_completo(c.razaoSocial)

        self.etapa = "17–24: dados gerais e fiscais"
        self.etapa = "17: preencher Termo de pesquisa 2"
        xpath_termo_2 = "//input[contains(@lsdata,'txtBUS000FLDS-BU_SORT2_TXT')]"
        console.print(f"[CADASTRO] Preenchendo Termo de pesquisa 2: {c.cnpj}")
        self.preencher("termo_cadastro_2", c.cnpj, xpath=xpath_termo_2)
        console.print("[CADASTRO][OK] Termo de pesquisa 2 preenchido.")
        self.etapa = "18: preparar Vocativo e Termo de pesquisa 1"
        xpath_vocativo = "//input[contains(@lsdata,'txtBUT000-TITLE_LET')]"
        xpath_termo_1 = "//input[contains(@lsdata,'txtBUS000FLDS-BU_SORT1_TXT')]"
        fantasia_sap = self.nome_fantasia_compartilhado(
            c.nomeFantasia, xpath_vocativo, xpath_termo_1
        )
        self.etapa = "18: preencher Vocativo"
        console.print(f"[CADASTRO] Preenchendo Vocativo: {fantasia_sap}")
        self.preencher("vocativo", fantasia_sap, xpath=xpath_vocativo)
        console.print("[CADASTRO][OK] Vocativo preenchido.")

        self.etapa = "18: preencher Termo de pesquisa 1"
        console.print(f"[CADASTRO] Preenchendo Termo de pesquisa 1: {fantasia_sap}")
        self.preencher("termo_cadastro_1", fantasia_sap, xpath=xpath_termo_1)
        console.print("[CADASTRO][OK] Vocativo e Termo de pesquisa 1 preenchidos com o mesmo valor.")
        self.etapa = "19–24: dados gerais e fiscais"
        self.etapa = "19: preencher Rua"
        xpath_rua = "//input[contains(@lsdata,'txtADDR1_DATA-STREET')]"
        console.print(f"[CADASTRO] Preenchendo Rua: {c.logradouro}")
        self.preencher("logradouro", c.logradouro, xpath=xpath_rua)
        console.print("[CADASTRO][OK] Rua preenchida.")
        self.etapa = "19: preencher Número"
        xpath_numero = "//input[contains(@lsdata,'txtADDR1_DATA-HOUSE_NUM1')]"
        console.print(f"[CADASTRO] Preenchendo Número: {c.numero}")
        self.preencher("numero", c.numero, xpath=xpath_numero)
        console.print("[CADASTRO][OK] Número preenchido.")
        self.etapa = "19: preencher Código postal"
        xpath_cep = "//input[contains(@lsdata,'txtADDR1_DATA-POST_CODE1')]"
        console.print(f"[CADASTRO] Preenchendo Código postal: {c.cep}")
        self.preencher("cep", c.cep, xpath=xpath_cep)
        console.print("[CADASTRO][OK] Código postal preenchido.")
        self.etapa = "19: preencher Cidade"
        xpath_cidade = "//input[contains(@lsdata,'txtADDR1_DATA-CITY1')]"
        console.print(f"[CADASTRO] Preenchendo Cidade: {c.municipio}")
        self.preencher("municipio", c.municipio, xpath=xpath_cidade)
        console.print("[CADASTRO][OK] Cidade preenchida.")
        self.etapa = "19: preencher País/região"
        xpath_pais = "//input[contains(@lsdata,'txtADDR1_DATA-COUNTRY')]"
        console.print("[CADASTRO] Preenchendo País/região: BR")
        self.preencher("pais", "BR", xpath=xpath_pais)
        console.print("[CADASTRO][OK] País/região preenchido.")
        self.etapa = "19: preencher Região"
        xpath_regiao = "//input[contains(@lsdata,'ctxtADDR1_DATA-REGION')]"
        console.print(f"[CADASTRO] Preenchendo Região: {c.uf}")
        self.preencher("regiao", c.uf, xpath=xpath_regiao)
        console.print("[CADASTRO][OK] Região preenchida.")
        self.abrir_outros_campos_endereco()
        self.etapa = "20–24: endereço e dados fiscais"
        self.etapa = "20: preencher Bairro"
        xpath_bairro = "//input[contains(@lsdata,'ADDR1_DATA-CITY2')]"
        bairro_sap = self.limitar_texto_sap(
            "bairro", c.bairro, xpath_bairro, 40
        )
        console.print(f"[CADASTRO] Preenchendo Bairro: {bairro_sap}", markup=False)
        self.preencher("bairro", bairro_sap, xpath=xpath_bairro, aceitar_truncamento=True)
        console.print("[CADASTRO][OK] Bairro preenchido.")
        if c.complemento:
            self.etapa = "20: preencher Complemento (Supl.)"
            xpath_complemento = "//input[contains(@lsdata,'txtADDR1_DATA-HOUSE_NUM2')]"
            complemento_sap = self.limitar_texto_sap(
                "complemento", c.complemento, xpath_complemento, 10
            )
            console.print(f"[CADASTRO] Preenchendo Complemento: {complemento_sap}")
            self.preencher("complemento", complemento_sap, xpath=xpath_complemento, aceitar_truncamento=True)
            console.print("[CADASTRO][OK] Complemento preenchido.")
        else:
            console.print("[CADASTRO] Complemento vazio na entrada; campo Supl. não preenchido.")
        self.etapa = "21: selecionar Idioma da comunicação"
        xpath_idioma = (
            "//input[@title='Código de idioma' or "
            "contains(@lsdata,'cmbADDR1_DATA-LANGU') or "
            "@aria-controls='ADDR1_DATA-LANGUSAPLSZA1']"
        )
        console.print("[CADASTRO] Selecionando idioma da comunicação: Português...")
        self.conferir_lista_pesquisa("idioma", xpath_idioma, "Português")
        console.print("[CADASTRO][OK] Idioma: Português")
        self.etapa = "22: preencher Telefone celular"
        xpath_telefone = "//input[contains(@lsdata,'txtSZA1_D0100-MOB_NUMBER')]"
        console.print("[CADASTRO] Preenchendo Telefone celular...")
        telefone = re.sub(r"\D", "", c.telefoneResponsavel)
        telefone_sap = f"{telefone[:2]} {telefone[2:]}" if len(telefone) > 2 else telefone
        self.preencher("telefone", telefone_sap, xpath=xpath_telefone)
        console.print("[CADASTRO][OK] Telefone celular preenchido.")
        self.etapa = "22: preencher E-mail"
        if c.emailResponsavel:
            xpath_email = "//input[contains(@lsdata,'txtSZA1_D0100-SMTP_ADDR')]"
            console.print("[CADASTRO] Preenchendo E-mail...")
            self.preencher("email", c.emailResponsavel, xpath=xpath_email)
            console.print("[CADASTRO][OK] E-mail preenchido.")
        else:
            console.print("[CADASTRO] emailResponsavel vazio; E-mail não preenchido.")
        self.etapa = "23–24: dados fiscais"
        self.clicar("identificacao", "Identificação")
        self.avancar_informacao_se_aparecer()
        self.etapa = "23: preencher tipo de NIF BR1"
        xpath_tipo_br1 = (
            "//*[self::span or self::input][@role='textbox' "
            "and contains(@lsdata,'DFKKBPTAXNUM-TAXTYPE[0,0]')]"
        )
        console.print("[CADASTRO] Preenchendo tipo de NIF: BR1...")
        self.preencher_celula_sap("tipo_br1", "BR1", xpath_tipo_br1)
        console.print("[CADASTRO][OK] Tipo BR1 preenchido.")
        self.etapa = "23: aguardar denominação BR1"
        self.aguardar_denominacao_nif(
            "denominacao_br1",
            "//span[contains(@lsdata,'TFKTAXNUMTYPE_T-TEXT[1,0]')]",
            "BR1",
        )
        self.etapa = "23: preencher NIF longo BR1 (CNPJ)"
        xpath_nif_br1 = (
            "//*[self::span or self::input][@role='textbox' "
            "and contains(@lsdata,'DFKKBPTAXNUM-TAXNUMXL[2,0]')]"
        )
        console.print("[CADASTRO] Preenchendo NIF longo BR1 (CNPJ)...")
        self.preencher_celula_sap("nif_br1", c.cnpj, xpath_nif_br1)
        console.print("[CADASTRO][OK] NIF longo BR1 preenchido.")
        self.etapa = "24: preencher tipo de NIF BR3"
        xpath_tipo_br3 = (
            "//*[self::span or self::input][@role='textbox' "
            "and contains(@lsdata,'DFKKBPTAXNUM-TAXTYPE[0,1]')]"
        )
        console.print("[CADASTRO] Preenchendo tipo de NIF: BR3...")
        self.preencher_celula_sap("tipo_br3", "BR3", xpath_tipo_br3)
        console.print("[CADASTRO][OK] Tipo BR3 preenchido.")
        self.etapa = "24: aguardar denominação BR3"
        self.aguardar_denominacao_nif(
            "denominacao_br3",
            "//span[contains(@lsdata,'TFKTAXNUMTYPE_T-TEXT[1,1]')]",
            "BR3",
        )
        self.etapa = "24: preencher NIF longo BR3 (Inscrição Estadual)"
        xpath_nif_br3 = (
            "//*[self::span or self::input][@role='textbox' "
            "and contains(@lsdata,'DFKKBPTAXNUM-TAXNUMXL[2,1]')]"
        )
        console.print("[CADASTRO] Preenchendo NIF longo BR3 (Inscrição Estadual)...")
        self.preencher_celula_sap("nif_br3", c.inscricaoEstadual, xpath_nif_br3)
        console.print("[CADASTRO][OK] NIF longo BR3 preenchido.")

    def aguardar_denominacao_nif(self, chave, xpath, tipo, timeout=15):
        # A denominação é um GuiLabel: duplo clique quando ainda estiver vazia.
        xpath = self.xpaths.get(chave, xpath)

        def denominacao_pronta(d):
            valores = []
            for el in d.find_elements(By.XPATH, xpath):
                if not el.is_displayed():
                    continue
                texto = (el.get_property("textContent") or "").strip()
                vazio = (el.get_attribute("data-emptytext") or "").strip()
                if texto and normalizar(texto) not in {
                    "em branco", normalizar(vazio), "\u00a0"
                }:
                    valores.append(texto)
            if len(valores) > 1:
                raise RuntimeError(f"Denominação ambígua: {tipo}")
            return valores[0] if valores else False

        def acionar_denominacao(d):
            # Se o SAP já atualizou a denominação, não clicar novamente.
            if denominacao_pronta(d):
                return True
            campos = [
                el for el in d.find_elements(By.XPATH, xpath)
                if el.is_displayed() and el.is_enabled()
            ]
            if len(campos) > 1:
                raise RuntimeError(f"Denominação ambígua: {tipo}")
            if not campos:
                return False
            campo = campos[0]
            d.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});",
                campo,
            )
            # Reproduz os dois cliques realizados manualmente na coluna Denominação.
            try:
                ActionChains(d).double_click(campo).perform()
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException):
                return False
            console.print(f"[CADASTRO] Duplo clique na denominação {tipo}.")
            return True

        try:
            espera = WebDriverWait(
                self.driver, timeout,
                ignored_exceptions=(StaleElementReferenceException,),
            )
            espera.until(acionar_denominacao)
            denominacao = espera.until(denominacao_pronta)
        except TimeoutException as exc:
            raise RuntimeError(
                f"SAP não carregou a denominação do tipo {tipo}."
            ) from exc
        console.print(
            f"[CADASTRO][OK] Denominação {tipo}: {denominacao}",
            markup=False,
        )
        return denominacao

    def avancar_informacao_se_aparecer(self, timeout=10):
        # Após Identificação, o SAP pode mostrar avisos consecutivos.
        # Não reduzir a rua para evitar o aviso: o endereço informado é mantido.
        xpath_avancar = self.xpaths.get(
            "avancar_informacao",
            "//div[@role='button' and @title='Avançar (Entrada)' "
            "and contains(@lsdata,'wnd[1]/tbar[0]/btn[0]')]",
        )
        xpath_info = (
            "//*[normalize-space(.)='Informação' and "
            "not(.//*[normalize-space(.)='Informação'])]"
        )
        xpath_aviso_rua = (
            "//*[contains(normalize-space(.),'campo STREET') and "
            "contains(normalize-space(.),'utilização limitada') and "
            "not(.//*[contains(normalize-space(.),'campo STREET') and "
            "contains(normalize-space(.),'utilização limitada')])]"
        )
        xpath_nif = self.xpaths.get(
            "tipo_br1",
            "//*[self::span or self::input][@role='textbox' "
            "and contains(@lsdata,'DFKKBPTAXNUM-TAXTYPE[0,0]')]",
        )
        xpath_fallback = self.botao_xpath("Avançar", "Avançar (Entrada)")

        def visiveis(d, xpath):
            return [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]

        def informacao(d):
            return bool(visiveis(d, xpath_info) or visiveis(d, xpath_aviso_rua))

        def botoes_visiveis(d):
            botoes = visiveis(d, xpath_avancar)
            # Usar o texto do botão como alternativa somente em janela informativa.
            if not botoes and informacao(d):
                botoes = visiveis(d, xpath_fallback)
            return botoes

        def janela_visivel(d):
            return bool(botoes_visiveis(d) or informacao(d))

        def nif_disponivel(d):
            return not janela_visivel(d) and bool(visiveis(d, xpath_nif))

        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(janela_visivel)
        except TimeoutException:
            console.print("[CADASTRO] Nenhuma janela com Avançar após Identificação.")
            return False

        def clicar_quando_pronto(d, teclado=False):
            if not janela_visivel(d):
                return True
            botoes = botoes_visiveis(d)
            if len(botoes) != 1:
                return False
            botao = botoes[0]
            if not botao.is_enabled() or botao.get_attribute("aria-disabled") == "true":
                return False
            try:
                d.execute_script("arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao)
                if teclado:
                    # ENTER apenas no botão da janela de informação, não na tela geral.
                    botao.send_keys(Keys.ENTER)
                else:
                    botao.click()
                return True
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException):
                return False

        for tentativa in range(1, 5):
            if not janela_visivel(self.driver):
                break
            if tentativa > 1 and not informacao(self.driver):
                # Não confirmar automaticamente um diálogo novo de natureza desconhecida.
                raise RuntimeError("Janela não informativa após Avançar; verificar mensagem SAP.")
            console.print(
                f"[CADASTRO] Janela de informação encontrada. Avançar ({tentativa}/4)..."
            )
            try:
                WebDriverWait(
                    self.driver, 6, ignored_exceptions=(StaleElementReferenceException,)
                ).until(lambda d: clicar_quando_pronto(d, teclado=tentativa % 2 == 0))
            except TimeoutException:
                if not informacao(self.driver):
                    raise RuntimeError("Não foi possível clicar em Avançar após Identificação.")
                try:
                    WebDriverWait(
                        self.driver, 6, ignored_exceptions=(StaleElementReferenceException,)
                    ).until(lambda d: clicar_quando_pronto(d, teclado=True))
                except TimeoutException:
                    continue
            try:
                WebDriverWait(
                    self.driver, 5, ignored_exceptions=(StaleElementReferenceException,)
                ).until(nif_disponivel)
                console.print("[CADASTRO][OK] Janela de informação fechada; Identificação disponível.")
                return True
            except TimeoutException:
                # O mesmo botão pode ser reutilizado em um aviso subsequente.
                if janela_visivel(self.driver):
                    console.print("[CADASTRO][WARN] Aviso ainda visível; verificando janela novamente.")
        try:
            WebDriverWait(
                self.driver, 10, ignored_exceptions=(StaleElementReferenceException,)
            ).until(nif_disponivel)
        except TimeoutException as exc:
            raise RuntimeError(
                "Não foi possível avançar ou liberar a aba Identificação após os avisos SAP."
            ) from exc
        console.print("[CADASTRO][OK] Janela de informação fechada; Identificação disponível.")
        return True

    def ler_bp(self, timeout=60):
        xpath = self.xpaths.get("codigo_bp", self.X_CODIGO_BP)

        def codigo_disponivel(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath)
                      if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Seletor ambíguo: codigo_bp.")
            if not campos:
                return False
            cod_bp = str(campos[0].get_property("value") or "").strip()
            return cod_bp if re.fullmatch(r"[0-9]+", cod_bp) else False

        try:
            return WebDriverWait(
                self.driver, timeout,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(codigo_disponivel)
        except TimeoutException as exc:
            raise RuntimeError("SAP não exibiu código de BP válido após Gravar.") from exc

    def clicar_gravar(self, status_xpath=None, timeout=30):
        xpath_gravar = self.xpaths.get(
            "gravar",
            "//div[@role='button' and "
            "contains(@lsdata,'wnd[0]/tbar[0]/btn[11]')]"
        )
        console.print("[SAP] Localizando botão Gravar (Ctrl+S)...")
        ultimo_id = None
        avisou_stale = False
        contexto_revalidado = False

        def clicar_quando_estavel(d):
            nonlocal ultimo_id, avisou_stale, contexto_revalidado
            clicando = False
            try:
                botoes = [
                    el for el in d.find_elements(By.XPATH, xpath_gravar)
                    if el.is_displayed() and el.is_enabled()
                    and el.get_attribute("aria-disabled") != "true"
                    and el.get_dom_attribute("readonly") is None
                ]
                if len(botoes) > 1:
                    raise RuntimeError("Botão Gravar ambíguo.")
                if not botoes:
                    ultimo_id = None
                    if not contexto_revalidado:
                        contexto_revalidado = True
                        self.garantir_iframe_bp(timeout=min(timeout, 10))
                    return False
                botao = botoes[0]
                # O ENTER pode reconstruir a toolbar. Aguardar o mesmo botão
                # em duas sondagens consecutivas e buscar o elemento novamente.
                if botao.id != ultimo_id:
                    ultimo_id = botao.id
                    return False
                d.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'nearest'});",
                    botao,
                )
                # Armar a confirmação no DOM atual, imediatamente antes do clique.
                # Se o elemento ficou stale, a próxima tentativa arma novo observador.
                if status_xpath:
                    self._observar_status_gravacao(status_xpath)
                self.gravacao_iniciada = True
                clicando = True
                botao.click()
                return True
            except StaleElementReferenceException:
                # A referência não existe mais no DOM; Selenium não pôde
                # executar o clique nessa referência. Rebuscar somente esse erro.
                ultimo_id = None
                contexto_revalidado = False
                if not avisou_stale:
                    console.print("[SAP][WARN] Toolbar atualizada pelo SAP; relocalizando Gravar...")
                    avisou_stale = True
                return False
            except NoSuchFrameException as exc:
                if clicando:
                    raise RuntimeError(
                        "O iframe mudou durante o clique em Gravar. "
                        "Confira a gravação no SAP antes de tentar novamente."
                    ) from exc
                ultimo_id = None
                self.garantir_iframe_bp(timeout=min(timeout, 10))
                return False

        try:
            WebDriverWait(self.driver, timeout, poll_frequency=0.4).until(clicar_quando_estavel)
        except TimeoutException as exc:
            raise RuntimeError("Não foi possível localizar um botão Gravar estável.") from exc
        # Depois de um clique bem-sucedido, nunca reenviar automaticamente.
        console.print("[SAP] Clique em Gravar enviado.")

    def _observar_status_gravacao(self, xp):
        # Registrar apenas alterações de status ocorridas após armar o observador.
        self.driver.execute_script("""
            if (window.__bpObserver) window.__bpObserver.disconnect();
            const xp=arguments[0];
            const nodes=()=> {
              const r=document.evaluate(xp,document,null,XPathResult.ORDERED_NODE_SNAPSHOT_TYPE,null);
              return Array.from({length:r.snapshotLength},(_,i)=>r.snapshotItem(i));
            };
            const message=e=>[e.innerText || "",e.getAttribute("title") || "",
                             e.getAttribute("aria-label") || ""].join(" ").trim();
            let old=new Map(nodes().map(e=>[e,message(e)]));
            window.__bpStatusFresh=new WeakSet();
            window.__bpObserver=new MutationObserver(ms=>{
              const current=nodes();
              for (const e of current) {
                if (!old.has(e) || old.get(e)!==message(e) ||
                    ms.some(m=>m.type!=="attributes" &&
                      (m.target===e || e.contains(m.target)))) {
                  window.__bpStatusFresh.add(e);
                }
              }
              old=new Map(current.map(e=>[e,message(e)]));
            });
            window.__bpObserver.observe(document.documentElement,{
              subtree:true,childList:true,characterData:true,attributes:true,
              attributeFilter:["title","aria-label","class","style"]});
        """, xp)

    def gravar(self, primeira=False):
        # O clique não depende de JSON externo. Se houver seletor validado na VM,
        # ele tem prioridade; caso contrário, procurar a barra de status WebGUI.
        xp = self.xpaths.get("status_gravacao") or (
            "//*[contains(@lsdata,'wnd[0]/sbar') or @role='status' or @role='alert' "
            "or contains(@class,'lsMessageBar') or contains(@class,'lsStatusBar')]"
        )
        ultima_mensagem = ""
        try:
            self.clicar_gravar(status_xpath=xp)
            console.print("[SAP] Aguardando confirmação de gravação...")

            def confirmar(d):
                nonlocal ultima_mensagem
                if primeira and not self.codigo_bp:
                    for el in d.find_elements(By.XPATH, self.xpaths.get("codigo_bp", self.X_CODIGO_BP)):
                        if el.is_displayed():
                            valor = (el.get_attribute("value") or el.text).strip()
                            if re.fullmatch(r"\d+", valor):
                                self.codigo_bp = valor
                                break
                sucesso = False
                for el in d.find_elements(By.XPATH, xp):
                    if not el.is_displayed() or not d.execute_script(
                        "return !!window.__bpStatusFresh && window.__bpStatusFresh.has(arguments[0]);", el
                    ):
                        continue
                    texto = " ".join(filter(None, (
                        el.text, el.get_attribute("title"), el.get_attribute("aria-label")
                    ))).strip()
                    if not texto:
                        continue
                    ultima_mensagem = texto
                    msg = normalizar(texto)
                    if (re.search(r"\b(?:erro|falha|obrigatorio|bloquead[oa])\b", msg)
                            or "sendo processado" in msg
                            or re.search(r"\bnao\b.{0,60}\b(?:gravad[oa]s?|salv[oa]s?|grav(?:ar|ou)|possivel)\b", msg)):
                        raise RuntimeError(f"SAP retornou erro durante a gravação: {texto}")
                    if re.search(r"\b(?:gravad[oa]s?|salv[oa]s?|saved)\b", msg):
                        sucesso = True
                return sucesso and (not primeira or bool(self.codigo_bp))

            WebDriverWait(self.driver, 60, ignored_exceptions=(StaleElementReferenceException,)).until(confirmar)
            console.print("[SAP][OK] Gravação confirmada pelo SAP.")
        except TimeoutException as exc:
            detalhe = f" Última mensagem: {ultima_mensagem}" if ultima_mensagem else ""
            raise RuntimeError(
                "Clique em Gravar enviado, mas não foi possível confirmar a gravação no SAP."
                + detalhe
            ) from exc
        finally:
            if primeira and not self.codigo_bp:
                try:
                    self.codigo_bp = self.ler_bp(timeout=2)
                except Exception:
                    pass
            try:
                self.driver.execute_script("if(window.__bpObserver) window.__bpObserver.disconnect();")
            except Exception:
                LOG.warning("Não foi possível desconectar o observador de gravação.")

    def comutar_exibicao_modificacao(self):
        xpath_comutar = (
            "//div[@role='button' and "
            "contains(@lsdata,'wnd[0]/tbar[1]/btn[6]') "
            "and not(@aria-disabled='true')]"
        )
        console.print("[SAP] Localizando Comutar entre exibição e modificação...")
        botao = self.localizar("comutar", xpath_comutar, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
        )
        botao.click()
        console.print("[SAP][OK] Clique em Comutar enviado.")

    def abrir_lista_funcao_bp(self, timeout=30):
        # GuiComboBox readonly: clicar no input, como no fluxo manual.
        xpath = self.xpaths.get("lista_funcao_bp", self.X_FUNCAO_BP)

        def lista_aberta(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Função PN ambíguo.")
            if not campos:
                return False
            controle = campos[0].get_attribute("aria-controls")
            xp = (
                f"//*[@id={literal(controle)}]//*[@role='option']"
                if controle else "//*[@role='option']"
            )
            opcoes = [el for el in d.find_elements(By.XPATH, xp) if el.is_displayed()]
            # aria-controls pode mudar quando o SAP recria o menu.
            if not opcoes and controle:
                opcoes = [el for el in d.find_elements(By.XPATH, "//*[@role='option']")
                          if el.is_displayed()]
            return bool(opcoes)

        console.print("[SAP] Localizando a lista de funções do BP...")
        for acao in ("campo", "seta", "teclado"):
            if lista_aberta(self.driver):
                console.print("[SAP][OK] Lista de funções do BP aberta.")
                return
            campo = self.localizar("lista_funcao_bp", xpath, timeout=timeout)
            try:
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
                )
                if acao == "campo":
                    campo.click()
                elif acao == "seta":
                    setas = campo.find_elements(
                        By.XPATH,
                        "./ancestor::td[1]/following-sibling::td[contains(@class,'lsField__helpcontainer')][1]",
                    )
                    setas = [el for el in setas if el.is_displayed() and el.is_enabled()]
                    if len(setas) != 1:
                        continue
                    setas[0].click()
                else:
                    campo.send_keys(Keys.ALT, Keys.ARROW_DOWN)
                WebDriverWait(
                    self.driver, min(timeout, 5),
                    ignored_exceptions=(StaleElementReferenceException,),
                ).until(lista_aberta)
                console.print(f"[SAP][OK] Lista de funções do BP aberta ({acao}).")
                return
            except (TimeoutException, StaleElementReferenceException,
                    ElementClickInterceptedException, ElementNotInteractableException):
                console.print(f"[SAP][WARN] Lista não abriu via {acao}; verificando novamente.")
        if lista_aberta(self.driver):
            return
        raise RuntimeError("Não foi possível abrir a lista de funções do BP.")

    def selecionar_funcao_flcu00(self, timeout=30):
        codigo = "FLCU00"
        descricao = "Cliente (contab.financ.)"
        xpath = self.xpaths.get("lista_funcao_bp", self.X_FUNCAO_BP)

        def corresponde(valor):
            valor = " ".join(str(valor or "").split())
            if valor.startswith(codigo + " "):
                valor = valor[len(codigo):].strip()
            if valor.endswith("(novo)"):
                valor = valor[:-len("(novo)")].rstrip()
            return valor == descricao

        def campo_visivel(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Função PN ambíguo.")
            return campos[0] if campos else None

        def funcao_confirmada(d):
            campo = campo_visivel(d)
            return bool(campo and corresponde(campo.get_property("value") or campo.get_attribute("value")))

        if funcao_confirmada(self.driver):
            console.print("[SAP][OK] FLCU00 já selecionada.")
            return

        def localizar_opcao(d):
            campo = campo_visivel(d)
            controle = campo.get_attribute("aria-controls") if campo else None
            caminhos = []
            if controle:
                caminhos.append(f"//*[@id={literal(controle)}]//*[@role='option']")
            caminhos.append("//*[@role='option']")
            for caminho in caminhos:
                opcoes = []
                for el in d.find_elements(By.XPATH, caminho):
                    if not el.is_displayed() or not el.is_enabled():
                        continue
                    # O texto é o critério principal; o código nunca substitui a descrição.
                    chave = (el.get_attribute("data-itemkey") or "").strip()
                    if chave and chave != codigo:
                        continue
                    if corresponde(el.text) or corresponde(el.get_attribute("data-itemvalue2")):
                        opcoes.append(el)
                if len(opcoes) > 1:
                    raise RuntimeError("Opção Cliente (contab.financ.) ambígua.")
                if opcoes:
                    return opcoes[0]
            return False

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        self.abrir_lista_funcao_bp(timeout=timeout)
        console.print(f"[SAP] Selecionando pelo texto: {descricao}...")
        try:
            opcao = espera.until(localizar_opcao)
        except TimeoutException as exc:
            raise RuntimeError("Opção Cliente (contab.financ.) não encontrada na lista aberta.") from exc
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", opcao
        )
        opcao.click()
        console.print(f"[SAP] Clique na opção {descricao} enviado.")
        try:
            espera.until(funcao_confirmada)
        except TimeoutException as exc:
            raise RuntimeError("Opção Cliente (contab.financ.) clicada, mas não confirmada pelo SAP.") from exc
        console.print(f"[SAP][OK] Função {codigo} confirmada.")

    def selecionar_funcao_flcu01(self, timeout=30):
        # IT 37: selecionar Cliente (vendas) pela descrição exata.
        # Não confundir com Cliente (contab.financ.), do item 29.
        descricao = "Cliente"
        xpath = self.xpaths.get(
            "lista_funcao_cliente", "//input[@title='Função PN para utilização tela']"
        )

        def funcao_confirmada(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath)
                      if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Função PN ambíguo.")
            if not campos:
                return False
            campo = campos[0]
            valor = " ".join(str(campo.get_property("value") or
                                 campo.get_attribute("value") or "").split())
            if valor.startswith("FLCU01 "):
                valor = valor[len("FLCU01 "):].strip()
            return valor in (descricao, descricao + " (novo)")

        if funcao_confirmada(self.driver):
            console.print("[SAP][OK] Função Cliente já selecionada.")
            return

        campo = self.localizar("lista_funcao_cliente", xpath, timeout=timeout)
        controle = campo.get_attribute("aria-controls")
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
        )
        console.print("[SAP] Abrindo lista de funções para selecionar Cliente...")
        campo.click()

        cond = f"@role='option' and normalize-space(.)={literal(descricao)}"
        caminhos = []
        if controle:
            caminhos.append(f"//*[@id={literal(controle)}]//*[{cond}]")
        caminhos.append(f"//*[{cond}]")

        def localizar_opcao(d):
            for caminho in caminhos:
                opcoes = [el for el in d.find_elements(By.XPATH, caminho)
                          if el.is_displayed() and el.is_enabled()]
                if len(opcoes) > 1:
                    raise RuntimeError("Opção Cliente ambígua na lista de funções.")
                if opcoes:
                    return opcoes[0]
            return False

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        try:
            opcao = espera.until(localizar_opcao)
        except TimeoutException as exc:
            raise RuntimeError("Opção Cliente não encontrada na lista de funções do SAP.") from exc
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", opcao
        )
        opcao.click()
        console.print("[SAP] Clique na opção Cliente enviado.")
        try:
            espera.until(funcao_confirmada)
        except TimeoutException as exc:
            raise RuntimeError("Opção Cliente clicada, mas o SAP não confirmou a função.") from exc
        console.print("[SAP][OK] Função Cliente confirmada.")

    def abrir_dados_fiscais_cliente(self, timeout=30):
        xpath_aba = (
            "//div[@role='tab' and "
            ".//span[normalize-space(.)='Cliente: dados fiscais']]"
        )
        xpath = self.xpaths.get("dados_fiscais", xpath_aba)
        console.print("[SAP] Localizando aba Cliente: dados fiscais...")
        aba = self.localizar("dados_fiscais", xpath_aba, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});",
                aba,
            )
            aba.click()

        def aba_selecionada(d):
            abas = [el for el in d.find_elements(By.XPATH, xpath)
                    if el.is_displayed()]
            if len(abas) > 1:
                raise RuntimeError("Aba Cliente: dados fiscais ambígua.")
            return bool(abas and abas[0].get_attribute("aria-selected") == "true")

        try:
            WebDriverWait(
                self.driver, timeout,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(aba_selecionada)
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou abertura da aba Cliente: dados fiscais.") from exc
        console.print("[SAP][OK] Aba Cliente: dados fiscais selecionada.")

    def preencher_categoria_cfop(self):
        xpath_cfop = "//input[contains(@lsdata,'ctxtGS_KNA1-CFOPC')]"
        console.print("[SAP] Preenchendo categoria CFOP cliente: 7...")
        self.preencher("cfop", "7", xpath=xpath_cfop)
        console.print("[SAP][OK] Categoria CFOP cliente preenchida.")

    def preencher_cnae_fiscal(self):
        xpath_cnae = "//input[contains(@lsdata,'ctxtGS_KNA1-CNAE')]"
        console.print(f"[SAP] Preenchendo CNAE fiscal: {self.cfg.cnae}...")
        self.preencher("cnae", self.cfg.cnae, xpath=xpath_cnae)
        console.print("[SAP][OK] CNAE fiscal preenchido.")

    def preencher_natureza_juridica(self):
        xpath_natureza = "//input[contains(@lsdata,'ctxtGS_KNA1-LEGALNAT')]"
        console.print(f"[SAP] Preenchendo Natureza Jurídica: {self.cfg.naturezaJuridica}...")
        self.preencher("natureza", self.cfg.naturezaJuridica, xpath=xpath_natureza)
        console.print("[SAP][OK] Natureza Jurídica preenchida.")

    def preencher_contribuinte_icms(self):
        xpath_icms = "//input[contains(@lsdata,'ctxtGS_KNA1-ICMSTAXPAY')]"
        ie = (self.cfg.inscricaoEstadual or "").strip().upper()
        icms = "9" if ie in ("", "ISENTO", "ISENTA") else "1"
        console.print(f"[SAP] Preenchendo Contribuinte ICMS: {icms}...")
        self.preencher("icms", icms, xpath=xpath_icms)
        console.print("[SAP][OK] Contribuinte ICMS preenchido.")

    def configurar_fiscal(self):
        self.etapa = "28–31: FLCU00 dados fiscais"
        self.comutar_exibicao_modificacao()
        self.selecionar_funcao_flcu00()
        self.abrir_dados_fiscais_cliente()
        self.preencher_categoria_cfop()
        self.preencher_cnae_fiscal()
        self.preencher_natureza_juridica()
        self.preencher_contribuinte_icms()
        self.gravar()

    def xpath_campo_empresa(self):
        # Pesquisar apenas inputs e rótulos, sem varrer todos os elementos
        # da página para cada candidato do XPath.
        return (
            "//input[contains(@lsdata,'BUKRS') and "
            "(contains(@lsdata,'SAPLCVI_FS_UI_CUSTOMER_CC') or "
            "contains(@lsdata,'GS_KNB1-BUKRS'))]"
            " | //input[@title='Empresa' or @title='Empresa:' or @title='Empresa:*' "
            "or @aria-label='Empresa' or @aria-label='Empresa:' or @aria-label='Empresa:*']"
            " | //input[@id=//label[normalize-space(.)='Empresa' "
            "or normalize-space(.)='Empresa:']/@for]"
            " | //input[@aria-labelledby=//label[@id and "
            "(normalize-space(.)='Empresa' or normalize-space(.)='Empresa:')]/@id]"
            " | //input[@aria-labelledby=//*[(@id) and "
            "(self::span or self::div) and "
            "(normalize-space(.)='Empresa' or normalize-space(.)='Empresa:' "
            "or normalize-space(.)='Empresa:*')]/@id]"
        )

    def abrir_empresa(self, timeout=30):
        xpath_campo = self.xpaths.get("empresa", self.xpath_campo_empresa())
        xpath_toolbar = (
            "//*[@role='button' and (@data-toolbaritem-id or "
            "contains(@lsdata,'/tbar[1]/')) and "
            "(normalize-space(.)='Empresa' or @aria-label='Empresa' "
            "or @title='Empresa' or contains(@lsdata, '\"0\":\"Empresa\"') "
            "or .//span[normalize-space(.)='Empresa'])]"
        )
        xpath_generico = self.botao_xpath("Empresa")
        xpath_marcador = (
            "//input[contains(@lsdata,'ctxtGS_KNB1-AKONT')] | "
            "//*[@role='tab' and contains(normalize-space(.),'Cliente: administração conta')]"
        )

        def campo_disponivel(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath_campo)
                      if el.is_displayed() and el.is_enabled()
                      and el.tag_name.lower() == "input"
                      and el.get_attribute("readonly") is None
                      and el.get_attribute("aria-disabled") != "true"
                      and "GS_KNA1-LEGALNAT" not in (el.get_attribute("lsdata") or "")]
            if len(campos) > 1:
                raise RuntimeError("Campo Empresa ambíguo.")
            return campos[0] if campos else False

        def tela_empresa(d):
            # A aba contábil é um marcador rápido; só procurar o input
            # quando ainda não houver marcador da tela.
            return bool(any(el.is_displayed() for el in d.find_elements(By.XPATH, xpath_marcador))
                        or campo_disponivel(d))

        def localizar_botao(d):
            caminhos = [self.xpaths.get("empresa_botao"), xpath_toolbar, xpath_generico]
            for xp in dict.fromkeys(x for x in caminhos if x):
                botoes = [el for el in d.find_elements(By.XPATH, xp)
                          if el.is_displayed() and el.is_enabled()
                          and el.get_attribute("aria-disabled") != "true"]
                if len(botoes) > 1:
                    raise RuntimeError("Botão Empresa ambíguo.")
                if botoes:
                    return botoes[0]
            return False

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        console.print("[SAP] Localizando botão Empresa...")
        for tentativa, acao in enumerate(("clique", "ActionChains", "ENTER"), 1):
            if tela_empresa(self.driver):
                break
            try:
                botao = WebDriverWait(
                    self.driver, min(timeout, 5),
                    ignored_exceptions=(StaleElementReferenceException,),
                ).until(localizar_botao)
                console.print(
                    f"[SAP] Botão Empresa localizado: {botao.get_attribute('id') or '(sem ID)'}; "
                    f"tentativa {tentativa}/3 ({acao}).", markup=False
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
                )
                if tela_empresa(self.driver):
                    break
                if acao == "clique":
                    botao.click()
                elif acao == "ActionChains":
                    ActionChains(self.driver).move_to_element(botao).click().perform()
                else:
                    botao.send_keys(Keys.ENTER)
                console.print("[SAP] Ação enviada; aguardando tela de Empresa...")
                WebDriverWait(
                    self.driver, min(timeout, 8),
                    ignored_exceptions=(StaleElementReferenceException,),
                ).until(tela_empresa)
                break
            except (TimeoutException, ElementClickInterceptedException,
                    ElementNotInteractableException, StaleElementReferenceException):
                console.print(f"[SAP][WARN] Empresa não abriu via {acao}; verificando novamente.")
        try:
            espera.until(campo_disponivel)
        except TimeoutException as exc:
            raise RuntimeError(
                "SAP não confirmou a abertura da tela de Empresa com o campo de código editável. "
                "Verificar o HTML do botão Empresa e do campo Empresa."
            ) from exc
        console.print("[SAP][OK] Tela de Empresa aberta e campo disponível.")

    def preencher_empresa_1000(self):
        xpath_empresa = self.xpath_campo_empresa()
        campo = self.localizar("empresa", xpath_empresa, timeout=30, editavel=True)
        if campo.tag_name.lower() != "input" or "GS_KNA1-LEGALNAT" in (campo.get_attribute("lsdata") or ""):
            raise RuntimeError("Seletor Empresa inválido: não preencher Natureza Jurídica.")
        console.print("[SAP] Preenchendo Empresa: 1000...")
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});",
            campo,
        )
        campo.click()
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys("1000")
        if str(campo.get_property("value") or "").strip() != "1000":
            raise RuntimeError("Campo Empresa não reteve o código 1000.")
        campo.send_keys(Keys.ENTER)
        console.print("[SAP][OK] Empresa 1000 preenchida e ENTER enviado.")

    def preencher_conta_conciliacao(self):
        xpath_conta = "//input[contains(@lsdata,'ctxtGS_KNB1-AKONT')]"
        console.print("[SAP] Preenchendo Conta de conciliação: 11211001...")
        self.preencher("conciliacao", "11211001", xpath=xpath_conta)
        console.print("[SAP][OK] Conta de conciliação preenchida.")

    def preencher_grupo_tesouraria(self):
        xpath_tesouraria = "//input[contains(@lsdata,'ctxtGS_KNB1-FDGRV')]"
        console.print("[SAP] Preenchendo Grupo de administração de tesouraria: E1...")
        self.preencher("tesouraria", "E1", xpath=xpath_tesouraria)
        console.print("[SAP][OK] Grupo de administração de tesouraria preenchido.")

    def abrir_transacoes_pagamento(self, timeout=30):
        xpath_aba = (
            "//div[@role='tab' and "
            ".//span[normalize-space(.)='Cliente: transações pagamento']]"
        )
        xpath = self.xpaths.get("transacoes_pagamento", xpath_aba)
        console.print("[SAP] Localizando aba Cliente: transações pagamento...")
        aba = self.localizar("transacoes_pagamento", xpath_aba, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});",
                aba,
            )
            aba.click()

        def aba_selecionada(d):
            abas = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
            if len(abas) > 1:
                raise RuntimeError("Aba Cliente: transações pagamento ambígua.")
            return bool(abas and abas[0].get_attribute("aria-selected") == "true")

        try:
            WebDriverWait(
                self.driver, timeout,
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(aba_selecionada)
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou abertura da aba Cliente: transações pagamento.") from exc
        console.print("[SAP][OK] Aba Cliente: transações pagamento selecionada.")

    def preencher_condicao_pagamento_empresa(self):
        xpath_pagamento = "//input[contains(@lsdata,'ctxtGS_KNB1-ZTERM')]"
        console.print("[SAP] Preenchendo Condições pgto.: C000...")
        self.preencher("condicao_pag_empresa", "C000", xpath=xpath_pagamento)
        console.print("[SAP][OK] Condições pgto. preenchidas.")

    def preencher_formas_pagamento(self):
        xpath_formas = "//input[contains(@lsdata,'ctxtGS_KNB1-ZWELS')]"
        console.print("[SAP] Preenchendo Formas de pagamento: 56...")
        self.preencher("formas_pagamento", "56", xpath=xpath_formas)
        console.print("[SAP][OK] Formas de pagamento preenchidas.")

    def preencher_banco_empresa(self):
        xpath_banco = "//input[contains(@lsdata,'ctxtGS_KNB1-HBKID')]"
        console.print("[SAP] Preenchendo Banco da empresa: BB001...")
        self.preencher("banco", "BB001", xpath=xpath_banco)
        console.print("[SAP][OK] Banco da empresa preenchido.")

    def abrir_aba_correspondencia(self, timeout=30):
        xpath = (
            "//div[@role='tab' and "
            ".//span[normalize-space(.)='Cliente: correspondência']]"
        )
        aba = self.localizar("cliente_correspondencia", xpath, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            if not aba.is_enabled() or aba.get_attribute("aria-disabled") == "true":
                raise RuntimeError("Aba Cliente: correspondência está desabilitada.")
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", aba
            )
            aba.click()
            console.print("[SAP] Clique na aba Cliente: correspondência realizado.")

        xpath = self.xpaths.get("cliente_correspondencia", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: any(
                el.is_displayed() and el.get_attribute("aria-selected") == "true"
                for el in d.find_elements(By.XPATH, xpath)
            ))
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou abertura da aba Cliente: correspondência.") from exc
        console.print("[SAP][OK] Aba Cliente: correspondência selecionada.")

    def preencher_procedimento_advertencia(self, timeout=30):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNB5-MAHNA')]"
        valor_esperado = "1003"
        campo = self.localizar("procedimento_advertencia", xpath, timeout=timeout)
        if str(campo.get_property("value") or "").strip() == valor_esperado:
            console.print("[SAP][OK] Procedimento de advertência já preenchido: 1003.")
            return
        if (not campo.is_enabled() or campo.get_dom_attribute("readonly") is not None
                or campo.get_attribute("aria-disabled") == "true"
                or campo.get_attribute("aria-readonly") == "true"):
            raise RuntimeError("Procedimento de advertência bloqueado pelo SAP e valor 1003 não preenchido.")

        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
        )
        campo.click()
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(valor_esperado)
        if str(campo.get_property("value") or "").strip() != valor_esperado:
            raise RuntimeError("Procedimento de advertência não reteve 1003.")
        campo.send_keys(Keys.ENTER)
        console.print("[SAP] ENTER enviado no Procedimento de advertência.")

        def confirmado(d):
            campos = [el for el in d.find_elements(
                By.XPATH, self.xpaths.get("procedimento_advertencia", xpath)
            ) if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Procedimento de advertência ambíguo.")
            return bool(campos and str(campos[0].get_property("value") or "").strip() == valor_esperado)

        try:
            WebDriverWait(self.driver, timeout, ignored_exceptions=(
                StaleElementReferenceException,
            )).until(confirmado)
        except TimeoutException as exc:
            raise RuntimeError("Procedimento de advertência não reteve 1003 após ENTER.") from exc
        console.print("[SAP][OK] Procedimento de advertência preenchido: 1003.")

    def configurar_correspondencia(self):
        # Somente cadastrar procedimento de advertência se houver emailResponsavel.
        if not (self.cfg.emailResponsavel or "").strip():
            console.print("[SAP] emailResponsavel vazio; Cliente: correspondência e procedimento 1003 ignorados.")
            return
        self.etapa = "36: abrir aba Cliente: correspondência"
        self.abrir_aba_correspondencia()
        self.etapa = "36: preencher Procedimento de advertência 1003 e confirmar com ENTER"
        self.preencher_procedimento_advertencia()

    def configurar_empresa(self):
        self.etapa = "32–36: empresa e pagamentos"
        self.abrir_empresa()
        self.preencher_empresa_1000()
        self.preencher_conta_conciliacao()
        self.preencher_grupo_tesouraria()
        self.abrir_transacoes_pagamento()
        self.preencher_condicao_pagamento_empresa()
        self.preencher_formas_pagamento()
        self.preencher_banco_empresa()
        self.configurar_correspondencia()
        self.gravar()

    def abrir_vendas_distribuicao(self, timeout=30):
        # IT 37: botão SAP identificado pelo SID e descrição estável em lsdata.
        xpath = (
            "//div[@role='button' and "
            "contains(@lsdata,'wnd[0]/tbar[1]/btn[26]') and "
            "contains(@lsdata,'Vendas e distribuição')]"
        )
        console.print("[SAP] Localizando botão Vendas e distribuição...")
        botao = self.localizar("vendas_distribuicao", xpath, timeout=timeout, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
        )
        botao.click()
        console.print("[SAP][OK] Clique em Vendas e distribuição enviado.")


    def preencher_area_vendas_direta(self, timeout=30):
        # IT 38–40: preencher o cabeçalho da tela de Vendas e distribuição.
        # Não abrir Áreas de vendas, ajuda F4, grade de seleção ou Transferir.
        self.garantir_iframe_bp(timeout=timeout)
        campos = (
            ("organizacao_vendas", "Organização de vendas", "1000",
             "//input[contains(@lsdata,'ctxtRF02D-VKORG')]"),
            ("canal_distribuicao", "Canal de distribuição", "10",
             "//input[contains(@lsdata,'ctxtRF02D-VTWEG')]"),
            ("setor_atividade", "Setor de atividade", self.cfg.setorAtividade,
             "//input[contains(@lsdata,'ctxtRF02D-SPART')]"),
        )

        for chave, rotulo, valor, xpath in campos:
            self.etapa = f"38–40: preencher {rotulo} {valor}"
            console.print(f"[SAP] Preenchendo {rotulo}: {valor}...")
            campo = self.localizar(chave, xpath, timeout=timeout, editavel=True)
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
            )
            campo.click()
            campo.send_keys(Keys.CONTROL, "a")
            campo.send_keys(Keys.DELETE)
            campo.send_keys(valor)
            if str(campo.get_property("value") or "").strip() != valor:
                raise RuntimeError(f"{rotulo} não reteve o código {valor}.")
            console.print(f"[SAP][OK] {rotulo}: {valor}.")

        # O último campo permanece em foco; ENTER valida a combinação no SAP.
        self.etapa = "40: confirmar área de vendas com ENTER"
        campo.send_keys(Keys.ENTER)
        console.print("[SAP] ENTER enviado; aguardando área de vendas e Grupo de preço...")

        def area_confirmada(d):
            for chave, _, valor, xpath in campos:
                encontrados = [el for el in d.find_elements(By.XPATH, self.xpaths.get(chave, xpath))
                               if el.is_displayed()]
                if len(encontrados) != 1:
                    return False
                if str(encontrados[0].get_property("value") or "").strip() != valor:
                    return False
            xpath_grupo = self.xpaths.get(
                "grupo_preco", "//input[contains(@lsdata,'ctxtGS_KNVV-KONDA')]"
            )
            grupos = [el for el in d.find_elements(By.XPATH, xpath_grupo)
                      if el.is_displayed() and el.is_enabled()
                      and el.get_attribute("readonly") is None]
            return len(grupos) == 1

        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(area_confirmada)
        except TimeoutException as exc:
            raise RuntimeError(
                f"SAP não confirmou a área de vendas 1000/10/{self.cfg.setorAtividade} "
                "após ENTER ou Grupo de preço não está editável."
            ) from exc
        console.print(
            f"[SAP][OK] Área de vendas 1000/10/{self.cfg.setorAtividade} confirmada."
        )

    def abrir_areas_vendas(self, timeout=30):
        # IT 38: a descrição do tooltip varia conforme as áreas já existentes.
        xpath = (
            "//div[@role='button' and "
            "contains(@lsdata,'SAPLCVI_FS_UI_CUSTOMER_SALES:0001/btnPUSH_SA')]"
        )
        console.print("[SAP] Localizando botão Áreas de vendas...")
        botao = self.localizar("areas_vendas", xpath, timeout=timeout, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
        )
        botao.click()
        console.print("[SAP][OK] Clique em Áreas de vendas enviado.")

    def abrir_pesquisa_organizacao_vendas(self, timeout=30):
        # IT 39: ajuda de pesquisa da primeira linha da grade de áreas de vendas.
        # No popup recém-aberto, o SAP já mantém o campo Org.vendas em foco.
        xpath = (
            "//span[@id='ls-inputfieldhelpbutton' and @ct='IB' and "
            "contains(concat(' ',normalize-space(@class),' '),' lsField--table ')]"
        )
        console.print("[SAP] Localizando ajuda de pesquisa de Org.vendas...")
        botao = self.localizar("ajuda_org_vendas", xpath, timeout=timeout, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
        )
        botao.click()
        console.print("[SAP][OK] Clique na ajuda de pesquisa de Org.vendas enviado.")

    def garantir_iframe_bp(self, timeout=30):
        # SAP WebGUI está dentro do iframe da aplicação Fiori.
        # Não navegar nem recarregar o iframe: preservar o popup aberto.
        nome_iframe = "application-BusinessPartner-maintain-iframe"

        def contexto(d):
            try:
                return d.execute_script("""
                    return {
                        nome: window.name || '',
                        canvas: !!document.getElementById('webguiPage0-canvas'),
                        grade: !!document.querySelector('tr[role="row"][id^="SHresultgrid"]')
                    };
                """) or {}
            except (NoSuchFrameException, StaleElementReferenceException):
                return {}

        def dentro_bp(d):
            estado = contexto(d)
            return bool(estado.get("grade") or (
                estado.get("canvas") and (
                    not estado.get("nome") or "BusinessPartner" in estado["nome"]
                )
            ))

        if dentro_bp(self.driver):
            console.print("[SAP][OK] Contexto do iframe BusinessPartner confirmado.")
            return

        console.print("[SAP] Reentrando no iframe application-BusinessPartner-maintain-iframe...")
        self.driver.switch_to.default_content()
        caminhos = [
            f"//iframe[@name={literal(nome_iframe)} or @id={literal(nome_iframe)}]",
            self.xpaths.get("iframe_bp"),
            "//iframe[contains(@name,'BusinessPartner') or contains(@id,'BusinessPartner')]",
        ]

        def entrar(d):
            for xpath in dict.fromkeys(x for x in caminhos if x):
                frames = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
                if len(frames) > 1:
                    raise RuntimeError("Mais de um iframe BusinessPartner visível.")
                if frames:
                    try:
                        d.switch_to.frame(frames[0])
                        return True
                    except (NoSuchFrameException, StaleElementReferenceException):
                        return False
            return False

        espera = WebDriverWait(
            self.driver, timeout,
            ignored_exceptions=(StaleElementReferenceException, NoSuchFrameException),
        )
        try:
            espera.until(entrar)
            espera.until(dentro_bp)
        except TimeoutException as exc:
            raise RuntimeError("Iframe BusinessPartner não localizado ou WebGUI não carregado.") from exc
        console.print("[SAP][OK] Iframe BusinessPartner selecionado; contexto WebGUI confirmado.")

    def filtrar_area_global(self, timeout=30):
        # Fallback da ajuda de valores Organização vendas (1).
        # Não preencher filtros da tela principal: escopo ancorado ao OK do popup.
        xpath_ok = "//div[@role='button' and contains(@lsdata,'gridRESULT/tbar/btnCOPY')]"
        script_filtros = r"""
            const ok = arguments[0];
            const visivel = e => e && e.getClientRects().length > 0
                && getComputedStyle(e).visibility !== 'hidden';
            const norm = v => String(v ?? '').normalize('NFD')
                .replace(/[\u0300-\u036f]/g, '').toLowerCase()
                .replace(/[:*]/g, '').replace(/\s+/g, ' ').trim();
            const rotulos = {
                org: ['organizacao vendas', 'organizacao de vendas'],
                canal: ['canal distribuicao', 'canal de distribuicao'],
                setor: ['setor de atividade', 'setor atividade']
            };
            for (let root = ok.parentElement; root && root !== document.body; root = root.parentElement) {
                if (!root.querySelector('tr[role="row"][id^="SHresultgrid"]')) continue;
                if (!norm(root.innerText).includes('organizacao vendas')) continue;
                const inputs = Array.from(root.querySelectorAll('input')).filter(
                    e => visivel(e) && !e.disabled && !e.readOnly && e.type !== 'hidden'
                );
                const campos = {};
                for (const [chave, nomes] of Object.entries(rotulos)) {
                    const matches = inputs.filter(e => {
                        const refs = (e.getAttribute('aria-labelledby') || '').split(/\s+/)
                            .map(id => document.getElementById(id)).filter(l => l && root.contains(l));
                        const labels = Array.from(e.labels || []).filter(l => root.contains(l));
                        const textos = [e.title, e.getAttribute('aria-label'),
                            ...refs.map(l => l.innerText || l.textContent),
                            refs.map(l => l.innerText || l.textContent).join(' '),
                            ...labels.map(l => l.innerText || l.textContent)];
                        return textos.some(t => nomes.includes(norm(t)));
                    });
                    if (matches.length !== 1) break;
                    campos[chave] = matches[0];
                }
                const inicio = Array.from(root.querySelectorAll('button,[role="button"]'))
                    .filter(e => visivel(e) && !e.disabled && e.getAttribute('aria-disabled') !== 'true'
                        && [e.innerText, e.getAttribute('aria-label'), e.title].some(t => norm(t) === 'inicio'));
                if (Object.keys(campos).length === 3 && inicio.length === 1) {
                    if (new Set(Object.values(campos)).size !== 3) continue;
                    return {...campos, inicio: inicio[0]};
                }
            }
            return null;
        """
        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )

        def localizar_filtros(d):
            botoes = [el for el in d.find_elements(By.XPATH, self.xpaths.get("area_ok", xpath_ok))
                      if el.is_displayed()]
            if len(botoes) != 1:
                return False
            return d.execute_script(script_filtros, botoes[0]) or False

        console.print("[SAP] Aplicando filtros da ajuda de vendas: 1000 / 10 / 40...")
        try:
            for chave, valor in (("org", "1000"), ("canal", "10"), ("setor", "40")):
                campos = espera.until(localizar_filtros)
                campo = campos[chave]
                campo.click()
                campo.send_keys(Keys.CONTROL, "a")
                campo.send_keys(Keys.DELETE)
                campo.send_keys(valor)
                if str(campo.get_property("value") or "").strip() != valor:
                    raise RuntimeError(f"Filtro {chave} não reteve o valor {valor}.")
                campo.send_keys(Keys.TAB)
            campos = espera.until(localizar_filtros)
        except TimeoutException as exc:
            raise RuntimeError(
                "Filtros da janela Organização vendas não localizados. "
                "Verificar HTML dos três filtros e do botão Início."
            ) from exc
        for chave, valor in (("org", "1000"), ("canal", "10"), ("setor", "40")):
            if str(campos[chave].get_property("value") or "").strip() != valor:
                raise RuntimeError(f"Filtro {chave} não confirmado; pesquisa não enviada.")
        campos["inicio"].click()
        console.print("[SAP] Pesquisa filtrada enviada; aguardando resultado exato.")

    def selecionar_area_global(self, timeout=30):
        self.garantir_iframe_bp(timeout=timeout)
        # IT 39: HTML confirmado: SHresultgrid...-left-Row-2,
        # td[acf="CSEL"] e div[role="gridcell"]. O índice pode variar.
        # Ler a grade de uma vez, sem centenas de chamadas Selenium por linha.
        script_grade = r"""
            const visivel = e => e && e.getClientRects().length > 0
                && getComputedStyle(e).visibility !== 'hidden';
            const norm = v => String(v ?? '').replace(/\s+/g, ' ').trim();
            // O WebGUI divide a linha entre tabelas left/none/right.
            // A metade de dados pode não possuir role=row ou estar fora do TR
            // que contém o checkbox (aria-owns).
            const rows = Array.from(document.querySelectorAll(
                'tr[id^="SHresultgrid"],[role="row"][id^="SHresultgrid"]'));
            const caixaSeletor = 'td[acf="CSEL"],td[ct="CSEL"]';
            const seletorCelula = 'td,[role="gridcell"],[lsmatrixcolindex]';
            const chaveLinha = r => {
                const m = r.id.match(/^(SHresultgrid[^-]*).*[-]Row[-](\d+)$/i);
                return m ? m[1] + ':' + m[2] : '';
            };
            const idsMatriz = el => {
                // O SAP usa, por exemplo, sh[3,0]#sc para o seletor da
                // mesma linha das células sh[3,1], sh[3,3] e sh[3,5].
                const m = (el.id || '').match(/^(.*?\[)(\d+),(\d+)\]/);
                return m ? {prefixo: m[1], linha: m[2], coluna: m[3]} : null;
            };
            const coluna = el => {
                const n = el.getAttribute('lsmatrixcolindex');
                return n !== null && /^\d+$/.test(n) ? Number(n) :
                    (idsMatriz(el) ? Number(idsMatriz(el).coluna) : null);
            };
            const valoresCelula = td => {
                const els = [td, ...td.querySelectorAll('*')];
                const valores = [];
                const adicionar = v => {
                    const t = norm(v);
                    if (t && !valores.includes(t)) valores.push(t);
                };
                for (const el of els) {
                    adicionar(el.innerText);
                    adicionar(el.textContent);
                    adicionar(el.value);
                    for (const a of ['value','title','aria-label','data-value',
                                      'data-sap-ls-value','data-itemvalue1','data-itemkey']) {
                        adicionar(el.getAttribute(a));
                    }
                    for (const id of (el.getAttribute('aria-labelledby') || '').split(/\s+/)) {
                        const ref = document.getElementById(id);
                        if (ref) adicionar(ref.textContent);
                    }
                    try {
                        const data = JSON.parse(el.getAttribute('lsdata') || '{}');
                        adicionar(data.value);
                        adicionar(data['21']?.value);
                        adicionar(data['16']?.value);
                        adicionar(data['27']?.value);
                    } catch (_) {}
                    // Células somente leitura podem apresentar texto via CSS.
                    for (const pseudo of ['::before','::after']) {
                        const content = getComputedStyle(el, pseudo).content;
                        if (content && /^["'].*["']$/.test(content))
                            adicionar(content.slice(1,-1));
                    }
                }
                return valores;
            };
            const estado = (row, caixa, alvo) => {
                const els = [caixa, alvo, ...caixa.querySelectorAll('*')];
                const classes = els.map(e => e.className || '').join(' ');
                if (/\b(?:urSTRowUnSelIcon|urST4LbUnselIcon)\b/i.test(classes)) return false;
                if (/\b(?:urSTRowSelIcon|urST4LbSelIcon)\b/i.test(classes)) return true;
                const marcado = els.map(e => e.getAttribute('aria-checked'))
                    .find(v => v === 'true' || v === 'false');
                if (marcado !== undefined) return marcado === 'true';
                const sel = [caixa, alvo, row].map(e => e.getAttribute('aria-selected'))
                    .find(v => v === 'true' || v === 'false');
                return sel === 'true';
            };
            const resultado = [];
            // Indexa as células de matriz uma vez, inclusive as que estão em
            // outro TR. Não pressupõe que a próxima página mantenha a posição.
            const matriz = Array.from(document.querySelectorAll(
                'td[id*="["],td[lsmatrixcolindex],[role="gridcell"][id*="["]'));
            for (const row of rows) {
                const caixas = Array.from(row.querySelectorAll(caixaSeletor))
                    .filter(td => td.closest('tr,[role="row"]') === row && visivel(td));
                if (caixas.length !== 1) continue;
                const caixa = caixas[0];
                const alvo = caixa.querySelector('div[role="gridcell"],[role="checkbox"]') || caixa;
                const partes = new Set([row]);
                for (const id of (row.getAttribute('aria-owns') || '').split(/\s+/)) {
                    const parte = document.getElementById(id);
                    if (parte) partes.add(parte);
                }
                const chave = chaveLinha(row);
                if (chave) for (const parte of rows) {
                    if (chaveLinha(parte) === chave) partes.add(parte);
                }
                const candidatas = new Set();
                const incluir = el => {
                    if (el && el.matches(seletorCelula) && !el.matches(caixaSeletor)
                        && !caixa.contains(el) && !el.contains(caixa)) candidatas.add(el);
                };
                for (const parte of partes) {
                    incluir(parte);
                    for (const el of parte.querySelectorAll(seletorCelula)) incluir(el);
                }
                const coordenada = idsMatriz(caixa);
                if (coordenada) for (const el of matriz) {
                    const c = idsMatriz(el);
                    if (c && c.prefixo === coordenada.prefixo && c.linha === coordenada.linha)
                        incluir(el);
                }
                const celulas = Array.from(candidatas);
                // Agrupa TD e elementos internos pela coluna lógica. A leitura
                // é feita sem is_displayed no TD estrutural: o texto pode estar
                // em um filho ou na tabela paralela.
                const grupos = new Map();
                for (const el of celulas) {
                    const indice = coluna(el);
                    if (indice === null || indice === 0) continue;
                    if (!grupos.has(indice)) grupos.set(indice, new Set());
                    for (const v of valoresCelula(el)) grupos.get(indice).add(v);
                }
                const codigos = [1,3,5].map(i => {
                    const nums = Array.from(grupos.get(i) || []).filter(v => /^\d+$/.test(v));
                    return nums.length === 1 ? nums[0] : null;
                });
                // Se o índice não estiver exposto, a própria linha pode
                // apresentar os três valores intercalados com as descrições.
                // Exige a sequência completa, não apenas três números soltos.
                if (codigos.some(v => v === null)) {
                    const textos = Array.from(partes).map(p =>
                        norm(p.innerText || p.textContent || '')).join(' ');
                    const m = textos.match(/(?:^|\s)(\d{4})\s+Rede Sim Postos\s+(\d{2})\s+Vendas Diretas\s+(\d{2})\s+Global(?:\s|$)/i);
                    if (m && codigos.every((v,i) => v === null || v === m[i+1]))
                        codigos.splice(0,3,...m.slice(1,4));
                }
                resultado.push({
                    id: row.id, caixa_id: caixa.id, grid: chave.split(':')[0],
                    codigos, marcada: estado(row, caixa, alvo), alvo,
                    diagnostico: {
                        partes: Array.from(partes).map(p => p.id),
                        colunas: Array.from(grupos, ([i,v]) => [i, Array.from(v).slice(0,8)]),
                        ids: celulas.map(e => e.id).filter(Boolean).slice(0,16)
                    }
                });
            }
            return resultado;
        """
        esperados = ["1000", "10", "40"]
        ultimos = []
        detalhes = []

        def ler_grade(d):
            dados = d.execute_script(script_grade) or []
            ultimos[:] = [(l["id"], l["codigos"]) for l in dados]
            detalhes[:] = [(l["id"], l.get("diagnostico")) for l in dados[:4]]
            return dados

        def localizar(d):
            dados = ler_grade(d)
            candidatas = [l for l in dados if l.get("codigos") == esperados]
            if len(candidatas) > 1:
                raise RuntimeError("Mais de uma linha corresponde à área 1000/10/40.")
            return candidatas[0] if candidatas else False

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        console.print("[SAP] Localizando área 1000 / 10 / 40 — Vendas Diretas / Global...")
        try:
            linha = WebDriverWait(
                self.driver, min(timeout, 8), ignored_exceptions=(StaleElementReferenceException,)
            ).until(localizar)
        except TimeoutException:
            console.print(f"[SAP][WARN] Linhas lidas: {ultimos[:20]}", markup=False)
            console.print(f"[SAP][WARN] Estrutura da grade: {detalhes}", markup=False)
            self.filtrar_area_global(timeout=timeout)

            def resultado_filtrado(d):
                dados = ler_grade(d)
                # Nunca marcar a primeira linha apenas por posição:
                # confirmar uma única linha com os três códigos.
                if len(dados) == 1 and dados[0]["codigos"] == esperados:
                    return dados[0]
                return False

            try:
                linha = espera.until(resultado_filtrado)
            except TimeoutException as exc:
                console.print(f"[SAP][WARN] Linhas após filtros: {ultimos[:20]}", markup=False)
                raise RuntimeError("Pesquisa filtrada não confirmou a área única 1000/10/40.") from exc
        console.print(
            f"[SAP] Linha encontrada: {linha['id']} | caixa: {linha['caixa_id']} | "
            f"códigos: {'/'.join(linha['codigos'])}", markup=False
        )

        def acionar(registro, teclado=False):
            alvo = registro["alvo"]
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", alvo
            )
            if teclado:
                alvo.send_keys(Keys.SPACE)
            else:
                alvo.click()

        def alvo_marcado(d):
            registro = localizar(d)
            return bool(registro and registro["marcada"])

        if not linha["marcada"]:
            acionar(linha)
            try:
                WebDriverWait(
                    self.driver, min(timeout, 5), ignored_exceptions=(StaleElementReferenceException,)
                ).until(alvo_marcado)
            except TimeoutException:
                linha = espera.until(localizar)
                if not linha["marcada"]:
                    acionar(linha, teclado=True)
                try:
                    espera.until(alvo_marcado)
                except TimeoutException as exc:
                    raise RuntimeError("SAP não confirmou a marcação da área 1000/10/40.") from exc

        # A ajuda de pesquisa pode abrir com a primeira linha já marcada.
        # Confirmar que somente a área solicitada será enviada ao clicar OK.
        linha = espera.until(localizar)
        outras = [l for l in ler_grade(self.driver) if l["grid"] == linha["grid"]
                  and l["id"] != linha["id"] and l["marcada"]]
        for outra in outras:
            dados = ler_grade(self.driver)
            atual = next((l for l in dados if l["id"] == outra["id"]), None)
            if atual and atual["marcada"]:
                console.print(f"[SAP] Desmarcando outra linha: {'/'.join(atual['codigos'])}.")
                acionar(atual)
                try:
                    espera.until(lambda d: not any(l["id"] == atual["id"] and l["marcada"]
                                                   for l in ler_grade(d)))
                except TimeoutException as exc:
                    raise RuntimeError("Não foi possível desmarcar outra área de vendas.") from exc
        def somente_area(d):
            dados = ler_grade(d)
            candidatas = [l for l in dados if l["codigos"] == esperados]
            if len(candidatas) != 1:
                return False
            alvo = candidatas[0]
            return alvo["marcada"] and not any(
                l["grid"] == alvo["grid"] and l["id"] != alvo["id"] and l["marcada"] for l in dados
            )
        try:
            espera.until(somente_area)
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou seleção exclusiva da área 1000/10/40.") from exc
        console.print("[SAP][OK] Área de vendas 1000 / 10 / 40 selecionada.")

    def confirmar_area_global(self, timeout=30):
        self.garantir_iframe_bp(timeout=timeout)
        # Botão OK da ajuda de valores, não o OK de outra janela.
        xpath = "//div[@role='button' and contains(@lsdata,'gridRESULT/tbar/btnCOPY')]"
        console.print("[SAP] Localizando OK da janela de organização de vendas...")
        botao = self.localizar("area_ok", xpath, timeout=timeout, editavel=True)
        botao.click()
        xp = self.xpaths.get("area_ok", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: not any(el.is_displayed() for el in d.find_elements(By.XPATH, xp)))
        except TimeoutException as exc:
            raise RuntimeError("OK clicado, mas a janela de pesquisa não fechou.") from exc
        console.print("[SAP][OK] OK confirmado: janela de pesquisa fechada.")

    def selecionar_area_para_transferir(self, timeout=30):
        # IT 40: selecionar novamente a linha preenchida na grade de criação.
        xpath_transferir = "//div[@role='button' and contains(@lsdata,'btnPUSH_SA_OKAY')]"
        self.localizar("transferir", xpath_transferir, timeout=timeout, editavel=True)
        esperados = ("1000", "10", "40")
        xpath_seletor = (
            ".//div[@role='gridcell' and (contains(@class,'urSTRowUnSelIcon') "
            "or contains(@class,'urSTRowSelIcon') or contains(@class,'urST4LbUnselIcon') "
            "or contains(@class,'urST4LbSelIcon'))]"
        )

        def valor_celula(celula):
            texto = " ".join((celula.text or "").split())
            if texto in esperados:
                return texto
            for campo in celula.find_elements(By.XPATH, ".//input | .//*[@role='textbox']"):
                if not campo.is_displayed():
                    continue
                valor = str(campo.get_property("value") or campo.get_attribute("value") or campo.text or "").strip()
                if valor in esperados:
                    return valor
                try:
                    dados = json.loads(campo.get_attribute("lsdata") or "{}")
                    sid = dados.get("21") if isinstance(dados, dict) else None
                    if isinstance(sid, dict):
                        valor = str(sid.get("value") or "").strip()
                        if valor in esperados:
                            return valor
                except (ValueError, TypeError):
                    pass
            return texto

        def localizar_linha(d):
            linhas = [el for el in d.find_elements(By.XPATH, "//tr[@role='row']")
                      if el.is_displayed()]
            por_id = {el.get_attribute("id"): el for el in linhas if el.get_attribute("id")}
            encontrados = []
            for linha in linhas:
                seletores = [el for el in linha.find_elements(By.XPATH, xpath_seletor)
                             if el.is_displayed() and el.is_enabled()]
                if not seletores:
                    continue
                partes = [linha]
                for ref in (linha.get_attribute("aria-owns") or "").split():
                    parte = por_id.get(ref)
                    if parte is not None and parte != linha:
                        partes.append(parte)
                valores = [valor_celula(celula) for parte in partes
                           for celula in parte.find_elements(By.XPATH, "./td")
                           if celula.is_displayed() and celula.get_attribute("ct") != "CSEL"]
                pos = 0
                for valor in valores:
                    if pos < len(esperados) and valor == esperados[pos]:
                        pos += 1
                if pos == len(esperados):
                    encontrados.extend((linha, seletor) for seletor in seletores)
            if len(encontrados) > 1:
                raise RuntimeError("Linha 1000/10/40 ambígua na grade de transferência.")
            return encontrados[0] if encontrados else False

        def selecionada(linha, seletor):
            if any(el.get_attribute("aria-selected") == "true" or
                   el.get_attribute("aria-checked") == "true" for el in (linha, seletor)):
                return True
            pais = seletor.find_elements(By.XPATH, "./ancestor::td[1]")
            if any(el.get_attribute("aria-selected") == "true" for el in pais):
                return True
            classes = (seletor.get_attribute("class") or "").split()
            return "urSTRowSelIcon" in classes or "urST4LbSelIcon" in classes

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        console.print("[SAP] Localizando linha 1000/10/40 para transferência...")
        try:
            linha, seletor = espera.until(localizar_linha)
        except TimeoutException as exc:
            raise RuntimeError("Linha 1000/10/40 não encontrada na grade de transferência.") from exc
        if not selecionada(linha, seletor):
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", seletor
            )
            seletor.click()

            def confirmar(d):
                atual = localizar_linha(d)
                return bool(atual and selecionada(*atual))

            try:
                espera.until(confirmar)
            except TimeoutException as exc:
                raise RuntimeError("SAP não confirmou seleção da linha para Transferir.") from exc
        console.print("[SAP][OK] Linha 1000/10/40 selecionada para transferência.")

    def transferir_area_vendas(self, timeout=30):
        xpath = (
            "//div[@role='button' and contains(@lsdata,'btnPUSH_SA_OKAY')]"
        )
        console.print("[SAP] Localizando botão Transferir...")
        botao = self.localizar("transferir", xpath, timeout=timeout, editavel=True)
        botao.click()
        xp = self.xpaths.get("transferir", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: not any(el.is_displayed() for el in d.find_elements(By.XPATH, xp)))
        except TimeoutException as exc:
            raise RuntimeError("Transferir clicado, mas a janela de áreas de vendas não fechou.") from exc
        console.print("[SAP][OK] Transferência enviada e janela de áreas de vendas fechada.")

    def preencher_grupo_preco(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-KONDA')]"
        console.print("[SAP] Preenchendo Grupo de preço do cliente: 01...")
        self.preencher("grupo_preco", "01", xpath=xpath)
        console.print("[SAP][OK] Grupo de preço do cliente preenchido.")

    def preencher_esquema_cliente(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-KALKS')]"
        console.print("[SAP] Preenchendo Esquema de cliente: 1...")
        self.preencher("esquema_cliente", "1", xpath=xpath)
        console.print("[SAP][OK] Esquema de cliente preenchido.")

    def abrir_aba_expedicao(self, timeout=30):
        xpath = "//div[@role='tab' and .//span[normalize-space(.)='Expedição']]"
        console.print("[SAP] Localizando aba Expedição...")
        aba = self.localizar("expedicao", xpath, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", aba
            )
            aba.click()
        xp = self.xpaths.get("expedicao", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: any(el.is_displayed() and el.get_attribute("aria-selected") == "true"
                                  for el in d.find_elements(By.XPATH, xp)))
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou seleção da aba Expedição.") from exc
        console.print("[SAP][OK] Aba Expedição selecionada.")

    def preencher_centro_fornecedor(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-VWERK')]"
        console.print("[SAP] Preenchendo Centro fornecedor: 1001...")
        self.preencher("centro_fornecedor", "1001", xpath=xpath)
        console.print("[SAP][OK] Centro fornecedor preenchido.")

    def preencher_condicao_expedicao(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-VSBED')]"
        console.print("[SAP] Preenchendo Condição de expedição: 01...")
        self.preencher("condicao_expedicao", "01", xpath=xpath)
        console.print("[SAP][OK] Condição de expedição preenchida.")

    def abrir_documento_faturamento(self, timeout=30):
        xpath = "//div[@role='tab' and .//span[normalize-space(.)='Documento de faturamento']]"
        console.print("[SAP] Localizando aba Documento de faturamento...")
        aba = self.localizar("doc_faturamento", xpath, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", aba
            )
            aba.click()
        xp = self.xpaths.get("doc_faturamento", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: any(el.is_displayed() and el.get_attribute("aria-selected") == "true"
                                  for el in d.find_elements(By.XPATH, xp)))
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou seleção da aba Documento de faturamento.") from exc
        console.print("[SAP][OK] Aba Documento de faturamento selecionada.")

    def preencher_incoterms(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-INCO1')]"
        console.print("[SAP] Preenchendo Incoterms: FOB...")
        self.preencher("incoterms", "FOB", xpath=xpath)
        console.print("[SAP][OK] Incoterms preenchido.")

    def preencher_local_incoterms(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-INCO2_L')]"
        municipio = self.cfg.municipio.strip().upper()
        # Local Incoterms 1 (descrição), não o campo ID local Incoterms.
        # O campo correto aceita 70 caracteres; não cortar o município.
        if not municipio or len(municipio) > 70:
            raise FalhaNegocio("Município vazio ou acima de 70 caracteres no Local Incoterms 1.")
        console.print(f"[SAP] Preenchendo Local Incoterms 1: {municipio}...")
        self.preencher("local_incoterms", municipio, xpath=xpath)
        console.print("[SAP][OK] Local Incoterms 1 preenchido.")

    def preencher_condicao_pag_vendas(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-ZTERM')]"
        console.print("[SAP] Preenchendo Condições pgto. de vendas: C000...")
        self.preencher("condicao_pag_vendas", "C000", xpath=xpath)
        console.print("[SAP][OK] Condições pgto. de vendas preenchidas.")

    def preencher_grupo_classificacao(self):
        xpath = "//input[contains(@lsdata,'ctxtGS_KNVV-KTGRD')]"
        console.print("[SAP] Preenchendo Grupo de classificações contábeis: 01...")
        self.preencher("grupo_classificacao", "01", xpath=xpath)
        console.print("[SAP][OK] Grupo de classificações contábeis preenchido.")

    def preencher_classificacao_iva(self):
        # IT 45: célula Class da primeira linha da tabela IVA liquidado.
        xpath = (
            "//*[self::span or self::input][@role='textbox' and "
            "contains(@lsdata,'ctxtGT_KNVI_TC-TAXKD[4,0]')]"
        )
        console.print("[SAP] Preenchendo Classificação IVA: 1...")
        self.preencher_celula_sap("classificacao_iva", "1", xpath)
        console.print("[SAP][OK] Classificação IVA preenchida.")

    def configurar_vendas(self):
        self.etapa = "37–45: FLCU01 vendas e faturamento"
        self.selecionar_funcao_flcu01()
        self.abrir_vendas_distribuicao()
        self.preencher_area_vendas_direta()
        self.preencher_grupo_preco()
        self.preencher_esquema_cliente()
        self.abrir_aba_expedicao()
        self.preencher_centro_fornecedor()
        self.preencher_condicao_expedicao()
        self.abrir_documento_faturamento()
        self.preencher_incoterms()
        self.preencher_local_incoterms()
        self.preencher_condicao_pag_vendas()
        self.preencher_grupo_classificacao()
        self.preencher_classificacao_iva()
        # Gravar vendas explicitamente antes de trocar para UKM000: evita perder os dados.
        self.gravar()

    def selecionar_funcao_ukm000(self, timeout=30):
        # IT 46: selecionar SAP Credit Management pela descrição exata.
        descricao = "SAP Credit Management"
        xpath = self.xpaths.get(
            "lista_funcao_credito", "//input[@title='Função PN para utilização tela']"
        )

        def funcao_confirmada(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath)
                      if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Função PN ambíguo.")
            if not campos:
                return False
            campo = campos[0]
            valor = " ".join(str(campo.get_property("value") or
                                 campo.get_attribute("value") or "").split())
            if valor.startswith("UKM000 "):
                valor = valor[len("UKM000 "):].strip()
            return valor in (descricao, descricao + " (novo)")

        if funcao_confirmada(self.driver):
            console.print("[SAP][OK] Função SAP Credit Management já selecionada.")
            return

        campo = self.localizar("lista_funcao_credito", xpath, timeout=timeout)
        controle = campo.get_attribute("aria-controls")
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
        )
        console.print("[SAP] Abrindo lista de funções para selecionar SAP Credit Management...")
        campo.click()

        cond = f"@role='option' and normalize-space(.)={literal(descricao)}"
        caminhos = []
        if controle:
            caminhos.append(f"//*[@id={literal(controle)}]//*[{cond}]")
        caminhos.append(f"//*[{cond}]")

        def localizar_opcao(d):
            for caminho in caminhos:
                opcoes = [el for el in d.find_elements(By.XPATH, caminho)
                          if el.is_displayed() and el.is_enabled()]
                if len(opcoes) > 1:
                    raise RuntimeError("Opção SAP Credit Management ambígua na lista de funções.")
                if opcoes:
                    return opcoes[0]
            return False

        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )
        try:
            opcao = espera.until(localizar_opcao)
        except TimeoutException as exc:
            raise RuntimeError("Opção SAP Credit Management não encontrada na lista de funções do SAP.") from exc
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", opcao
        )
        opcao.click()
        console.print("[SAP] Clique na opção SAP Credit Management enviado.")
        try:
            espera.until(funcao_confirmada)
        except TimeoutException as exc:
            raise RuntimeError("Opção SAP Credit Management clicada, mas o SAP não confirmou a função.") from exc
        console.print("[SAP][OK] Função SAP Credit Management confirmada.")

    def abrir_perfil_credito(self, timeout=30):
        xpath = "//div[@role='tab' and .//span[normalize-space(.)='Perfil de crédito']]"
        console.print("[SAP] Localizando aba Perfil de crédito...")
        aba = self.localizar("perfil_credito", xpath, timeout=timeout)
        if aba.get_attribute("aria-selected") != "true":
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", aba
            )
            aba.click()
        xp = self.xpaths.get("perfil_credito", xpath)
        try:
            WebDriverWait(
                self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
            ).until(lambda d: any(el.is_displayed() and el.get_attribute("aria-selected") == "true"
                                  for el in d.find_elements(By.XPATH, xp)))
        except TimeoutException as exc:
            raise RuntimeError("SAP não confirmou seleção da aba Perfil de crédito.") from exc
        console.print("[SAP][OK] Aba Perfil de crédito selecionada.")

    def selecionar_combo_perfil_credito(self, chave, xpath, codigo, rotulo,
                                        descricao=None, abrir_pela_seta=False, timeout=30):
        # GuiComboBox SAP: readonly impede digitação, não necessariamente seleção.
        # O lsdata pode permanecer desatualizado após o clique.
        # Usar o código apenas para identificar valores já selecionados e a opção correta.
        xpath = self.xpaths.get(chave, xpath)
        espera = WebDriverWait(
            self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
        )

        def campo_visivel(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError(f"Campo {rotulo} ambíguo.")
            return campos[0] if campos else False

        def confirmada(d):
            campo = campo_visivel(d)
            if not campo:
                return False
            try:
                dados = json.loads(campo.get_attribute("lsdata") or "{}")
            except (ValueError, TypeError):
                return False
            if str(dados.get("4", "")).strip() != codigo:
                return False
            if descricao is not None:
                texto = " ".join(str(campo.get_property("value") or "").split())
                return texto == descricao
            return True

        def campo_disponivel(d):
            campo = campo_visivel(d)
            if not campo:
                return False
            # Aceitar o valor correto ainda que o SAP tenha bloqueado o campo.
            if confirmada(d):
                return campo
            if (campo.is_enabled() and campo.get_attribute("aria-disabled") != "true"
                    and campo.get_attribute("aria-readonly") != "true"):
                return campo
            return False

        try:
            if not campo_visivel(self.driver):
                self.garantir_iframe_bp(timeout=timeout)
            campo = espera.until(campo_disponivel)
        except TimeoutException as exc:
            raise RuntimeError(
                f"{rotulo} indisponível ou bloqueado pelo SAP e código {codigo} não confirmado."
            ) from exc

        if confirmada(self.driver):
            console.print(f"[SAP][OK] {rotulo} já configurado: {codigo}.")
            return

        # Preferir a lista associada ao campo, inclusive quando aria-controls ganha _ei.
        # O WebGUI também pode renderizar a lista fora do contêiner anunciado.
        cond = f"@role='option' and @data-itemkey={literal(codigo)}"
        controle = campo.get_attribute("aria-controls") or ""
        controles = list(dict.fromkeys(
            c for c in (controle, controle.removesuffix("_ei")) if c
        ))
        caminhos = [f"//*[@id={literal(c)}]//*[{cond}]" for c in controles]
        caminhos.append(f"//*[{cond}]")

        def localizar_opcao(d, somente_associada=False):
            seletores = caminhos[:-1] if somente_associada else caminhos
            for seletor in seletores:
                opcoes = [
                    el for el in d.find_elements(By.XPATH, seletor)
                    if el.is_displayed() and el.is_enabled()
                    and el.get_attribute("aria-disabled") != "true"
                ]
                if len(opcoes) > 1:
                    raise RuntimeError(f"Opção {codigo} ambígua para {rotulo}.")
                if opcoes:
                    return opcoes[0]
            return False

        # Se a lista já estiver aberta, não clicar novamente (fecharia o dropdown).
        opcao = localizar_opcao(self.driver, somente_associada=True)
        if not opcao and campo.get_attribute("aria-expanded") == "true":
            opcao = localizar_opcao(self.driver)
        if not opcao:
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
            )
            if campo.get_attribute("aria-expanded") != "true":
                # Regra Z1: célula lsField__helpcontainer validada no teste.
                # Grupo 9: reaproveitar a mesma estrutura quando existir.
                seta = []
                if abrir_pela_seta:
                    seta = [
                        el for el in campo.find_elements(
                            By.XPATH,
                            "./parent::td/following-sibling::td[1]"
                            "[contains(concat(' ',normalize-space(@class),' '),' lsField__helpcontainer ')]"
                        )
                        if el.is_displayed() and el.is_enabled()
                        and el.get_attribute("aria-disabled") != "true"
                    ]
                if len(seta) > 1:
                    raise RuntimeError(f"Seta do dropdown {rotulo} ambígua.")
                alvo = seta[0] if seta else campo
                alvo.click()
                console.print(f"[SAP] Dropdown {rotulo} aberto pelo clique.")
            try:
                opcao = espera.until(localizar_opcao)
            except TimeoutException as exc:
                raise RuntimeError(
                    f"Opção de código {codigo} não localizada no dropdown {rotulo}."
                ) from exc

        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", opcao
        )
        console.print(f"[SAP] Selecionando {rotulo}: {codigo}...")
        opcao.click()
        # O SAP pode atualizar o value da interface sem atualizar lsdata[4].
        # Após clicar na opção de data-itemkey exata, seguir para a próxima etapa.
        console.print(f"[SAP][OK] Clique realizado em {rotulo}: {codigo}.")

    def selecionar_classe_risco(self, timeout=30):
        # IT 47: código D; a descrição se repete em várias opções.
        self.selecionar_combo_perfil_credito(
            "classe_risco",
            "//input[contains(@lsdata,'cmbUKMBP_CMS-RISK_CLASS')]",
            "D", "Classe de risco", descricao="Alto risco de inadimplência",
            timeout=timeout,
        )

    def selecionar_regra_credito(self, timeout=30):
        # IT 47: data-itemkey=Z1 confirmado no HTML do dropdown.
        self.selecionar_combo_perfil_credito(
            "regra_credito",
            "//input[contains(@lsdata,'cmbUKMBP_CMS-CHECK_RULE')]",
            "Z1", "Regra para verificação de crédito",
            abrir_pela_seta=True, timeout=timeout,
        )

    def selecionar_grupo_credito(self, timeout=30):
        # IT 47: lsdata["4"]="9" e descrição "9 PDV".
        self.selecionar_combo_perfil_credito(
            "grupo_credito",
            "//input[contains(@lsdata,'cmbUKMBP_CMS-CREDIT_GROUP')]",
            "9", "Grupo de crédito", descricao="9 PDV",
            abrir_pela_seta=True, timeout=timeout,
        )

    def abrir_dados_segmento_credito(self, timeout=30):
        # O mesmo SID de toolbar existe em Vendas e distribuição.
        # Exigir também a descrição específica do botão de crédito.
        xpath = (
            "//div[@role='button' and contains(@lsdata,'wnd[0]/tbar[1]/btn[26]') "
            "and contains(@lsdata,'Dados do segmento de crédito')]"
        )
        console.print("[SAP] Localizando botão Dados do segmento de crédito...")
        botao = self.localizar("dados_segmento", xpath, timeout=timeout, editavel=True)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", botao
        )
        botao.click()
        console.print("[SAP][OK] Clique em Dados do segmento de crédito enviado.")

    def abrir_segmento_credito(self, timeout=30):
        # IT 49: GuiComboBox readonly; abrir a lista de segmentos.
        xpath = "//input[contains(@lsdata,'cmbUKM_S_BP_DYNPRO_FIELDS-SEGMENT')]"
        console.print("[SAP] Localizando dropdown Segmento de crédito...")
        campo = self.localizar("segmento_credito", xpath, timeout=timeout)
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
        )
        controle = campo.get_attribute("aria-controls")
        if campo.get_attribute("aria-expanded") != "true":
            campo.click()
        console.print("[SAP][OK] Clique para abrir Segmento de crédito enviado.")
        return controle

    def selecionar_segmento_credito(self, timeout=30):
        # IT 49: usar somente o código interno da opção, evitando correspondências
        # duplicadas pelo texto exibido em outras colunas.
        codigo = "1001"
        descricao = "Segmento 1001 - Antecipado"
        xpath = self.xpaths.get(
            "segmento_credito", "//input[contains(@lsdata,'cmbUKM_S_BP_DYNPRO_FIELDS-SEGMENT')]"
        )
        campo = self.localizar("segmento_credito", xpath, timeout=timeout)
        valor = " ".join(str(campo.get_property("value") or "").split())
        try:
            dados = json.loads(campo.get_attribute("lsdata") or "{}")
        except (TypeError, ValueError):
            dados = {}
        if str(dados.get("4", "")).strip() == codigo or valor in (
            codigo, descricao, codigo + " " + descricao,
            descricao + " (novo)", codigo + " " + descricao + " (novo)",
        ):
            console.print("[SAP][OK] Segmento 1001 já selecionado.")
            return

        controle = campo.get_attribute("aria-controls") or ""
        controles = list(dict.fromkeys(
            c for c in (controle, controle.removesuffix("_ei")) if c
        ))
        cond = f"@role='option' and @data-itemkey={literal(codigo)}"
        escopos = [f"//*[@id={literal(c)}]//*[{cond}]" for c in controles]
        escopos.append(f"//*[{cond}]")

        def localizar_opcao(d):
            for seletor in escopos:
                opcoes = [el for el in d.find_elements(By.XPATH, seletor)
                          if el.is_displayed() and el.is_enabled()
                          and el.get_attribute("aria-disabled") != "true"]
                if not opcoes:
                    continue
                if len(opcoes) > 1:
                    # A descrição distingue candidatos de mesmo código, se presentes.
                    especificas = [
                        el for el in opcoes if "antecipado" in normalizar(
                            " ".join((el.get_attribute("data-itemvalue2") or "",
                                      el.text or ""))
                        )
                    ]
                    if len(especificas) == 1:
                        return especificas[0]
                    if especificas:
                        opcoes = especificas
                    # SAP WebGUI representa uma opção real da lista por ct=LIB_I.
                    itens = [el for el in opcoes if el.get_attribute("ct") == "LIB_I"]
                    if len(itens) == 1:
                        return itens[0]
                    for el in opcoes:
                        console.print(f"[SAP][SEGMENTO] {el.get_attribute('outerHTML')[:2000]}",
                                      markup=False)
                    raise RuntimeError("Mais de uma opção real de segmento com código 1001.")
                return opcoes[0]
            return False

        # Se o popup estiver aberto, usar a opção existente sem clicar no dropdown de novo.
        opcao = localizar_opcao(self.driver)
        if not opcao:
            if campo.get_attribute("aria-expanded") != "true":
                self.abrir_segmento_credito(timeout=timeout)
            try:
                opcao = WebDriverWait(
                    self.driver, timeout, ignored_exceptions=(StaleElementReferenceException,)
                ).until(localizar_opcao)
            except TimeoutException as exc:
                for el in self.driver.find_elements(By.XPATH, "//*[@role='option']"):
                    if el.is_displayed():
                        console.print(f"[SAP][SEGMENTO] {el.get_attribute('outerHTML')[:2000]}",
                                      markup=False)
                raise RuntimeError("Opção com data-itemkey=1001 não localizada no segmento.") from exc

        console.print(f"[SAP] Selecionando Segmento 1001 - Antecipado (data-itemkey={opcao.get_attribute('data-itemkey')})...")
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'nearest', inline:'nearest'});", opcao
        )
        opcao.click()
        # Assim como nos campos do perfil de crédito, prosseguir após o clique.
        console.print("[SAP][OK] Clique no Segmento 1001 - Antecipado realizado.")

    def preencher_validade_segmento(self, timeout=30):
        # IT 49: o SAP pode reconstruir os campos após a troca de segmento.
        # Aguardar o campo estabilizar, preenchê-lo e confirmar o valor após TAB.
        xpath = self.xpaths.get(
            "validade_segmento",
            "//input[contains(@lsdata,'ctxtUKMBP_CMS_SGM-LIMIT_VALID_DATE')]"
        )
        valor = "31.12.9999"
        console.print(f"[SAP] Preenchendo Válido até: {valor}...")

        def data_correta(texto):
            texto = str(texto or "").strip()
            # A máscara pode exibir a mesma data com separadores diferentes.
            return texto in ("31.12.9999", "31/12/9999", "31-12-9999", "31129999", "9999-12-31")

        def campo_visivel(d):
            campos = [el for el in d.find_elements(By.XPATH, xpath) if el.is_displayed()]
            if len(campos) > 1:
                raise RuntimeError("Campo Válido até ambíguo.")
            return campos[0] if campos else False

        def editavel(campo):
            return (campo.is_enabled()
                    and campo.get_dom_attribute("readonly") is None
                    and campo.get_attribute("aria-disabled") != "true"
                    and campo.get_attribute("aria-readonly") != "true")

        def aguardar_estavel(tempo, somente_editavel=False, exigir_data=False, sondagens=4):
            ultimo = None
            repeticoes = 0

            def estavel(d):
                nonlocal ultimo, repeticoes
                try:
                    campo = campo_visivel(d)
                    if not campo or (somente_editavel and not editavel(campo)):
                        ultimo, repeticoes = None, 0
                        return False
                    atual = str(campo.get_property("value") or "").strip()
                    if exigir_data and not data_correta(atual):
                        ultimo, repeticoes = None, 0
                        return False
                    estado = (campo.id, atual)
                    if estado != ultimo:
                        ultimo, repeticoes = estado, 1
                    else:
                        repeticoes += 1
                    return campo if repeticoes >= sondagens else False
                except StaleElementReferenceException:
                    ultimo, repeticoes = None, 0
                    return False

            return WebDriverWait(
                self.driver, tempo, poll_frequency=0.5
            ).until(estavel)

        def valor_atual():
            try:
                campo = campo_visivel(self.driver)
                return str(campo.get_property("value") or "").strip() if campo else ""
            except StaleElementReferenceException:
                return "<campo atualizado pelo SAP>"

        # Repetição limitada apenas na digitação da data (não há clique em Gravar
        # nesta função). O segundo formato contempla a máscara automática SAP.
        for tentativa, entrada in enumerate((valor, "31129999", valor), 1):
            console.print(f"[SAP] Aguardando campo Válido até estabilizar ({tentativa}/3)...")
            try:
                campo = aguardar_estavel(timeout, somente_editavel=True)
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'nearest'});", campo
                )
                campo.click()
                campo.send_keys(Keys.CONTROL, "a")
                campo.send_keys(Keys.DELETE)
                campo.send_keys(entrada)
                console.print(f"[SAP] Data enviada: {entrada}; valor atual: {valor_atual()!r}.")
                # Não ler nem usar uma referência antiga do campo após a digitação.
                campo = aguardar_estavel(5, somente_editavel=True,
                                          exigir_data=True, sondagens=2)
                campo.send_keys(Keys.TAB)
                console.print("[SAP] TAB enviado para confirmar Válido até.")
                # Aguardar a atualização do SAP após sair do campo.
                campo = aguardar_estavel(8, exigir_data=True, sondagens=4)
                atual = str(campo.get_property("value") or "").strip()
                console.print(f"[SAP][OK] Data de validade mantida após TAB: {atual}.")
                return
            except (StaleElementReferenceException, TimeoutException):
                console.print(
                    f"[SAP][WARN] Data não confirmada na tentativa {tentativa}/3; "
                    f"valor atual: {valor_atual()!r}.",
                    markup=False,
                )
                if tentativa == 3:
                    raise RuntimeError(
                        f"Campo Válido até não reteve {valor} após 3 tentativas. "
                        f"Último valor: {valor_atual()!r}."
                    )

    def configurar_credito(self):
        self.etapa = "46–47: UKM000 perfil"
        self.selecionar_funcao_ukm000()
        self.abrir_perfil_credito()
        self.selecionar_classe_risco()
        self.selecionar_regra_credito()
        self.selecionar_grupo_credito()
        self.gravar()
        self.etapa = "48–50: segmento de crédito e última gravação"
        self.abrir_dados_segmento_credito()
        self.selecionar_segmento_credito()
        self.preencher_validade_segmento()
        self.gravar()
        if self.ler_bp() != self.codigo_bp:
            raise RuntimeError("Código BP final diferente do código da primeira gravação.")
        self.finalizado = True

    def executar_ate_gravar(self):
        # Fluxo SAP completo, itens 10–50; fila enviada somente após conclusão.
        self.iniciar()
        self.pesquisar()
        self.abrir_organizacao()
        self.cadastrar_dados_gerais()
        self.etapa = "26–27: clicar em Gravar"
        self.clicar_gravar()
        self.etapa = "26–27: capturar código BP"
        console.print("[SAP] Aguardando código BP...")
        cod_bp = self.ler_bp()
        self.codigo_bp = cod_bp
        console.print(f"[SAP][OK] Código BP capturado: {cod_bp}")
        self.etapa = "28: comutar entre exibição e modificação"
        self.comutar_exibicao_modificacao()
        self.etapa = "29: selecionar função FLCU00"
        self.selecionar_funcao_flcu00()
        self.etapa = "30: abrir aba Cliente: dados fiscais"
        self.abrir_dados_fiscais_cliente()
        self.etapa = "30: preencher categoria CFOP cliente"
        self.preencher_categoria_cfop()
        self.etapa = "31: preencher CNAE fiscal"
        self.preencher_cnae_fiscal()
        self.etapa = "31: preencher Natureza Jurídica"
        self.preencher_natureza_juridica()
        self.etapa = "31: preencher Contribuinte ICMS"
        self.preencher_contribuinte_icms()
        self.etapa = "31: gravar e confirmar dados fiscais"
        self.gravar()
        self.etapa = "32: abrir e confirmar tela Empresa"
        self.abrir_empresa()
        self.etapa = "33: preencher Empresa 1000 e confirmar com ENTER"
        self.preencher_empresa_1000()
        self.etapa = "34: preencher Conta de conciliação"
        self.preencher_conta_conciliacao()
        self.etapa = "34: preencher Grupo de administração de tesouraria"
        self.preencher_grupo_tesouraria()
        self.etapa = "35: abrir aba Cliente: transações pagamento"
        self.abrir_transacoes_pagamento()
        self.etapa = "35: preencher Condições pgto."
        self.preencher_condicao_pagamento_empresa()
        self.etapa = "36: preencher Formas de pagamento"
        self.preencher_formas_pagamento()
        self.etapa = "36: preencher Banco da empresa"
        self.preencher_banco_empresa()
        self.configurar_correspondencia()
        self.etapa = "36: gravar e confirmar dados da empresa"
        self.gravar()
        if self.ler_bp() != cod_bp:
            raise RuntimeError("Código BP diferente após a gravação do item 36.")
        self.gravacao_parcial_confirmada = True
        self.etapa = "37: selecionar função Cliente"
        self.selecionar_funcao_flcu01()
        self.etapa = "37: clicar em Vendas e distribuição"
        self.abrir_vendas_distribuicao()
        self.etapa = f"38–40: preencher e confirmar área de vendas 1000/10/{self.cfg.setorAtividade}"
        self.preencher_area_vendas_direta()
        self.etapa = "41: preencher Grupo de preço 01"
        self.preencher_grupo_preco()
        self.etapa = "41: preencher Esquema de cliente 1"
        self.preencher_esquema_cliente()
        self.etapa = "42: abrir aba Expedição"
        self.abrir_aba_expedicao()
        self.etapa = "42: preencher Centro fornecedor 1001"
        self.preencher_centro_fornecedor()
        self.etapa = "42: preencher Condição de expedição 01"
        self.preencher_condicao_expedicao()
        self.etapa = "43: abrir aba Documento de faturamento"
        self.abrir_documento_faturamento()
        self.etapa = "43: preencher Incoterms FOB"
        self.preencher_incoterms()
        self.etapa = "44: preencher Local Incoterms 1 com município"
        self.preencher_local_incoterms()
        self.etapa = "44: preencher Condições pgto. C000"
        self.preencher_condicao_pag_vendas()
        self.etapa = "45: preencher Grupo de classificação contábil 01"
        self.preencher_grupo_classificacao()
        self.etapa = "45: preencher Classificação IVA 1"
        self.preencher_classificacao_iva()
        self.etapa = "45: gravar e confirmar dados de vendas"
        self.gravar()
        if self.ler_bp() != cod_bp:
            raise RuntimeError("Código BP diferente após a gravação dos dados de vendas.")
        self.etapa = "46: selecionar SAP Credit Management"
        self.selecionar_funcao_ukm000()
        self.etapa = "47: abrir aba Perfil de crédito"
        self.abrir_perfil_credito()
        self.etapa = "47: selecionar Classe de risco D – Alto risco de inadimplência"
        self.selecionar_classe_risco()
        self.etapa = "47: selecionar Regra para verificação de crédito Z1"
        self.selecionar_regra_credito()
        self.etapa = "47: selecionar Grupo de crédito 9 – PDV"
        self.selecionar_grupo_credito()
        self.etapa = "47: gravar e confirmar Perfil de crédito"
        self.gravar()
        if self.ler_bp() != cod_bp:
            raise RuntimeError("Código BP diferente após a gravação do Perfil de crédito.")
        self.etapa = "48: clicar em Dados do segmento de crédito"
        self.abrir_dados_segmento_credito()
        self.etapa = "49: selecionar Segmento de crédito 1001"
        self.selecionar_segmento_credito()
        self.etapa = "49: preencher Válido até 31.12.9999"
        self.preencher_validade_segmento()
        self.etapa = "49: gravar e confirmar Segmento de crédito"
        self.gravar()
        console.print("[SAP][OK] Segmento de crédito gravado e confirmado no item 49.")
        self.etapa = "50: capturar e confirmar código BP final"
        codigo_final = self.ler_bp()
        if codigo_final != cod_bp or codigo_final != self.codigo_bp:
            raise RuntimeError("Código BP final diferente do código da primeira gravação.")
        self.codigo_bp = codigo_final
        self.finalizado = True
        console.print(f"[SAP][OK] Cadastro concluído. Código BP: {codigo_final}.")
        return codigo_final

    def gerar_fila_finalizacao(self, fila):
        if not self.finalizado or not self.codigo_bp:
            raise RuntimeError("SAP não confirmou término do cadastro.")
        if not self.sessao_encerrada:
            raise RuntimeError("Sessão SAP ainda não encerrada; fila de finalização não enviada.")
        if self.fila_enviada:
            raise RuntimeError("Fila de finalização já enviada nesta execução.")
        self.etapa = "Hub: criar fila de finalização"
        fila.enviar(payload_finalizacao(self.cfg.identificador, self.codigo_bp))
        self.fila_enviada = True

    def executar(self, fila):
        # Reutilizar o fluxo SAP validado, sem duplicar os passos.
        cod_bp = self.executar_ate_gravar()
        self.etapa = "50: liberar sessão SAP após cadastro concluído"
        self.encerrar_sessao()
        if not self.fechar():
            raise RuntimeError("SAP encerrou a sessão, mas não foi possível fechar o navegador.")
        self.gerar_fila_finalizacao(fila)
        return cod_bp

    def encerrar_sessao(self):
        """Sair apenas da sessão do robô, sem finalizar o cadastro ou o chamado."""
        if not self.driver or self.sessao_encerrada:
            return
        self.logout_tentado = True
        self.driver.switch_to.default_content()
        console.print("[SAP] Saindo da transação de BP...")
        if "BusinessPartner-maintain" in (self.driver.current_url or ""):
            # Navegação interna do Fiori, não um fechamento abrupto de aba.
            self.driver.execute_script("window.location.hash = arguments[0];", self.HASH_INICIAL)
            xp_iframe = self.xpaths.get(
                "iframe_bp", "//iframe[contains(@name,'BusinessPartner') or contains(@id,'BusinessPartner')]"
            )
            try:
                WebDriverWait(self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)).until(
                    lambda d: self.HASH_INICIAL in (d.current_url or "")
                    and not any(el.is_displayed() for el in d.find_elements(By.XPATH, xp_iframe))
                )
            except TimeoutException as exc:
                if not self.gravacao_parcial_confirmada:
                    raise RuntimeError(
                        "Não foi possível confirmar saída da transação BP; verificar a sessão SAP."
                    ) from exc
                # A gravação do item 36 já foi confirmada. Tentar o logoff oficial
                # mesmo quando esta versão do Fiori mantém o iframe em cache.
                LOG.warning("Saída da transação não confirmada; tentando logoff SAP.")
        console.print("[SAP] Encerrando sessão do SAP...")
        # Serviço oficial de logoff do AS ABAP, na mesma origem utilizada pelo robô.
        base = urlsplit(self.base_url)
        url_logout = urlunsplit((base.scheme, base.netloc, "/sap/public/bc/icf/logoff",
                                "sap-client=800&sap-language=PT", ""))
        self.driver.get(url_logout)

        def confirmar_logout(d):
            if any(el.is_displayed() for el in d.find_elements(By.ID, self.X_LOGIN_BUTTON)):
                return True
            if any(el.is_displayed() for el in d.find_elements(By.XPATH, "//input[@type='password']")):
                return True
            texto = " ".join(normalizar(d.find_element(By.TAG_NAME, "body").text or "").split())
            return any(m in texto for m in (
                "logged off", "logged out", "signed out", "logoff successful",
                "sessao encerrada", "sessao foi encerrada", "sessao terminada",
                "encerrou a sessao", "desconectado com sucesso", "logoff efetuado",
                "logoff realizado", "logoff foi efetuado", "logout efetuado", "logout realizado"
            )) and not any(m in texto for m in ("nao foi possivel", "failed", "erro ao", "not logged off", "not logged out", "not signed out", "nao encerrada", "logoff nao foi efetuado", "logoff nao efetuado"))

        try:
            WebDriverWait(self.driver, 30, ignored_exceptions=(StaleElementReferenceException,)).until(confirmar_logout)
        except TimeoutException as exc:
            raise RuntimeError(
                "Logoff solicitado, mas o SAP não exibiu confirmação reconhecida. "
                "Verificar se o BP foi liberado."
            ) from exc
        self.sessao_encerrada = True
        console.print("[SAP][OK] Sessão SAP encerrada.")

    def fechar(self):
        if self.driver:
            try:
                self.driver.quit()
                self.driver = None
                console.print("[CHROME][OK] Navegador encerrado.")
            except Exception:
                LOG.warning("Falha ao fechar Chrome.", exc_info=True)
                return False
        return True


def _retorno_falha(msg, negocio=False):
    # Mesmo enum de negócio usado no robô EmissaoNotaCuponadaSAP.
    tag = RpaTagEnum.Negocio if negocio else RpaTagEnum.Tecnico
    return RpaRetornoProcessoDTO(sucesso=False, retorno=msg, status=RpaHistoricoStatusEnum.Falha,
                                 tags=[RpaTagDTO(descricao=tag)])


def _processar(task, base_url: str):
    bot = None
    try:
        cfg = ConfigEntradaBP(**(task.configEntrada or {})).preparar()
        bot = SAPBP(cfg, base_url=base_url)
        bot.etapa = "Hub: carregar configuração da fila"
        fila = FilaHub()
        cod_bp = bot.executar_ate_gravar()
        bot.etapa = "50: liberar sessão SAP após cadastro concluído"
        bot.encerrar_sessao()
        if not bot.fechar():
            raise RuntimeError("SAP encerrou a sessão, mas não foi possível fechar o navegador.")
        bot.gerar_fila_finalizacao(fila)
        # Marcar sucesso apenas após gravação final, liberação da sessão e aceite da fila.
        dados_retorno = {
            "sucesso": True,
            "identificador": cfg.identificador,
            "codigoBp": str(cod_bp),
        }
        mensagem_log = json.dumps(dados_retorno, ensure_ascii=False)
        console.print(f"[HUB][SUCESSO] {mensagem_log}", markup=False)
        LOG.info("[HUB][SUCESSO] %s", mensagem_log)
        return RpaRetornoProcessoDTO(
            sucesso=True, status=RpaHistoricoStatusEnum.Sucesso,
            retorno=f"Cadastro SAP concluído e confirmado até o item 50. Código BP: {cod_bp}. "
                    f"Fila de finalização do atendimento {cfg.identificador} aceita pela Hub. "
                    "Sessão SAP encerrada e navegador fechado. "
                    f"Dados do retorno: {mensagem_log}",
        )
    except Exception as exc:
        etapa = bot.etapa if bot else "validação de entrada"
        msg = f"[{etapa}] {exc}"
        if isinstance(exc, FalhaNegocio) and str(exc) == "Parceiro já cadastrado!":
            msg = str(exc)
        if bot and bot.codigo_bp:
            msg += f" | Código BP: {bot.codigo_bp}."
        elif bot and bot.gravacao_iniciada:
            msg += " | Primeira gravação iniciada; verificar o CNPJ no SAP antes de qualquer reexecução."
        if bot and bot.finalizado:
            if bot.fila_enviada:
                msg += " | Cadastro SAP concluído e fila aceita pela Hub; não reenviar."
            else:
                msg += " | Cadastro SAP concluído; fila não confirmada. Verificar a Hub antes de reenviar."
        LOG.error("%s", msg)
        return _retorno_falha(msg, isinstance(exc, FalhaNegocio))
    finally:
        # Também tentar liberar a sessão em caso de falha. Não confirmar
        # automaticamente janelas de descarte nem repetir cliques de gravação.
        if bot and bot.driver:
            if bot.sessao_autenticada and not bot.logout_tentado:
                try:
                    bot.encerrar_sessao()
                except Exception as exc:
                    LOG.warning("Não foi possível confirmar encerramento da sessão SAP: %s", exc)
            bot.fechar()


async def cadastro_bp_sap(task: RpaProcessoEntradaDTO) -> RpaRetornoProcessoDTO:
    try:
        console.print("[MAIN] Buscando configuração SAP_Faturamento...")
        cfg = await get_config_by_name("SAP_Faturamento")
        base_url = cfg.conConfiguracao.get("baseUrl")
        if not isinstance(base_url, str) or not base_url.strip():
            raise RuntimeError("baseUrl não configurada em SAP_Faturamento.")
        base_url = base_url.strip()
        url = urlsplit(base_url)
        if url.scheme != "https" or not url.hostname:
            raise RuntimeError("baseUrl SAP inválida.")
        # Mesmo padrão da EmissaoNotaCuponadaSAP: a base é obtida da Hub.
        # O client 800 é definido na própria tela de login SAP.
        console.print(f"[MAIN] Configuração SAP_Faturamento carregada: {url.hostname}")
    except Exception as exc:
        LOG.error("Erro ao obter configuração SAP_Faturamento: %s", exc)
        return _retorno_falha(f"[Configuração SAP_Faturamento] {exc}")

    return await asyncio.to_thread(_processar, task, base_url)