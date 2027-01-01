from worker_automate_hub.models.dto.rpa_historico_request_dto import (
    RpaHistoricoStatusEnum,
    RpaRetornoProcessoDTO,
    RpaTagDTO,
    RpaTagEnum,
)
from worker_automate_hub.models.dto.rpa_processo_entrada_dto import (
    RpaProcessoEntradaDTO,
)
from rich.console import Console
import asyncio
from datetime import datetime
import re
from playwright.async_api import async_playwright
from worker_automate_hub.api.client import (
    get_config_by_name,
    get_codigo_vibra_by_cnpj,
    get_nome_base_by_codigo_base_sistema,

    get_mfa_code,
)
from worker_automate_hub.utils.util import (
    capture_and_send_screenshot,
    ensure_browsers_installed,
    kill_all_emsys,
)

logger = Console()

MESES_MAP = {
    1: "JAN.",
    2: "FEV.",
    3: "MAR.",
    4: "ABR.",
    5: "MAI.",
    6: "JUN.",
    7: "JUL.",
    8: "AGO.",
    9: "SET.",
    10: "OUT.",
    11: "NOV.",
    12: "DEZ.",
}


MFA_VIBRA_KEY = "mfa-vibra"
MFA_VIBRA_ESPERA_TOTAL_S = 300  # o e-mail com o código às vezes demora minutos
MFA_VIBRA_INTERVALO_S = 5  # sai assim que o código chega


async def descartar_codigo_mfa_antigo(key: str = MFA_VIBRA_KEY):
    """Lê e descarta um código que tenha ficado no Redis de uma execução anterior
    (chegou depois que o robô desistiu). O hub apaga a chave na leitura."""
    antigo = await get_mfa_code(key)
    if antigo and antigo.get("status_code") == 200 and antigo.get("code"):
        logger.print("MFA Vibra: código antigo descartado antes do login")


async def validar_mfa_vibra(
    page,
    key: str = MFA_VIBRA_KEY,
    espera_total_s: int = MFA_VIBRA_ESPERA_TOTAL_S,
    intervalo_s: int = MFA_VIBRA_INTERVALO_S,
    confirmacao_s: int = 20,
):
    """Consulta o código a cada `intervalo_s` até `espera_total_s`, digita e confere
    se o login passou (campo #codigo some). Se o código for recusado, continua
    esperando outro até o tempo acabar."""
    campo_codigo = page.locator("#codigo")
    await campo_codigo.wait_for(state="visible", timeout=60000)

    inicio = asyncio.get_event_loop().time()
    tentativa = 0
    recusados = 0
    while asyncio.get_event_loop().time() - inicio < espera_total_s:
        tentativa += 1
        code = await get_mfa_code(key)
        if not (code and code.get("status_code") == 200 and code.get("code")):
            await asyncio.sleep(intervalo_s)
            continue

        decorrido = int(asyncio.get_event_loop().time() - inicio)
        logger.print(f"MFA Vibra: código recebido em {decorrido}s (consulta {tentativa})")
        await campo_codigo.fill(str(code["code"]).strip())
        await page.locator("#btn-verificar").click()

        try:
            await campo_codigo.wait_for(state="hidden", timeout=confirmacao_s * 1000)
            logger.print("MFA Vibra: login validado")
            return
        except Exception:
            recusados += 1
            logger.print("MFA Vibra: código recusado, aguardando outro")

    detalhe = f" ({recusados} código(s) recusado(s))" if recusados else ""
    raise Exception(
        f"Código MFA da Vibra não validado em {espera_total_s // 60} min{detalhe}"
    )


async def inclusao_pedidos_vibra(task: RpaProcessoEntradaDTO):
    browser = None

    try:
        await ensure_browsers_installed()
        await kill_all_emsys()

        config_entrada = task.configEntrada

        # Collect configs
        config = await get_config_by_name("ConsultaPreco")
        config = config.conConfiguracao

        async with async_playwright() as p:
            logger.print("Starting Browser")

            browser = await p.chromium.launch(
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-infobars",
                    "--window-size=1920,1080",
                ],
            )

            page = await browser.new_page()
            await page.set_viewport_size({"width": 1850, "height": 900})
            await page.goto(config.get("url_vibra"), wait_until="load")

            # Login
            await page.wait_for_load_state("load")

            try:
                try:
                    await page.wait_for_selector(".modal-content")
                    await asyncio.sleep(20)
                    await page.locator(".modal-content .btn-fecha-informativo").click()
                except:
                    ...

                await page.locator('//*[@id="usuario"]').type(config.get("login_vibra"))
                await page.locator('//*[@id="senha"]').type(config.get("pass_vibra"))

                await descartar_codigo_mfa_antigo()
                await page.locator('//*[@id="btn-acessar"]').click()

                await validar_mfa_vibra(page)

            except Exception as e:
                raise Exception(f"Erro ao efetuar login: {e}")

            await page.wait_for_load_state("load")

            await page.locator("i.md-icons").filter(has_text="close").click()
            try:
                await page.wait_for_selector("#img-menu-open", timeout=10000)
                new_main_page = False
            except:
                #await page.wait_for_selector("app-menu-item")
                new_main_page = True

            selector = ".btn.btn-informativo"
            counter = 0
            count = await page.locator(selector).count()

            while counter < count:
                count = await page.locator(selector).count()

                if count == 0:
                    break

                for i in range(count):
                    try:
                        button = page.locator(selector).nth(i)
                        await button.scroll_into_view_if_needed(timeout=1000)
                        await button.click(force=True, timeout=1000)
                        await asyncio.sleep(1)

                        try:
                            await page.locator(
                                '.modal-footer input[value*="Continuar"]',
                                timeout=5000,
                            ).click()
                        except:
                            ...

                    except Exception:
                        continue

                counter += 1
                await asyncio.sleep(1)

            #    

            # Close informativo
            try:
                await page.locator("[mat-dialog-close]").click()
            except:
                pass
                
            # try:
            #     if not new_main_page:
            #         try:
            #             await page.locator(
            #                 '//*[@id="img-menu-open"]',
            #                 timeout=1000,
            #             ).click()
            #         except:
            #             await page.locator('//*[@id="btnMenu"]').click()

            #         await asyncio.sleep(1)
            #         await page.locator('//*[@id="menu"]/div/div[2]/ul/li[4]').hover()
            #         await asyncio.sleep(1)
            #         await page.locator(
            #             '//*[@id="menu"]/div/div[2]/ul/li[4]/ul/li[5]/a'
            #         ).click()

            #     else:
            #         await page.get_by_text("shopping_cart", exact=True).click()
            #         await page.get_by_text("Grupo de Empresas").click()

            # except Exception:
            #     await capture_and_send_screenshot(task.historico_id, "Erro")
            #     raise Exception("An error  Erro ao abrir menu")

            await asyncio.sleep(20)

            logger.print("Selecting company")
            #AQUI CLICAR NO SELETOR PARA TROCAR DE EMPRESA
            await page.locator("//*[@id='user']/app-root/div[1]/app-cn-home-header/header/div/div[2]/div[3]/div[2]/div/i").click()
            # await page.locator(".buscar-grupo-empresa").click()
            #PEGAR O CODIGO SAPVIBRA VIA  FUNC ABAIXO E COLOCAR NO CAMPO PARA SELECIONAR EMPRESA CORRETA
            # Getting cod SAP/Vibra via API
            try:
                cnpj = config_entrada.get("cnpjEmpresa")

                codigo_vibra = await get_codigo_vibra_by_cnpj(cnpj)

                if not codigo_vibra:
                    raise Exception(
                        f"Não foi possível obter código Vibra para o CNPJ {cnpj}"
                    )

                await page.locator(f'mat-radio-button:has(input[value="{codigo_vibra}"])').click()
                await page.locator("//*[@id='cdk-menu-0']/div/div[3]/button[2]/span[1]").click()
                await asyncio.sleep(20)

                try:
                    await page.locator("i.md-icons").filter(has_text="close").click()   
                except: 
                    logger.print('Tela de informativos não aparente')            
                # await page.wait_for_selector(
                #     "select[name='filtroCodigoLogin']",
                #     state="visible",
                #     timeout=60000,
                # )

                # await page.select_option(
                #     "select[name='filtroCodigoLogin']",
                #     value=str(codigo_vibra),
                # )

            except Exception as e:
                logger.print(f"Erro ao selecionar código Vibra: {e}")
                await capture_and_send_screenshot(
                    task.historico_id,
                    "Erro_codigo_vibra",
                )
                raise

            # await page.locator(
            #     '//*[@id="conteudo"]/div/form[1]/div/table[2]/tbody/tr/td/input'
            # ).click()

            # await page.wait_for_selector(
            #     '//*[@id="conteudo"]/div/form[2]/div/table[2]/tbody/tr[2]/td[1]/input[1]'
            # )

            # texto = await page.locator("tr td.result_bold").nth(0).inner_text()

            # await page.locator(
            #     '//*[@id="conteudo"]/div/form[2]/div/table[2]/tbody/tr[2]/td[1]/input[1]'
            # ).click()

            # await asyncio.sleep(1)

            # logger.print("Confirming")

            # await page.locator(
            #     '//*[@id="conteudo"]/div/form[2]/div/table[1]/tbody/tr/td/input[1]'
            # ).click()

            # texto_atual = await page.locator("span.info-cliente.hidden-xs").inner_text()

            # if texto not in texto_atual:
            #     await capture_and_send_screenshot(task.historico_id, "Erro")
            #     raise Exception(
            #         "An error occurred: Não foi possivel selecionar a empresa para realizer pedido de combustivel."
            #     )

            # logger.print("Clicking Pedidos")

            # await page.locator('//*[@id="menuAcessoRevendedorPedidos"]').click()
            # await asyncio.sleep(10)

           # Cleaning cart
            try:
                # await page.locator("div.item.log div.cart > i.icone-carrinho").click(timeout=5000)
                await page.locator("div.carrinho").filter(has=page.locator("i.carrinho-colocacao")).click()
                await asyncio.sleep(6)

                
                if "carrinho" not in page.url:
                    raise Exception("Não redirecionou para a tela do carrinho após o clique se o carrinho esta sem pedidos o fluxo ta certo .")

                await page.locator(
                    '//*[@id="user"]/app-root/div[2]/div/div/app-meu-carrinho/div/div[1]/app-carrinho/div/div[2]/div/button[2]'
                ).click(timeout=5000)


                await asyncio.sleep(6)
                
            except Exception as erro:
                    print(f" Erro ao limpar o carrinho: {erro}")
                    await page.goto(
                        "https://cn.vibraenergia.com.br/central-de-pedidos/#/vitrine"
                    )

            await page.wait_for_load_state("load")

                #except:
                #await page.goto(
                   # "https://cn.vibraenergia.com.br/central-de-pedidos/#/vitrine"
                #)

            await page.wait_for_load_state("load")

       
            # ==========================================================
            # SELEÇÃO DE BASE AJUSTADA
            # ==========================================================
            logger.print("Selecting Base")

            base = None

            codigo_base_sistema = config_entrada.get("codigoBaseSistema")

            # NOVA REGRA:
            # Se existir codigoBaseSistema, consulta primeiro.
            # Se retornar BANOAS, usa BANOAS direto.
            # Não passa pelo relacaoBaseVibra.
            if codigo_base_sistema:
                logger.print(
                    f"codigoBaseSistema informado: {codigo_base_sistema}. "
                    f"Consultando Base pela API."
                )

                nome_base_api = await get_nome_base_by_codigo_base_sistema(
                    codigo_base_sistema
                )

                if nome_base_api:
                    base = str(nome_base_api).strip()

                    logger.print(
                        f"Base encontrada pelo codigoBaseSistema "
                        f"{codigo_base_sistema}: {base}"
                    )
                else:
                    logger.print(
                        f"Não foi encontrada Base pelo codigoBaseSistema "
                        f"{codigo_base_sistema}. Usando método antigo por baseNome."
                    )

            # REGRA ANTIGA:
            # Só entra aqui se não existir codigoBaseSistema
            # ou se a API não devolver nada.
            if not base:
                base_ralation = await get_config_by_name("relacaoBaseVibra")
                base_ralation = base_ralation.conConfiguracao

                base_nome_config = config_entrada.get("baseNome")

                if not base_nome_config:
                    raise Exception(
                        "Não foi possível determinar a Base. "
                        "codigoBaseSistema não retornou Base e baseNome não foi informado."
                    )

                logger.print(
                    f"Usando método antigo. "
                    f"Buscando baseNome no relacaoBaseVibra: {base_nome_config}"
                )

                base = base_ralation[base_nome_config]

            logger.print(f"Base final selecionada para Vibra: {base}")

            try:
                logger.print(f"{base}")

                try:
                    await page.wait_for_selector(
                        'input[formcontrolname="base"]',
                        state="visible",
                        timeout=6000,
                    )
                except:
                    try:
                        await page.wait_for_selector(
                            '//*[@id="mat-select-6"]',
                            state="visible",
                            timeout=6000,
                        )
                    except:
                        raise Exception("An error occurred: Erro ao selecionar base")

                try:
                    await page.locator('input[formcontrolname="base"]').click()
                except:
                    try:
                        await page.locator('//*[@id="mat-select-6"]').click()
                    except:
                        raise Exception("An error occurred: Erro ao selecionar base")

                await page.wait_for_load_state("load")
                await asyncio.sleep(3)

                try:
                    await page.locator(".md-icons.adicionar-bases-icon").click()
                except:
                    pass

                await page.wait_for_load_state("load")
                await asyncio.sleep(3)

                base_selection = page.locator(".mat-option-text", has_text=base)
                await base_selection.scroll_into_view_if_needed()
                await asyncio.sleep(3)
                await base_selection.click()

                await page.wait_for_load_state("load")
                await asyncio.sleep(4)

            except:
                await capture_and_send_screenshot(task.historico_id, "Erro")
                raise Exception("An error occurred: Erro ao selecionar base")

            # If CIF
            if "cif" in config_entrada["placaVeiculo"].lower():
                await page.locator(
                    '//mat-select[@formcontrolname="modalidade"]'
                ).click()

                await page.wait_for_selector(".mat-option")

                cif_option = page.locator(".mat-option")
                cif_option_span = cif_option.locator(
                    ".mat-option-text",
                    has_text="CIF",
                )

                await cif_option_span.scroll_into_view_if_needed()
                await cif_option_span.click()

            logger.print("Getting configuration")

            xpaths = await get_config_by_name("vibraXpathCombustiveis")
            xpaths = xpaths.conConfiguracao

        # Fill fuels
            try:
                for fuel in config_entrada["combustiveis"]:
                    if fuel["uuidItem"] in xpaths:
                        xpath = xpaths[fuel["uuidItem"]]
                        logger.print(f"Buscando combustível COD:{xpath} no carrossel")

                        carrossel = (
                            page.locator("div.carrosel-container")
                            .filter(has=page.locator("app-item-vitrine"))
                            .nth(1)
                        )
                        fuel_card = carrossel.locator(
                            "div.corpo-item[id]", has_text=f"COD:{xpath}"
                        )
                        seta_direita = carrossel.locator("mat-icon.carousel-next")
                        seta_esquerda = carrossel.locator("mat-icon.carousel-previous")

                        
                        for _ in range(15):
                            if await fuel_card.count() > 0:
                                break

                            classes = await seta_direita.get_attribute("class") or ""
                            if "seta-desabilitada" in classes:
                                break

                            await seta_direita.click()
                            await asyncio.sleep(0.8)

                        
                        if await fuel_card.count() == 0:
                            for _ in range(15):
                                if await fuel_card.count() > 0:
                                    break

                                classes = await seta_esquerda.get_attribute("class") or ""
                                if "seta-desabilitada" in classes:
                                    break

                                await seta_esquerda.click()
                                await asyncio.sleep(0.8)


                        
                        if await fuel_card.count() == 0:
                            raise Exception(
                                f"Combustível COD:{xpath} ({fuel['descricaoProduto']}) não encontrado no carrossel."
                            )

                        # Ativa o lazy loading (inviewport) do card para carregar preço e habilitar o botão
                        await fuel_card.scroll_into_view_if_needed()
                        await asyncio.sleep(0.5)

                        try:
                            warning_msg = await fuel_card.locator(
                                ".warning",
                                has_text="restri",
                            ).inner_text(timeout=1000)

                            if "restri" in warning_msg:
                                await capture_and_send_screenshot(
                                    task.historico_id,
                                    "Erro",
                                )

                                return RpaRetornoProcessoDTO(
                                    sucesso=False,
                                    retorno=f"{warning_msg} | {fuel['descricaoProduto']}",
                                    status=RpaHistoricoStatusEnum.Falha,
                                    tags=[
                                        RpaTagDTO(descricao=RpaTagEnum.Tecnico),
                                        RpaTagDTO(descricao=RpaTagEnum.Negocio),
                                    ],
                                )
                        except Exception:
                            pass

                        
                        btn_adicionar = fuel_card.locator(
                            "button:not([disabled])",
                            has_text="Adicionar",
                        )
                        await btn_adicionar.click(timeout=8000)
                        await asyncio.sleep(0.5)

            except Exception as e:
                await capture_and_send_screenshot(task.historico_id, "Erro")
                raise Exception(
                    f"An error occurred: Não foi possível selecionar combustível ({e})"
                )

             
             

            # Go to Cart
            await asyncio.sleep(5)

            await page.locator(
                '//*[@id="user"]/app-root/div[1]/div[1]/cn-header/header/div/div[4]/div/i'
            ).click()

            await asyncio.sleep(5)

           # Fill Date
            await page.wait_for_load_state("load")
            await page.get_by_role("button", name="Open calendar").click()

            calendario = page.locator(".cdk-overlay-pane mat-calendar")
            await calendario.wait_for(state="visible", timeout=10000)

            date = datetime.fromisoformat(config_entrada["dataRetirada"])
            date_day = str(date.day)

            # Garante a abreviação exata do portal: "JAN. DE 2026", "NOV. DE 2026", "DEZ. DE 2026"
            mes_abrev = MESES_MAP[date.month][:3].upper()
            target_header = f"{mes_abrev}. DE {date.year}"

            btn_periodo = calendario.locator("button.mat-calendar-period-button")

            for _ in range(12):
                current_header = (await btn_periodo.inner_text()).strip().upper()
                if target_header in current_header:
                    break

                btn_next = calendario.locator("button.mat-calendar-next-button")
                if await btn_next.is_disabled():
                    break

                await btn_next.click()
                await asyncio.sleep(0.5)

            # Procura a célula exata do dia e verifica se não está bloqueada/desabilitada
            # Procura o conteúdo exato do dia dentro do calendário e sobe para a célula pai
            dia_content = calendario.locator(
                f".mat-calendar-body-cell-content:text-is('{date_day}')"
            ).first
            dia_cell = dia_content.locator("..")

            cell_classes = await dia_cell.get_attribute("class") or ""
            if (
                "mat-calendar-body-disabled" in cell_classes
                or await dia_cell.get_attribute("aria-disabled") == "true"
            ):
                await capture_and_send_screenshot(task.historico_id, "Erro")
                return RpaRetornoProcessoDTO(
                    sucesso=False,
                    retorno=f"Data de retirada indisponível na Vibra: {date.strftime('%d/%m/%Y')}",
                    status=RpaHistoricoStatusEnum.Falha,
                    tags=[
                        RpaTagDTO(descricao=RpaTagEnum.Tecnico),
                        RpaTagDTO(descricao=RpaTagEnum.Negocio),
                    ],
                )

            await dia_content.click()
            await asyncio.sleep(2)

            # Collect Cards in cart
            items = page.locator("app-accordion-item-carrinho")
            count = await items.count()

            consulta_preco = await get_config_by_name("ConsultaPrecoCombustiveisIds")
            consulta_preco = consulta_preco.conConfiguracao["CombustiveisIds"]

            logger.print(f"Found {count} items in cart")

            await asyncio.sleep(5)

            for i in range(count):
                logger.print(f"Collecting name of  item {i}")

                item = items.nth(i)
                nome = (await item.locator(".produto-nome").inner_text()).strip()

                logger.print(f"Collecting {nome}")

                config_item = next(
                    (
                        c
                        for c in consulta_preco
                        if c["descricaoVibra"].lower() == nome.lower()
                    ),
                    None,
                )

                if not config_item:
                    continue

                fuel = next(
                    (
                        f
                        for f in config_entrada["combustiveis"]
                        if f["uuidItem"] == config_item["uuid"]
                    ),
                    None,
                )

                if not fuel:
                    continue

                await item.locator("input[formcontrolname='quantidade']").fill("")
                await item.locator("input[formcontrolname='quantidade']").fill(
                    str(fuel["quantidade"])
                )
                await item.locator("input[formcontrolname='quantidade']").press(
                    "Escape"
                )

                prazo_select_trigger = item.locator(
                    "mat-select[formcontrolname='prazo']"
                )

                await prazo_select_trigger.scroll_into_view_if_needed()
                await prazo_select_trigger.click()

                await asyncio.sleep(5)

                await page.wait_for_selector("mat-option", timeout=5000)

                dias_faturamento = int(config_entrada.get("diasFaturamento", 0))

                if dias_faturamento == 1:
                    texto_opcao = "1 Dia"
                else:
                    texto_opcao = f"{dias_faturamento} Dias"

                option = page.locator(
                    "mat-option .mat-option-text",
                    has_text=texto_opcao,
                ).first

                try:
                    await option.wait_for(state="visible", timeout=5000)

                except Exception:
                    await capture_and_send_screenshot(
                        task.historico_id,
                        f"Opcao_{dias_faturamento}_dias_nao_localizada",
                    )

                    return RpaRetornoProcessoDTO(
                        sucesso=False,
                        retorno=f"Opção '{texto_opcao}' não localizada no site.",
                        status=RpaHistoricoStatusEnum.Falha,
                        tags=[
                            RpaTagDTO(descricao=RpaTagEnum.Negocio),
                        ],
                    )

                await option.scroll_into_view_if_needed()
                await option.evaluate("(el) => el.click()")

                await asyncio.sleep(10)



            # Confirm order
            try:
                msg = page.locator("text=Volume solicitado acima")
                msg.scroll_into_view_if_needed()


                if await msg.is_visible():
                    texto = await msg.inner_text()
                    await capture_and_send_screenshot(task.historico_id, "Erro")
                    raise Exception(texto)

            except Exception as e:
                raise Exception(e)

            try:
                await page.wait_for_selector(
                    '//*[@id="user"]/app-root/div[2]/div/div/app-meu-carrinho/div/div[1]/app-carrinho/div/div[2]/button'
                )

                await page.locator(
                    '//*[@id="user"]/app-root/div[2]/div/div/app-meu-carrinho/div/div[1]/app-carrinho/div/div[2]/button'
                ).click()

                await asyncio.sleep(5)

            except:
                await capture_and_send_screenshot(task.historico_id, "Erro")
                raise Exception("Falha ao confirmar pedido")

            # Close Satisfaction Survey
            try:
                logger.print("Closing satisfaction survey")

                await page.locator(
                    '//*[@id="mat-dialog-2"]/lib-cn-pesquisa-satisfacao/div/i',
                    timeout=1000,
                ).click()

            except:
                logger.print("No satisfaction survey found")
                pass

            await asyncio.sleep(10)

            # Collect order details
            logger.print("Collecting order details")

            numero_pedido = None

            for _ in range(5):
                try:
                    success_message = page.locator("div.sucesso span").first
                    success_message = await success_message.inner_text()

                    if "sucesso" in success_message:
                        success_message = success_message.strip()

                        logger.print(success_message)

                        numero_pedido = re.search(r"\d+", success_message).group()

                        break

                    else:
                        await capture_and_send_screenshot(task.historico_id, "Erro")

                        raise Exception(
                            f"Site nao retornou sucesso ao realizar pedido: {str(success_message)}"
                        )

                except Exception as e:
                    logger.print(f"An error occurred: {e}")
                    await asyncio.sleep(7)
                    continue

            if not numero_pedido:
                await capture_and_send_screenshot(task.historico_id, "Erro")
                raise Exception("Erro ao coletar numero do pedido")

            bof = {
                "numero_pedido": numero_pedido,
                "cnpj": config_entrada["cnpjEmpresa"],
                "data": date.strftime("%d/%m/%Y"),
            }

            await capture_and_send_screenshot(
                task.historico_id,
                "Sucesso ao realizar pedido!",
            )

            await browser.close()
            browser = None

            return RpaRetornoProcessoDTO(
                sucesso=True,
                retorno=str(bof),
                status=RpaHistoricoStatusEnum.Sucesso,
            )

    except Exception as e:
        logger.print(f"An error occurred: {e}")

        return RpaRetornoProcessoDTO(
            sucesso=False,
            retorno=f"An error occurred: {e}",
            status=RpaHistoricoStatusEnum.Falha,
            tags=[
                RpaTagDTO(descricao=RpaTagEnum.Tecnico),
                RpaTagDTO(descricao=RpaTagEnum.Negocio),
            ],
        )

    finally:
        try:
            if browser:
                await browser.close()
        except:
            pass
