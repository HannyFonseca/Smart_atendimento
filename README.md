# Smart Atendimento 🤖

Sistema inteligente de atendimento ao cliente desenvolvido em Python, utilizando Inteligência Artificial para classificar solicitações, identificar prioridades e direcionar atendimentos automaticamente.

O projeto tem como objetivo demonstrar a aplicação de IA e automação na melhoria dos processos de atendimento ao cliente.

## 🎯 Objetivos

- Automatizar a classificação das mensagens recebidas.
- Identificar o departamento responsável por cada solicitação.
- Classificar prioridades em Alta, Média e Baixa.
- Direcionar atendimentos automaticamente.
- Armazenar informações em banco de dados.
- Evitar registros duplicados.
- Permitir o reprocessamento de mensagens após falhas.
- Organizar atendimentos que necessitam de intervenção humana.

## 🛠️ Tecnologias utilizadas

- **Python:** linguagem principal do projeto.
- **FastAPI:** desenvolvimento da API.
- **Groq API:** integração com Inteligência Artificial.
- **SQLAlchemy:** mapeamento e gerenciamento do banco de dados.
- **SQLite:** armazenamento dos atendimentos.
- **Streamlit:** desenvolvimento do dashboard.
- **Pandas:** manipulação de dados.
- **Pytest:** testes automatizados.
- **Git e GitHub:** versionamento e organização do projeto.

## ⚙️ Funcionalidades

### Inteligência Artificial
- Análise automática das mensagens.
- Identificação do departamento responsável.
- Classificação de prioridades.
- Retorno de nível de confiança da classificação.

### Gerenciamento de atendimentos
- Recebimento de mensagens por API.
- Armazenamento dos atendimentos no SQLite.
- Direcionamento automático para departamentos.
- Organização de atendimentos para intervenção humana.

### Integração com WhatsApp
- Estrutura de webhook para recebimento de mensagens.
- Identificação de mensagens por identificador exclusivo.
- Proteção contra atendimentos duplicados.
- Controle de status do processamento.
- Reprocessamento de mensagens após falhas.

A integração com a WhatsApp Cloud API está em fase de validação e depende da liberação da conta empresarial pela Meta.

### Segurança e confiabilidade
- Autenticação da API por chave de acesso.
- Proteção de credenciais por variáveis de ambiente.
- Controle de mensagens duplicadas.
- Registro de falhas e recuperação de processamento.

## 🔄 Fluxo do sistema

1. Recebimento da mensagem do cliente.
2. Identificação e registro da solicitação.
3. Análise da mensagem pela Inteligência Artificial.
4. Classificação do assunto e da prioridade.
5. Direcionamento ao departamento responsável.
6. Armazenamento das informações no banco de dados.
7. Encaminhamento para atendimento humano quando necessário.
8. Reprocessamento em caso de falha na classificação.

## 🗂️ Estrutura do projeto

```text
smart_atendimento/
│
├── api/
├── atendimento_humano/
├── banco_de_dados/
├── direcionamento/
├── inteligencia_artificial/
├── integracoes/
│   └── whatsapp/
├── recebimento/
├── dashboard/
├── testes/
│
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

## 🚀 Como executar o projeto

### 1. Clonar o repositório

```bash
git clone URL_DO_REPOSITORIO
```

### 2. Entrar na pasta

```bash
cd smart_atendimento
```

### 3. Criar o ambiente virtual

```bash
python -m venv .venv
```

### 4. Ativar o ambiente virtual

No Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 6. Configurar as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto:

```env
GROQ_API_KEY=sua_chave_groq
SMART_ATENDIMENTO_API_KEY=sua_chave_de_acesso
```

Nunca publique suas chaves de acesso no GitHub.

### 7. Executar a API

```bash
python -m uvicorn api.main:app --reload
```

A API estará disponível em:

```text
http://127.0.0.1:8000
```

A documentação interativa poderá ser acessada em:

```text
http://127.0.0.1:8000/docs
```

## 🧪 Testes automatizados

O projeto utiliza Pytest para validar suas funcionalidades.

Para executar os testes:

```bash
python -m pytest
```

**Última validação local: 34 testes aprovados.**

Os testes abrangem:

- API e autenticação.
- Atendimento humano.
- Classificação por IA.
- Direcionamento.
- Integração e recebimento de mensagens pelo WhatsApp.
- Prevenção de duplicidades.
- Reprocessamento após falhas.

## 📌 Status do projeto

**Em desenvolvimento.**

A API local, a classificação com Groq, o armazenamento em SQLite e os testes automatizados estão implementados.

A integração com a WhatsApp Cloud API ainda depende da liberação da conta pela Meta.

## 👩‍💻 Sobre o projeto

Projeto pessoal desenvolvido para fins de aprendizado e construção de portfólio, com foco em Python, Inteligência Artificial, automação de processos e desenvolvimento de APIs.

O Smart Atendimento representa a aplicação prática de tecnologias de automação para melhorar a organização e a eficiência dos processos de atendimento ao cliente.
## 📸 Demonstração visual

### Dashboard do Smart Atendimento

![Dashboard do Smart Atendimento](docs/imagens/dashboard.png)