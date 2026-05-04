# 🤖 Robô de Extração — Remuneração de Servidores Federais

Automação em Python que extrai, processa e resume dados públicos de remuneração de servidores do Executivo Federal a partir do [Portal da Transparência](https://portaldatransparencia.gov.br).

O robô navega automaticamente pelo portal, baixa o arquivo compactado do mês/ano informados, descompacta, trata o CSV de remuneração e gera dois arquivos finais: a base completa tratada e um resumo com indicadores agregados.

---

## 📑 Sumário

- [Visão geral](#-visão-geral)
- [Arquitetura do pipeline](#️-arquitetura-do-pipeline)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação](#-instalação)
- [Configuração (.env)](#-configuração-env)
- [Como usar](#-como-usar)
- [Estrutura do projeto](#-estrutura-do-projeto)
- [Saídas geradas](#-saídas-geradas)
- [Tratamento de erros e alertas](#-tratamento-de-erros-e-alertas)
- [Solução de problemas](#-solução-de-problemas)
- [Próximos passos](#-próximos-passos-roadmap)

---

## 🎯 Visão geral

| Item | Descrição |
|---|---|
| **Fonte de dados** | Portal da Transparência — Servidores (Ativos e Inativos) — origem `Servidores_SIAPE` |
| **Frequência sugerida** | Mensal (após publicação dos dados pelo portal) |
| **Entrada** | Ano e mês via linha de comando |
| **Saída** | 2 arquivos CSV: base tratada + resumo de indicadores |
| **Tecnologia principal** | Playwright (automação de navegador) + Pandas (tratamento) |

---

## 🏗️ Arquitetura do pipeline

O robô segue um pipeline de 4 etapas independentes, cada uma encapsulada em sua própria função:

```
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  1. DOWNLOAD     │───▶│ 2. DESCOMPACTAR  │───▶│  3. PROCESSAR    │───▶│  4. RESUMIR      │
│                  │    │                  │    │                  │    │                  │
│ baixar_arquivos  │    │ descompactar_    │    │ processar_dados  │    │ create_resume    │
│ (Playwright)     │    │ arquivos         │    │ (pandas)         │    │ (pandas)         │
└──────────────────┘    └──────────────────┘    └──────────────────┘    └──────────────────┘
   downloads/*.rar         downloads/*.csv         df tratado            df_resumo
                                                                              │
                                                                              ▼
                                                              final_files/servidores_*.csv
                                                              final_files/resumo_*.csv
```

Caso qualquer etapa falhe, um e-mail de alerta é disparado automaticamente para o destinatário configurado.

---

## ✅ Pré-requisitos

- **Python 3.10 ou superior**
- **WinRAR** (Windows) ou **unrar** (Linux/Mac) — necessário para a biblioteca `rarfile` descompactar arquivos `.rar` retornados pelo portal
- **Conta de e-mail Gmail** com [senha de aplicativo](https://support.google.com/accounts/answer/185833) gerada (para alertas de erro)
- **Conexão com a internet** estável (o portal pode ser instável em horários de pico)

### Instalando o `unrar`

| Sistema | Comando |
|---|---|
| Windows | Já incluso na pasta `unrar_tool/UnRAR.exe` (referenciar via variável `UNRAR_LIB_PATH`) ou instalar [WinRAR](https://www.win-rar.com/) |
| Ubuntu/Debian | `sudo apt-get install unrar` |
| macOS | `brew install unar` |

---

## 🔧 Instalação

```bash
# 1. Clone ou extraia o projeto
cd robo_remuneracao_executivo_federais

# 2. Crie e ative um ambiente virtual
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Instale o navegador do Playwright
playwright install chromium
```

> 💡 **Caso não exista `requirements.txt`**, gere um a partir do ambiente atual com `pip freeze > requirements.txt` ou instale manualmente:
>
> ```bash
> pip install playwright structlog pandas rarfile python-dotenv
> ```

---

## 🔐 Configuração (.env)

Crie um arquivo chamado **`.env`** na raiz do projeto com o seguinte conteúdo:

```env
# Credenciais do remetente dos alertas (Gmail)
EMAIL_ADDRESS="seu_email@gmail.com"
EMAIL_PASSWORD="xxxx xxxx xxxx xxxx"   # Senha de aplicativo do Gmail

# E-mail que receberá os alertas de erro
ALERT_EMAIL_TO="destinatario@dominio.com"
```

> ⚠️ **NUNCA** comite o arquivo `.env` no Git. Ele já está listado no `.gitignore`.
>
> **Senha de aplicativo:** o Gmail não aceita a senha normal da conta para envio via SMTP. Você precisa gerar uma senha de aplicativo de 16 caracteres em [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords).

---

## 🚀 Como usar

O robô é executado pela linha de comando, recebendo dois parâmetros obrigatórios: `--ano` e `--mes`.

### Exemplo básico

```bash
python main.py --ano 2024 --mes Fevereiro
```

### Parâmetros aceitos

| Parâmetro | Tipo | Valores válidos | Descrição |
|---|---|---|---|
| `--ano` | inteiro | de **2013** até o ano atual | Ano dos dados a extrair |
| `--mes` | texto | nome do mês por extenso (`Janeiro`, `Fevereiro`, ..., `Dezembro`) | Mês dos dados a extrair |

### Exemplos práticos

```bash
# Extrair dados de Janeiro de 2025
python main.py --ano 2025 --mes Janeiro

# Extrair dados de Dezembro de 2015 (dados históricos)
python main.py --ano 2015 --mes Dezembro

# O robô valida os parâmetros antes de iniciar — entradas inválidas falham rapidamente
python main.py --ano 2010 --mes Fevereiro
# ❌ argument --ano: O ano deve estar entre 2013 e 2026.
```

### Tempo estimado de execução

- Download: **30s a 3min** (depende da estabilidade do portal)
- Descompactação: **10s a 1min** (arquivos podem chegar a centenas de MB)
- Tratamento + resumo: **15s a 1min**
- **Total típico: 2 a 6 minutos**

---

## 📁 Estrutura do projeto

```
robo_remuneracao_executivo_federais/
│
├── main.py                  # Ponto de entrada — orquestra o pipeline
├── utils.py                 # Funções de download, tratamento, resumo e alertas
│
├── .env                     # Credenciais (NÃO versionar)
├── .gitignore               # Arquivos ignorados pelo Git
├── requirements.txt         # Dependências Python
├── README.md                # Este arquivo
│
├── downloads/               # 📥 Arquivos temporários baixados/descompactados
│                            # (limpada automaticamente ao fim da execução)
│
├── final_files/             # 📤 Arquivos finais entregues pelo robô
│   ├── servidores_<Mes>_<Ano>.csv         # Base completa tratada
│   └── resumo_servidores_<Mes>_<Ano>.csv  # Resumo de indicadores
│
└── unrar_tool/              # Binário UnRAR para Windows (opcional)
    └── UnRAR.exe
```

### Arquivos principais

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Lê argumentos, orquestra as 4 etapas do pipeline, salva saídas e limpa pasta temporária |
| `utils.py` | Implementa todas as funções utilitárias do pipeline (ver tabela abaixo) |

### Funções de `utils.py`

| Função | Etapa | O que faz |
|---|---|---|
| `validar_ano_input_argparse` | Entrada | Valida que o ano é numérico e entre 2013 e o ano atual |
| `validar_mes_input_argparse` | Entrada | Valida que o mês é um nome válido por extenso |
| `verificar_ano_e_mes` | Download | Confirma na página que o ano/mês selecionados estão disponíveis |
| `baixar_arquivos` | Download | Navega o portal com Playwright e baixa o arquivo compactado |
| `descompactar_arquivos` | Descompactar | Detecta zip ou rar e extrai o conteúdo |
| `encontrar_csv_remu` | Descompactar | Localiza o CSV de remuneração entre os arquivos extraídos |
| `processar_dados` | Processar | Lê o CSV, normaliza nomes de colunas e aplica tratamento |
| `tratment_of_df` | Processar | Remove linhas inválidas e converte colunas numéricas |
| `create_resume` | Resumir | Gera DataFrame com top 10 salários, contagem total e média |
| `enviar_alerta_erro` | Suporte | Envia e-mail HTML com detalhes do erro |
| `human_wait` | Suporte | Aguarda tempo aleatório entre cliques (anti-detecção) |

---

## 📤 Saídas geradas

Após uma execução bem-sucedida, dois arquivos são criados na pasta `final_files/`:

### 1. Base completa tratada

**Arquivo:** `final_files/servidores_<Mes>_<Ano>.csv`

CSV com todos os registros do mês, com colunas normalizadas (minúsculas, sem acentos) e tipos numéricos convertidos. Encoding **UTF-8 com BOM** para compatibilidade com Excel.

### 2. Resumo de indicadores

**Arquivo:** `final_files/resumo_servidores_<Mes>_<Ano>.csv`

CSV com 3 linhas de indicadores:

| Indicador | Descrição |
|---|---|
| `top_10_salarios` | Lista com as 10 maiores remunerações básicas brutas do mês |
| `total_servidores` | Quantidade total de servidores no arquivo |
| `media_salarial` | Média aritmética da remuneração básica bruta |

> 📌 **Observação:** o campo `top_10_salarios` é salvo como string de lista (`"[53451.64, 53451.58, ...]"`). Para análises programáticas, convém reestruturar como tabela longa em iterações futuras.

---

## 🚨 Tratamento de erros e alertas

O robô possui múltiplas camadas de tratamento:

### Retry automático
- **Download:** até 4 tentativas com backoff progressivo (5s, 10s, 15s, 20s)
- **Descompactação:** até 5 tentativas
- **Localização do CSV:** até 4 tentativas

### Validações antes da execução
- Ano dentro do intervalo permitido (2013 → ano atual)
- Mês como nome válido por extenso
- Disponibilidade do ano/mês no próprio site (verificado dinamicamente)

### Alerta por e-mail
Em caso de erro crítico não recuperável, um e-mail HTML é enviado para o endereço configurado em `ALERT_EMAIL_TO`, contendo:
- Nome do projeto
- Mensagem do erro
- Stack trace técnico completo

---

## 🔧 Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| `playwright._impl._errors.TimeoutError` | Portal lento ou indisponível | Aguardar e tentar novamente; verificar se o site responde no navegador |
| `rarfile.RarCannotExec: Cannot find working tool` | `unrar` não instalado | Instalar conforme [pré-requisitos](#-pré-requisitos) |
| `KeyError: 'remuneracao basica bruta (r$)'` | Portal mudou nome da coluna | Inspecionar `df.columns` e atualizar `create_resume` em `utils.py` |
| `❌ Erro fatal: Não foi possível enviar o e-mail` | Senha de aplicativo inválida ou bloqueada | Gerar nova senha em [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) |
| `O ano XXXX não encontrado nos dados` | Ano fora do range disponível no portal | Conferir os anos listados no portal manualmente |
| Cores estranhas nos logs | Tema do VS Code conflita com ANSI | Em `main.py` e `utils.py`, alterar `ConsoleRenderer(colors=True)` para `colors=False` |

### Logs

O robô usa `structlog` com timestamps e níveis (`info`, `warning`, `error`, `critical`). Os logs aparecem no console em tempo real e ajudam a diagnosticar onde a execução parou.

---


## 📜 Licença

Projeto interno. Os dados extraídos são públicos e disponibilizados pelo Governo Federal sob os termos da [Lei de Acesso à Informação (Lei nº 12.527/2011)](http://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12527.htm).

---

## 👤 Autor

Desenvolvido por **Guilherme Carvalho**.

Em caso de dúvidas ou problemas, abra uma issue no repositório ou entre em contato com o autor.