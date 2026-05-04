from playwright.sync_api import sync_playwright, Playwright, TimeoutError as PlaywrightTimeoutError
import structlog
import time 
import random
import pandas as pd
import rarfile
import zipfile
import os
import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv
from utils import *
from pathlib import Path
import re
import shutil
from utils import *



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



# # --------------------------------------------------
# ## Logging testing - teste o loggin nestas linhas.

# # log.info("hello, %s!", "world", key="value!", more_than_strings=[1, 2, 3])
# # log.warning("hello, %s!", "world", key="value!", more_than_strings=[1, 2, 3])
# # log.error("hello, %s!", "world", key="value!", more_than_strings=[1, 2, 3])
# # log.critical("hello, %s!", "world", key="value!", more_than_strings=[1, 2, 3])
# # log.debug("hello, %s!", "world", key="value!", more_than_strings=[1, 2, 3])

# # --------------------------------------------------

def main(year_param_global,month_param_global):


    """
    Orquestra o pipeline completo de extração, transformação e salvamento
    dos dados de remuneração de servidores federais.

    As etapas executadas são:
        1. Download do arquivo compactado via Playwright.
        2. Descompactação do arquivo no diretório de downloads.
        3. Localização do CSV de remuneração extraído.
        4. Tratamento e normalização dos dados.
        5. Geração do resumo com métricas salariais.
        6. Exportação dos arquivos tratado e resumo em ``final_files/``.
        7. Limpeza dos arquivos temporários em ``downloads/``.

    Args:
        year_param_global (str): Ano de referência para a extração (ex: "2024").
        month_param_global (str): Mês de referência para a extração (ex: "Janeiro").

    Returns:
        None: Os arquivos gerados são salvos diretamente em disco em
            ``final_files/``.
    """




    
    log.info('-' * 30)
    log.info(f'Robô iniciando...' )
    log.info(f'Paramêtros recebidos:' )
    log.info(f'Mês {month_param_global}, ano {year_param_global}')
    log.info(f'Iniciando extração de arquivos para {month_param_global}, ano {year_param_global}...')
    log.info('-' * 30)



    with sync_playwright() as playwright:
            caminho_rar = baixar_arquivos(playwright, year_param_global, month_param_global)


    if caminho_rar is None:
            log.critical("Falha no download. Encerrando.")

    else:

        descompactar_arquivos(caminho_rar, Path("downloads"))
        
        caminho_remune = encontrar_csv_remu(caminho_rar)


        df_tratado = processar_dados(caminho_remune,year_param_global,month_param_global)

        df_resumo = create_resume(df_tratado)

        log.info('Salvando arquivo de remuneracao tratado...')
        df_tratado.to_csv(f'final_files/servidores_{month_param_global}_{year_param_global}.csv',index=False,encoding='UTF-8-sig')
        log.info('Arquivo de remuneracao tratado salvado')
        log.info(f'Salvo em: final_files/servidores_{month_param_global}_{year_param_global}.csv')
        log.info('')


        log.info('Salvando arquivo de resumo remuneracao..')
        df_resumo.to_csv(f'final_files/resumo_servidores_{month_param_global}_{year_param_global}.csv',encoding='UTF-8-sig')
        log.info('Arquivo de resumo remunerecao salvado')
        log.info(f'Salvo em: final_files/resumo_servidores_{month_param_global}_{year_param_global}.csv')
        log.info('')

        


        caminho = Path(caminho_remune)
        pasta = caminho.parent 

        for item in pasta.iterdir():
            try:
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
            except Exception as e:
                log.warning(f"Erro ao deletar {item}: {e}")


if __name__=="__main__":

    parser = argparse.ArgumentParser(description="Extrator do Portal")
    parser.add_argument("--ano", type=validar_ano_input_argparse, required=True)
    parser.add_argument("--mes", type=validar_mes_input_argparse, required=True)
    
    args = parser.parse_args()

    main(args.ano,args.mes)



