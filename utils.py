from playwright.sync_api import sync_playwright, Playwright, TimeoutError as PlaywrightTimeoutError
import rarfile
import zipfile
import structlog
import os 
import pandas as pd
import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import traceback 
import random
import time
from pathlib import Path
import re
import shutil
import unicodedata
import argparse
from datetime import datetime




load_dotenv()
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,     
        structlog.dev.set_exc_info,         
        structlog.dev.ConsoleRenderer(colors=True)

    ]
)
log = structlog.get_logger()



def verificar_ano_e_mes(page, ano_desejado, mes_desejado):
    """
        Verifica se o ano e mês estão disponíveis no portal
        da transparência e os seleciona caso existam.

        O portal disponibiliza dados de 2013 até o ano corrente. Meses do
        ano atual podem estar incompletos, pois dependem do lançamento
        oficial dos dados pela plataforma.

        Args:
            page (Page): Instância da página Playwright já carregada.
            ano_desejado (int): Ano a ser selecionado (ex: 2024).
            mes_desejado (int | str): Mês a ser selecionado (ex: 3 ou "3").

        Returns:
            bool: True se ano e mês foram encontrados e selecionados,
                False se qualquer um deles não estiver disponível.
    """
    
    log.info(f'Verificação dos inputs Ano:{ano_desejado} e Mes:{mes_desejado}...')


    container_anos = page.locator("#links-anos")

    
    texto_bruto_ano = container_anos.inner_text()

    opcoes_limpas_ano = [palavra.strip() for palavra in texto_bruto_ano.split() if palavra.strip().isdigit()]
    
    

    if str(ano_desejado) not in opcoes_limpas_ano:
        log.warning(f'O ano {ano_desejado} não encontrado nos dados, por favor selecione outro ano ')
        log.warning(f'Anos disponíveis {opcoes_limpas_ano}')
        return False



    page.locator("#links-anos").select_option(f"{ano_desejado}")


    container_meses = page.locator("#links-meses")
    texto_bruto_mes = container_meses.inner_text()
    opcoes_limpas_mes = [palavra.strip() for palavra in texto_bruto_mes.split()]


    if str(mes_desejado) not in opcoes_limpas_mes:
        log.warning(f'O mes {mes_desejado} não encontrado nos dados, por favor selecione outro mes ')
        log.warning(f'Meses disponíveis {opcoes_limpas_mes}')
        return False


    log.info('Ano e mês verificados, prosseguindo...')

    return True



def validar_ano_input_argparse(valor:int):
    """
        Valida o ano informado via argparse, garantindo que seja um número
        inteiro dentro do intervalo suportado pelo Portal da Transparência.

        Args:
            valor (str): Valor bruto recebido do argparse (sempre string).

        Returns:
            str: Ano validado como string, pronto para uso no Playwright.

        Raises:
            argparse.ArgumentTypeError: Se o valor não for numérico ou
                estiver fora do intervalo 2013–ano atual.
        """
    

    try:
        ano = int(valor)
    except ValueError:
        raise argparse.ArgumentTypeError(f"O ano deve ser um número. Você digitou: '{valor}'")
    

    ano_atual = datetime.now().year 
    

    if not (2013 <= ano <= ano_atual):
        raise argparse.ArgumentTypeError(f"O ano deve estar entre 2013 e {ano_atual}.")
        

    return str(ano)



def validar_mes_input_argparse(valor:str):
    """
    Valida o mês informado via argparse, garantindo que seja um nome
    de mês válido em português.

    Args:
        valor (str): Valor bruto recebido do argparse (ex: "janeiro", "MARÇO").

    Returns:
        str: Mês com a primeira letra maiúscula (ex: "Janeiro").

    Raises:
        argparse.ArgumentTypeError: Se o valor não corresponder a um
            mês válido em português.
    """



    meses_validos = [
        "janeiro", "fevereiro", "março", "abril", "maio", "junho",
        "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
    ]
    
    mes_limpo = valor.strip().lower()
    

    if mes_limpo not in meses_validos:
        raise argparse.ArgumentTypeError(
            f"Mês inválido: '{valor}'. Digite o nome do mês por extenso (ex: Janeiro, Fevereiro).")
    

    return mes_limpo.capitalize()




def baixar_arquivos(playwright: Playwright,year_param_global:str,month_param_global:str):

    """
    Acessa o Portal da Transparência via Playwright e baixa o arquivo
    de remuneração de servidores SIAPE para o ano e mês informados.

    Realiza até 4 tentativas com espera crescente (5s, 10s, 15s) entre
    elas. O browser é encerrado corretamente ao final, independente do
    resultado.

    Args:
        playwright (Playwright): Instância do Playwright já inicializada.
        year_param_global (str): Ano desejado para o download (ex: "2024").
        month_param_global (str): Mês desejado por extenso (ex: "Janeiro").

    Returns:
        Path: Caminho do arquivo baixado em caso de sucesso.
        None: Se todas as tentativas falharem ou o ano/mês for inválido.
    """


    link = 'https://portaldatransparencia.gov.br'
    chromium = playwright.chromium

    browser = chromium.launch(
            headless=True,
            args=[
                '--headless=new',
                '--disable-blink-features=AutomationControlled'
            ]
        )
    
    context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='pt-BR'
        )


    page = context.new_page()

    
    try:
        for tentativa in range(1,5):
            try:
                log.info(f"🔄 Tentativa {tentativa}/4: Conectando ao portal...")


                page.goto(link,timeout=30000,wait_until='domcontentloaded')
                log.info(f'Acessing link: {link}')

                log.info(f"✅ Conexão estabelecida ao {link} ")
                log.info(f"Prosseguindo para aba de dados abertos...")


                human_wait(page, 1000, 10000)
                page.get_by_role("button", name="Faça Download").click()
                human_wait(page, 1000, 10000)

                        

                page.get_by_role("button", name="Servidores").click()
                human_wait(page, 1000, 10000)
                page.get_by_role("link", name="Servidores (Ativos e Inativos").click()
                human_wait(page, 1000, 10000)

                validar_inputs = verificar_ano_e_mes(page,year_param_global,month_param_global)

                if not validar_inputs:
                    break

                page.locator("#links-anos").select_option(f"{year_param_global}")
                human_wait(page, 1000, 5000)
                page.locator("#links-meses").select_option(f"{month_param_global}")

                page.locator("#links-origens-mes").select_option("Servidores_SIAPE")
                with page.expect_download() as download_info:
                    page.get_by_role("button", name="Baixar").click()

                download = download_info.value
                file_name = download.suggested_filename
                download.save_as(f'downloads/{file_name}')


                context.close()
                browser.close()
                log.info(f'Extração no {link} do mes {month_param_global} e ano {year_param_global} concluída com sucesso, passando para próxima etapa de transformação de arquivos...')
                log.info('-'*30)
                return Path(f'downloads/{file_name}')



            except PlaywrightTimeoutError:
                    log.warning(f' [!] O site demorou muito para responder (Timeout).')


            except Exception as e:
                    log.warning(f"  [!] Falha inesperada ao tentar carregar a página.")



            if tentativa < 4:
                tempo_espera = tentativa * 5
                log.warning(f"  ⏳ Aguardando {tempo_espera} segundos antes de recarregar a página...\n")
                time.sleep(tempo_espera)
            else:
                log.critical("\n❌ ERRO CRÍTICO: Não foi possível acessar o portal governamental após várias tentativas.")
                log.critical("Por favor, verifique sua conexão ou tente rodar a extração mais tarde.")


    finally:
        context.close()
        browser.close()
        log.info('-'*30)


    return None
    


def descompactar_arquivos(caminho_csv:str,pasta_destino:str):

    """
    Descompacta um arquivo .zip ou .rar no diretório de destino,
    com até 5 tentativas em caso de falha.

    Args:
        caminho_arquivo (Path): Caminho do arquivo compactado (.zip ou .rar).
        pasta_destino (Path): Diretório onde os arquivos serão extraídos.

    Returns:
        list[Path]: Lista com os caminhos dos arquivos extraídos.
        None: Se o formato não for suportado ou todas as tentativas falharem.

    Raises:
        FileNotFoundError: Se o arquivo não for encontrado após 5 tentativas.
        RuntimeError: Se a descompressão falhar após 5 tentativas.
    """


    tries_uncompress = 0
    status_uncompress = False

    while status_uncompress == False and tries_uncompress <5 :
        try:
            
            arquivo = caminho_csv

            if arquivo.exists() and arquivo.is_file():
                log.info("O arquivo baixado existe na pasta local...prosseguindo")
            else:
                log.warning("O arquivo não existe, tentando novamente...")
                tries_uncompress += 1
                if tries_uncompress==5: raise FileNotFoundError
                time.sleep(2) 
                continue
                
        
        
            if zipfile.is_zipfile(caminho_csv):
                log.info("É uma arquivo com extensão .zip")

                with zipfile.ZipFile(caminho_csv, 'r') as zip_ref:
                    arquivos_extraidos = zip_ref.extractall(pasta_destino)
                    log.info("Extraído com sucesso usando zipfile!")
                    log.info('-'*30)
                    return 


            if rarfile.is_rarfile(caminho_csv):
                log.info('É uma arquivo com extensão .rar')
                
                with rarfile.RarFile(caminho_csv) as rf:
                    arquivos_extraidos = rf.extractall(pasta_destino)
                    log.info("Extraído com sucesso usando RaRfile!")
                    log.info('-'*30)
                    

                status_uncompress = True
                return 
            

            else:
                log.debug('Algo deu errado na descompressão dos arquivos')
                log.debug('Tentando novamente...')
                tries_uncompress += 1
                time.sleep(2)

                if tries_uncompress==5: raise RuntimeError


        except RuntimeError as e:
            log.error('Algo deu errado na descompressão dos arquivos')
            log.error(e)
            log_tecnico = traceback.format_exc() 
            enviar_alerta_erro('automacao_robo_federal',e,log_tecnico)
            raise

        except FileNotFoundError as e:
            log.error('Arquivo não encontrado, interrompendo robo...')
            log.error(e)
            log_tecnico = traceback.format_exc() 
            enviar_alerta_erro('automacao_robo_federal',e,log_tecnico)
            raise

        except Exception as e:
            log.error('Erro inesperado, interrompendo robo...')
            log.error(e)
            log_tecnico = traceback.format_exc() 
            enviar_alerta_erro('automacao_robo_federal',e,log_tecnico)
            raise



def encontrar_csv_remu(caminho_download:str)->None:


    """
    Busca o arquivo CSV de remuneração no diretório do arquivo baixado,
    com até 3 tentativas espaçadas de 2 segundos.

    Args:
        caminho_download (str): Caminho completo do arquivo baixado,
            usado para inferir o diretório de busca.

    Returns:
        str: Caminho completo do arquivo CSV de remuneração encontrado.

    Raises:
        FileNotFoundError: Se nenhum arquivo de remuneração for encontrado
            após 3 tentativas.
    """

    PADRAO_FILE_REMUNE = re.compile(r"(?i)remuneracao\.csv$")

    caminho_pasta = os.path.dirname(caminho_download)
    log.info(f'Arquivos encontrados da extração:')
    arquivos_encon = os.listdir(caminho_pasta)
    log.info(arquivos_encon)


    for tentativa in range(1, 4):
        log.info(f"Tentativa {tentativa}: buscando arquivos de remuneração...")
        arquivos_remuneracao = [
            arq for arq in os.listdir(caminho_pasta)
            if PADRAO_FILE_REMUNE.search(arq)
        ]
        if arquivos_remuneracao:   
            log.info(f" Arquivo csv de remuneração encontrado: {arquivos_remuneracao}")
            log.info('-'*30)

            return(f'{caminho_pasta}/{arquivos_remuneracao[0]}')
        if tentativa < 4:
            time.sleep(2)

    else:
        log.warning('Nenhum arquivo de remuneração encontrado após 4 tentativas')
        log.info('-'*30)
        raise FileNotFoundError("Nenhum arquivo de remuneração encontrado após 4 tentativas")




def processar_dados(caminho_remune,year_param_global:str,month_param_global:str) -> None:

    """
    Lê o CSV de remuneração, normaliza os nomes das colunas e aplica
    os tratamentos necessários no DataFrame.

    Args:
        caminho_remune (str): Caminho completo do arquivo CSV de remuneração.
        year_param_global (str): Ano de referência dos dados (ex: "2024").
        month_param_global (str): Mês de referência dos dados (ex: "Janeiro").

    Returns:
        pd.DataFrame: DataFrame tratado em caso de sucesso.
        None: Se o tratamento dos dados falhar.

    """
    
    df = pd.read_csv(caminho_remune,encoding='latin-1',sep=";",low_memory=False)

    log.info(f'Colunas encontradas dentro do arquivo csv de remuneracao {df.columns}')
    log.info(f'Aplicando tratamento e padronização nas colunas...')

    df.columns = [normalizar_nomes_colunas(col) for col in df.columns]

    log.info(f'Colunas tratadas {df.columns}')


    pasta_download = Path("downloads")


    Path("final_files").mkdir(exist_ok=True)

    Path("downloads").mkdir(exist_ok=True)


    df_tratado = tratment_of_df(df)


    if not df_tratado is None:
        log.info('-'*30)
        return df_tratado
    

    else:
        log.warning('Erro inesperado ao processar dados de remuneracao no csv')
        log.info('-'*30)
        return None


def normalizar_nomes_colunas(texto):

    """
    Normaliza o nome de uma coluna removendo acentos e convertendo
    para letras minúsculas.

    Args:
        texto (str): Nome original da coluna.

    Returns:
        str: Nome normalizado, sem acentos e em letras minúsculas.

    Example:
        >>> normalizar_nomes_colunas("Remuneração Básica")
        'remuneracao basica'
    """

    return unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('utf-8').lower()
    



def enviar_alerta_erro(nome_projeto, mensagem_erro, detalhes_tecnicos):

    """
    Envia um e-mail de alerta formatado em HTML quando uma falha crítica
    é detectada no projeto.

    As credenciais e o destinatário são lidos das variáveis de ambiente:
        - EMAIL_ADDRESS: endereço do remetente.
        - EMAIL_PASSWORD: senha de app do Gmail.
        - ALERT_EMAIL_TO: endereço do destinatário do alerta.

    Args:
        nome_projeto (str): Nome do projeto ou robô onde ocorreu a falha.
        mensagem_erro (Exception): Exceção capturada com a descrição do erro.
        detalhes_tecnicos (str): Traceback completo gerado por
            ``traceback.format_exc()``.

    Returns:
        None: O resultado do envio é registrado via log. Falhas no envio
            não propagam exceção.
    """



    remetente = os.getenv('EMAIL_ADDRESS')
    senha = os.getenv('EMAIL_PASSWORD')
    destinatario = os.getenv('ALERT_EMAIL_TO')

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🚨 ALERTA CRÍTICO: Falha no projeto {nome_projeto}"
    msg["From"] = remetente
    msg["To"] = destinatario


    html = f"""
    <!DOCTYPE html>
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #f8f9fa; padding: 20px; margin: 0;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; padding: 20px; border-top: 6px solid #dc3545; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
          
          <h2 style="color: #dc3545; margin-top: 0;">⚠️ Ocorreu uma Falha</h2>
          
          <p style="color: #333333; font-size: 16px;">
            O robô <strong>{nome_projeto}</strong> encontrou um problema e foi interrompido.
          </p>
          
          <h3 style="color: #555555; margin-bottom: 5px;">Mensagem do Erro:</h3>
          <div style="background-color: #f8d7da; color: #721c24; padding: 12px; border-radius: 5px; border-left: 4px solid #f5c6cb; font-family: monospace; font-size: 14px;">
            {mensagem_erro}
          </div>

          <h3 style="color: #555555; margin-bottom: 5px; margin-top: 20px;">Detalhes Técnicos (Log):</h3>
          <div style="background-color: #212529; color: #20c997; padding: 12px; border-radius: 5px; font-family: monospace; font-size: 12px; white-space: pre-wrap;">
            {detalhes_tecnicos}
          </div>
          
          <p style="color: #999999; font-size: 12px; margin-top: 30px; text-align: center;">
            Alerta gerado automaticamente pelo sistema de monitoramento.
          </p>
          
        </div>
      </body>
    </html>
    """

    msg.attach(MIMEText(html, "html"))


    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(remetente, senha)
        server.sendmail(remetente, destinatario, msg.as_string())
        server.quit()
        log.warning(f"📩 Alerta de erro enviado para {destinatario}.")
        log.warning('-'*30)
    except Exception as e:
        log.warning(f"❌ Erro fatal: Não foi possível enviar o e-mail de alerta. Motivo: {e}")



def human_wait(page,min_temp_ms,max_temp_ms):

    """
    Aguarda um intervalo aleatório para simular comportamento humano
    durante a navegação com Playwright.

    Args:
        page (Page): Instância da página Playwright ativa.
        min_temp_ms (int): Tempo mínimo de espera em milissegundos.
        max_temp_ms (int): Tempo máximo de espera em milissegundos.
    """

    delay = random.randint(min_temp_ms,max_temp_ms)
    
    page.wait_for_timeout(delay)


def tratment_of_df(df:pd.DataFrame) -> pd.DataFrame:
  

  """
    Aplica tratamentos de limpeza e padronização em um DataFrame de remuneração.

    As transformações aplicadas são:
        1. Remove linhas cujo primeiro campo contenha "(*)" (rodapés do portal).
        2. Substitui vírgulas por pontos em todos os campos (padrão numérico BR → EN).
        3. Converte colunas para tipo numérico onde possível.

    Args:
        df (pd.DataFrame): DataFrame bruto lido do CSV de remuneração.

    Returns:
        pd.DataFrame: DataFrame limpo e com tipos corrigidos.
    """

  df_copia = df.copy()

  try:
      df_copia = df_copia[~df_copia.iloc[:, 0].str.contains(r"\(\*\)", na=False)]
  except:
      pass

  for coluna in df_copia.columns:
          df_copia[coluna] = df_copia[coluna].astype(str).str.replace(",", ".", regex=False)


  for col in df_copia.columns:
      try:
          df_copia[col] = pd.to_numeric(df_copia[col])
      except:
          pass
      

  return df_copia


def create_resume(df:pd.DataFrame) -> pd.DataFrame:

    """
    Gera um DataFrame resumido com as principais métricas salariais
    do mês a partir dos dados de remuneração.

    As métricas calculadas são:
        - top_10_salarios: lista com os 10 maiores salários brutos.
        - total_servidores: total de servidores no arquivo.
        - media_salarial: média salarial bruta arredondada em 2 casas.

    Args:
        df (pd.DataFrame): DataFrame tratado com os dados de remuneração.

    Returns:
        pd.DataFrame: DataFrame com índice nomeado e coluna ``resultado``.
        None: Se o DataFrame resultante estiver vazio.
    """

    count_income = df['id_servidor_portal'].count()
    top_10_income = df.nlargest(10,'remuneracao basica bruta (r$)')['remuneracao basica bruta (r$)'].tolist()
    income_average = df['remuneracao basica bruta (r$)'].mean()


    linhas_resumo = pd.DataFrame([
    pd.Series({'resultado': top_10_income}),
    pd.Series({'resultado': count_income}),
    pd.Series({'resultado': round(income_average,2)})],
    index=
    ['top_10_salarios',
    'total_servidores',
    'media_salarial']
    )
    
    if not linhas_resumo.empty:
        return linhas_resumo
    

    log.critical("Não foi possível criar o resumo — DataFrame resultante está vazio.")
    log.critical('-'*30)
    return None
