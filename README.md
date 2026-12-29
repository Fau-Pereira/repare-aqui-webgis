# 🏙️ RepareAqui — Ouvindo Nosso Bairro • Salvador

**Versão:** 1.2.0 (Atualização: Experiência WebGIS aprimorada, SSO gov.br e Login Corporativo)

O **RepareAqui** é uma plataforma WebGIS voltada para cidades inteligentes (*Smart Cities*) e zeladoria urbana participativa em Salvador-BA. O sistema permite que cidadãos relatem problemas de infraestrutura urbana diretamente em um mapa interativo, enquanto a gestão municipal (Prefeitura) acompanha os dados em um painel corporativo com mapas de calor (*Heatmaps*), filtros inteligentes e triagem automatizada por Inteligência Artificial.

---

## ✨ Novidades da Versão 1.2.0

* **Autenticação Unificada via gov.br (`/portal-govbr`):** Portal SSO simulado em duas etapas (CPF com máscara automática + Senha) que autentica o cidadão e redireciona diretamente para o mapa logado com selo `gov.br`.
* **Login Corporativo Exclusivo (`/login-corporativo`):** Autenticação institucional com e-mail e senha criptografada (`Werkzeug Password Hash`) e proteção de rota no Painel de Gestão.
* **Novo Design Institucional**
  * **Mapa do Cidadão (`/mapa`):** Mapa em tela cheia (`100vh x 100vw`) com menu superior flutuante em *Glassmorphism*, contador individual de registros do cidadão, menu suspenso no perfil do usuário e controles minimalistas.
  * **Telas de Acesso (`/login` e `/login-corporativo`):** Layout espelhado (Fundo Azul com letras brancas para o Cidadão; Fundo Branco com letras azuis para o Corporativo) e modal de **Canais de Atendimento** (Fala Salvador 156, Ouvidoria e Prefeitura-Bairro).
* **Página "Minhas Solicitações" (`/minhas-solicitacoes`):** Área dedicada para o cidadão acompanhar todos os seus chamados, número de protocolo, data/hora de abertura, secretaria responsável e status em tempo real.
* **Botão "📍 Minha Localização" com Fallback Automático:** Usa a API de Geolocalização do navegador e conta com fallback inteligente via rede/IP para computadores Linux/Desktop sem chip GPS físico.
* **Usabilidade baseada nas 10 Heurísticas de Nielsen:**
  * Feedback visual não-bloqueante (*Toasts*), prevenção de duplo envio durante análise da IA, cancelamento do modo de seleção via botão ou tecla `Esc`, e exibição das colunas **Urgência (IA)** e **Órgão Sugerido (IA)** com busca e filtro por status no Painel Corporativo.
* **Segurança, Clean Code e Exportação SIG:**
  * Autenticação **JWT + RBAC multi-nível**, proteção contra *SQL Injection* e *IDOR*, validação com **Pydantic v2**, remoção de EXIF em uploads e exportação **CSV/GeoJSON (RFC 7946)** anonimizada diretamente do banco principal (além de Portal de Transparência Ativa em `/transparencia`).

### Funcionalidades da Versão 1.1.0 (Mantidas e Aprimoradas)
* **Triagem com Inteligência Artificial:** Integração com LLM (Google Gemini) via LangChain para analisar a descrição do problema, classificar o nível de urgência (`Baixa`, `Média`, `Alta`) e sugerir a secretaria responsável (`SEMAN`, `TRANSALVADOR`, `LIMPURB`, `DESAL`).
* **Protocolo Único:** Geração de protocolos únicos baseados em *timestamp* e UUID (`REP-...`).
* **Proteção de Sessão:** *Rollback* automático no banco de dados em caso de falhas externas.

---

## 🖥️ Interfaces do Sistema

| Rota | Componente | Descrição |
| :--- | :--- | :--- |
| `/login` | `Login.jsx` | Acesso do Cidadão (Fundo Azul), botão **Entrar com gov.br**, login por código OTP via e-mail e modal de Canais de Atendimento. |
| `/portal-govbr` | `PortalGovBr.jsx` | Ambiente de Autenticação Unificada gov.br (identificação por CPF e senha com redirecionamento automático). |
| `/login-corporativo` | `LoginCorporativo.jsx` | Acesso Corporativo da Prefeitura (Fundo Branco com letras azuis) via e-mail institucional e senha. |
| `/mapa` | `Mapa.jsx` | Mapa interativo em tela cheia com menu flutuante, botão **Minha Localização**, contador de registros do usuário e abertura de chamados. |
| `/minhas-solicitacoes` | `MinhasSolicitacoes.jsx` | Histórico completo das solicitações abertas pelo cidadão logado com acompanhamento de status. |
| `/painel` | `Dashboard.jsx` | Painel de Gestão Municipal com métricas (MTTR e Concordância IA), **Mapa de Calor ponderado**, filtros server-side, revisão **HITL** e exportação CSV/GeoJSON. |
| `/transparencia` | `Transparencia.jsx` | Portal público de **Transparência Ativa (LAI / CC-BY-4.0)** com indicadores agregados, hotspots espaciais e download de Dados Abertos sem PII. |

---

## 📐 Documentação de Arquitetura

* [Arquitetura Evolutiva (Operacional, PostGIS, IA e Lakehouse Medalhão)](docs/arquitetura/arquitetura_evolutiva.md)
* [Decisões Arquiteturais — ADRs (`ADR-001` a `ADR-007`)](docs/arquitetura/decisoes_arquiteturais_adr.md)
* [Evolução de Maturidade Técnica e Métricas Verificadas (P0 → P3)](docs/arquitetura/evolucao_maturidade.md)

---

## 🛠️ Tecnologias Utilizadas

**Frontend (Cidadão e Painel Corporativo)**
* React.js (com Vite)
* React Router DOM (Roteamento SPA)
* Leaflet & React-Leaflet (WebGIS)
* Leaflet.heat (Mapa de Calor de Densidade Urbana)
* Axios (Consumo da API REST)

**Backend (API RESTful & Geoprocessamento)**
* Python 3 (Flask)
* SQLAlchemy (ORM) & Werkzeug Security (Hash de Senhas)
* LangChain & Google Generative AI (Agente Despachante Gemini)
* PostgreSQL + PostGIS (Banco de Dados Principal via Docker)
* SQLite3 (Protótipo leve e exportação rápida CSV/GeoJSON)

---

## 🚀 Passo a Passo para Rodar o Sistema Completo

### Pré-requisitos
* **Docker** e **Docker Compose** (ou PostgreSQL local rodando na porta `5432`)
* **Python 3.10+**
* **Node.js 18+** e **npm**

---

### 1. Configurar Variáveis de Ambiente e Subir o Banco de Dados (PostgreSQL / PostGIS)
Na raiz do projeto, copie o arquivo de exemplo e defina credenciais fortes (nunca versione `.env`):
```bash
cp .env.example .env
cp backend/.env.example backend/.env
```
Edite `.env` e `backend/.env` preenchendo `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL`, `SECRET_KEY` e `JWT_SECRET_KEY` (dica: gere chaves seguras com `python -c "import secrets; print(secrets.token_hex(32))"`).

Em seguida, inicie o container do banco de dados:
```bash
docker compose up -d
```
*(O banco ficará acessível apenas localmente em `127.0.0.1:5432` com healthcheck automático.)*

---

### 2. Configurar e Rodar o Backend (API Flask + JWT + RBAC + IA)
Abra um novo terminal e entre na pasta `backend`:
```bash
cd backend
```

Crie e ative o ambiente virtual:
```bash
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate
```

Instale as dependências da aplicação (ou `requirements-dev.txt` para incluir `pytest` e `ruff`):
```bash
pip install -r requirements.txt
```

Crie o usuário gestor corporativo via CLI (sem credenciais fixas no código):
```bash
flask --app run:app create-admin
```

Inicie o servidor Flask (por padrão `FLASK_DEBUG=0` e `FLASK_HOST=127.0.0.1`):
```bash
python run.py
```
* O backend ficará disponível em `http://127.0.0.1:5000`.
* **Segurança:** Todas as rotas `/api/corporativo/*` exigem JWT com perfil `corporativo`; `/api/cidadao/registrar`, `/api/cidadao/minhas-ocorrencias` e `/api/cidadao/meu-historico` exigem JWT válido do titular.
* **Aviso gov.br:** A tela `/portal-govbr` é uma **simulação local de demonstração** (controlada por `DEMO_GOVBR_ENABLED=true`) e não possui integração oficial OIDC com o gov.br.

---

### 3. Configurar e Rodar o Frontend (React + Vite)
Abra um terceiro terminal e entre na pasta `frontend`:
```bash
cd frontend
```

Instale os pacotes e inicie o servidor de desenvolvimento:
```bash
npm install
npm run dev
```
* Acesse a aplicação no navegador em: **`http://localhost:5173`**

---

## 🧪 Roteiro de Teste de Ponta a Ponta (E2E)

1. **Login via gov.br (`/login` → `/portal-govbr`):**
   * Acesse `http://localhost:5173/login`.
   * Clique em **Entrar com gov.br**, digite um CPF de 11 dígitos (ex.: `123.456.789-00`), informe seu nome e uma senha qualquer e clique em **Entrar**.
   * Você será redirecionado automaticamente para `/mapa` já autenticado.
2. **Mapeamento e Registro de Problema (`/mapa`):**
   * Teste o botão **`📍 Minha Localização`** no canto inferior direito.
   * Clique em **`+ Reportar Problema`**, selecione um ponto no mapa de Salvador, escolha a categoria, descreva o problema e clique em **Registrar Solicitação**.
   * Veja a notificação com o número do protocolo gerado e o contador superior atualizar com o seu registro.
3. **Acompanhamento do Cidadão (`/minhas-solicitacoes`):**
   * Clique no seu nome no canto superior direito do mapa e selecione **📋 Minhas Solicitações** (ou clique no contador de registros no topo) para ver os detalhes do chamado recém-aberto.
4. **Acesso e Gestão Corporativa (`/login-corporativo` → `/painel`):**
   * Acesse `http://localhost:5173/login-corporativo`.
   * Entre com o e-mail e a senha criados anteriormente via `flask --app run:app create-admin`.
   * No **Painel de Gestão (`/painel`)**, confira os indicadores, o **Mapa de Calor**, a **Urgência** e o **Órgão Sugerido pela IA**, filtre os chamados e altere o status da ocorrência para **Em Andamento** ou **Resolvido**.
   * Retorne para **Minhas Solicitações** na visão do cidadão e veja o status atualizado!

---

## 📦 Protótipo Legado e Pipeline Analítico

* O protótipo inicial em SQLite foi arquivado em [`legacy/prototipo_sqlite/`](legacy/prototipo_sqlite/README.md).
* O pipeline analítico **Medalhão (Bronze / Silver / Gold)** e de **Inteligência Territorial** com DuckDB + Parquet encontra-se em [`data-analytics/`](data-analytics/medallion_pipeline.py).
* A avaliação offline de qualidade da triagem (**Golden Dataset** com Precision, Recall, Macro-F1 e testes contra *prompt injection*) encontra-se em [`backend/evals/evaluate_triagem.py`](backend/evals/evaluate_triagem.py).
