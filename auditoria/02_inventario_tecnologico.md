# 02 — Inventário Tecnológico e Diagnóstico de Repositório

**Projeto:** RepareAqui — Ouvindo Nosso Bairro • Salvador  
**Responsável:** Agente 1 — Arquiteto de Soluções (Orquestrador)  
**Natureza da Inspeção:** Análise estática estritamente somente leitura (sem alterações em arquivos originais, sem instalação de dependências e sem execução de serviços externos).  
**Base Inspecionada:** Snapshot do diretório `repare-aqui-webgis-main` (sem metadados `.git`).

---

## 1. Visão Geral do Repositório

O repositório apresenta **duas bases de código desconectadas coexistindo na mesma estrutura**, além de um conjunto expressivo de arquivos vazios (placeholders de 0 bytes) e resíduos acidentais de terminal:

1. **Aplicação Principal (v1.2.0 segundo [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md)):** SPA em React/Vite (`frontend/`) consumindo uma API REST em Flask (`backend/`) com SQLAlchemy e PostgreSQL/PostGIS via Docker Compose.
2. **Protótipo Legado na Raiz:** Aplicação monolítica Flask ([app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py)) servindo HTML/JS puro ([templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html)) conectado a um banco SQLite local ([banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db)) e dois scripts de exportação ([export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py) e [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py)).

---

## 2. Classificação Completa de Arquivos

### 2.1 Arquivos Ativos — Aplicação Principal

| Caminho | Papel | Linhas / Tamanho | Observações |
| :--- | :--- | :---: | :--- |
| [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml) | Orquestração local de banco | 17 linhas | Define apenas o serviço `db` (`postgis/postgis:15-3.3`). |
| [backend/run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py) | Entrypoint Flask + DDL/seed | 35 linhas | Executa `db.create_all()`, `ALTER TABLE`, seed de gestor e `app.run(debug=True, host='0.0.0.0')`. |
| [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py) | Factory Flask + Blueprints | 31 linhas | Registra `/api/cidadao`, `/api/auth`, `/api/corporativo`. Não define `SECRET_KEY` nem CORS. |
| [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py) | Modelos ORM SQLAlchemy | 49 linhas | 5 tabelas (`usuarios`, `secretarias`, `ocorrencias`, `historico_status`, `tokens_acesso`). Sem colunas PostGIS. |
| [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py) | Rotas de autenticação | 171 linhas | OTP simulado, login corporativo e simulação local gov.br. Sem JWT/sessão. |
| [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py) | Rotas do cidadão | 133 linhas | Registro, listagem global e histórico por `usuario_id`/`email`. |
| [backend/app/routes/corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py) | Rotas da gestão municipal | 50 linhas | Listagem geral e atualização de status sem autenticação/RBAC. |
| [backend/app/services/ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py) | Serviço de triagem por IA | 47 linhas | LangChain + `ChatGoogleGenerativeAI(model="gemini-pro")`. |
| [backend/app/services/email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py) | Serviço SMTP / simulação | 49 linhas | Envio síncrono via Gmail SMTP ou fallback via `print`. |
| [frontend/package.json](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/package.json) | Manifesto Node/Vite | 32 linhas | React 19, Vite 8, React-Leaflet 5, Axios 1.18. |
| [frontend/vite.config.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/vite.config.js) | Configuração Vite + Proxy | 15 linhas | Proxy `/api` → `http://127.0.0.1:5000`. |
| [frontend/src/App.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/App.jsx) | Roteamento SPA | 26 linhas | 6 rotas públicas sem guardas de rota centralizadas. |
| [frontend/src/pages/Login.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Login.jsx) | Acesso cidadão (OTP + gov.br) | 343 linhas | Estilos inline; modal de canais de atendimento. |
| [frontend/src/pages/PortalGovBr.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/PortalGovBr.jsx) | Tela simulada gov.br | 188 linhas | Coleta CPF, nome e senha e envia para `/api/auth/login-govbr`. |
| [frontend/src/pages/LoginCorporativo.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/LoginCorporativo.jsx) | Acesso corporativo | 292 linhas | Persiste objeto de usuário em `localStorage`. |
| [frontend/src/pages/Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx) | WebGIS do cidadão | 726 linhas | Componente monolítico: mapa, geolocalização, modal, menu e toast. |
| [frontend/src/pages/MinhasSolicitacoes.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/MinhasSolicitacoes.jsx) | Histórico do cidadão | 159 linhas | Consulta `/api/cidadao/meu-historico`. |
| [frontend/src/pages/Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx) | Painel corporativo + Heatmap | 306 linhas | `leaflet.heat`, KPIs em memória, busca, filtro e alteração de status. |

### 2.2 Arquivos do Protótipo Legado / Desconectado (Raiz)

| Caminho | Papel | Situação |
| :--- | :--- | :--- |
| [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py) | Servidor Flask legado + SQLite | Funcional como protótipo isolado na porta `5000` (colide com `backend/run.py`). |
| [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html) | Frontend vanilla HTML/JS + Leaflet CDN | Usado apenas por `app.py`. |
| [banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db) | Banco SQLite versionado (12 KB) | Contém 1 tabela (`ocorrencias`, 5 colunas) e 1 registro de amostra. |
| [ocorrencias.csv](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/ocorrencias.csv) | Exportação de amostra | 2 linhas (cabeçalho + 1 registro). |
| [export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py) | Exportador CSV legado | Obsoleto e sobreposto por `exportar_dados.py`; lê apenas `banco.db`. |
| [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py) | Exportador CSV + GeoJSON | Lê apenas `banco.db` (não lê PostgreSQL). |

### 2.3 Arquivos Vazios (0 bytes), Obsoletos ou Residuais

Foram identificados **16 arquivos vazios (0 bytes)** e **1 arquivo de saída de erro de CLI**:
- **Dockerfiles vazios:** [backend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/dockerfile), [frontend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/dockerfile).
- **Serviço geoespacial vazio:** [backend/app/services/geo_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/geo_svc.py).
- **Módulo de analytics totalmente vazio:** [data-analytics/automacao_servidor.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/data-analytics/automacao_servidor.py), [data-analytics/export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/data-analytics/export_data.py).
- **Arquivos vazios no Frontend:** [frontend/src/services/api.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/services/api.js), `frontend/src/components/{DataTable.js, FormDialog.js, Map.js}`, `frontend/src/pages/{Home.js, Historico.js}`, `frontend/public/{index.html, manifest.json, service-worker.js}`.
- **Resíduos acidentais de terminal no Frontend:** [frontend/12.0.1](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/12.0.1) (contém `Unknown command: "notice"`), `frontend/create-vite` (0 bytes), `frontend/npx` (0 bytes).
- **Template padrão não atualizado:** [frontend/README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/README.md) (boilerplate padrão do `create-vite`).

---

## 3. Inventário Tecnológico e Análise de Dependências

### 3.1 Frontend (`frontend/package.json` + `package-lock.json`)

| Pacote | Versão (`package.json`) | Tipo | Uso Efetivo |
| :--- | :---: | :---: | :--- |
| `react` / `react-dom` | `^19.2.7` | Produção | Ativo em toda a SPA |
| `react-router-dom` | `^7.18.1` | Produção | Ativo em `App.jsx` e todas as páginas |
| `axios` | `^1.18.1` | Produção | Chamado diretamente nas páginas (sem instância centralizada) |
| `leaflet` | `^1.9.4` | Produção | Ativo em `Mapa.jsx` e `Dashboard.jsx` |
| `react-leaflet` | `^5.0.0` | Produção | Ativo em `Mapa.jsx` e `Dashboard.jsx` |
| `leaflet.heat` | `^0.2.0` | Produção | Ativo em `Dashboard.jsx` (plugin legado sem manutenção recente; atenção à compatibilidade futura) |
| `vite` / `@vitejs/plugin-react` | `^8.1.1` / `^6.0.3` | Dev | Build e dev server com proxy `/api` |
| `eslint` + plugins React | `^9.39.5` | Dev | Configurado em [eslint.config.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/eslint.config.js), sem execução em CI |

### 3.2 Backend ([backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt)) — Divergência Crítica

O arquivo `backend/requirements.txt` (124 linhas) **não reflete o ambiente virtual da aplicação**. Trata-se de um dump de pacotes do Python global do sistema Ubuntu, contendo pacotes de sistema operacional (`aptdaemon==2.0.2`, `ubuntu-pro-client==8001`, `ufw==0.36.2`, `python-apt==3.1.0+ubuntu1`, `PyQt5==5.15.11`, `cupshelpers==1.0`, `GDAL==3.12.2`, `plotly==5.20.0`) que **não são usados pelo projeto**.

| Dependência Importada no Código | Arquivo que Importa | Presente em `requirements.txt`? |
| :--- | :--- | :---: |
| `flask` | `backend/app/__init__.py`, `routes/*`, `app.py` | **NÃO** |
| `flask_sqlalchemy` / `sqlalchemy` | `backend/app/__init__.py`, `run.py`, `routes/auth.py` | **NÃO** |
| `werkzeug` | `backend/run.py`, `routes/auth.py` | **NÃO** |
| `python-dotenv` (`dotenv`) | `backend/app/__init__.py` | **NÃO** |
| `langchain_google_genai` | `backend/app/services/ai_svc.py` | **NÃO** |
| `langchain_core` | `backend/app/services/ai_svc.py` | **NÃO** |
| `psycopg2` | Driver implicitamente usado por `DATABASE_URL` | **SIM** (`psycopg2==2.9.11`) |

**Consequência imediata:** seguir as instruções do [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L91-L94) (`pip install -r requirements.txt`) falhará na instalação de pacotes específicos de Linux/Ubuntu e deixará a aplicação sem Flask, SQLAlchemy e LangChain.

---

## 4. Mapa de Integrações e Dependências Externas

| Integração | Origem no Código | Protocolo / Endpoint | Natureza / Risco |
| :--- | :--- | :--- | :--- |
| **PostgreSQL / PostGIS** | [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py#L16) / [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml#L5) | TCP `5432` via `DATABASE_URL` | Banco relacional principal; extensão PostGIS instalada na imagem, mas inutilizada no ORM. |
| **Google Gemini API (via LangChain)** | [backend/app/services/ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py#L15) | HTTPS via `GOOGLE_API_KEY` | Instancia `gemini-pro` (descontinuado). Falha degrada silenciosamente para fallback fixo. |
| **Gmail SMTP** | [backend/app/services/email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py#L41-L45) | SMTP/STARTTLS `smtp.gmail.com:587` | Síncrono na requisição de registro; usa `EMAIL_USER` e `EMAIL_PASS` (não documentadas no README). |
| **OpenStreetMap Tile Server** | [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L564), [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L179), [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L62) | HTTPS `tile.openstreetmap.org` | Servidor público sujeito a política de uso justo (*Tile Usage Policy*); inadequado para alto volume produtivo. |
| **ipapi.co (Geolocalização por IP)** | [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L108), [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L111) | HTTPS `https://ipapi.co/json/` | Envia IP do cidadão a serviço externo de terceiros sem aviso/consentimento e sem SLA/rate-limit control. |
| **Unpkg CDN (Protótipo)** | [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L8) | HTTPS `unpkg.com/leaflet@1.9.4` | Sem Subresource Integrity (`integrity` hash). |

---

## 5. Matriz Documentação × Implementação × Testes

Estados utilizados: `Confirmada`, `Parcial`, `Não encontrada`, `Não verificada`.

| Funcionalidade | Documentada | Implementada | Testada | Evidência Verificável |
| :--- | :---: | :---: | :---: | :--- |
| Login Cidadão via OTP por e-mail | Confirmada | Parcial | Não encontrada | [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L11-L78): código impresso no stdout (não integrado ao `email_svc.py`); não emite JWT/sessão. |
| Autenticação gov.br (`/portal-govbr`) | Confirmada (como simulada) | Parcial | Não encontrada | [PortalGovBr.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/PortalGovBr.jsx) e [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L127-L170): simulação local sem OAuth2/OIDC; não verifica senha para CPFs já existentes. |
| Login Corporativo e proteção do Painel | Confirmada | Parcial | Não encontrada | Hash Werkzeug em [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L110); proteção apenas no cliente (`localStorage`) em [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L60-L64); API `/api/corporativo/*` aberta. |
| Registro georreferenciado de ocorrências | Confirmada | Parcial | Não encontrada | [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L10-L77): carece de validação de faixa/tipo de coordenadas (existe apenas no protótipo `app.py`). |
| Minha Localização + fallback IP | Confirmada | Confirmada | Não encontrada | [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L103-L148) e [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L110-L161). Execução em runtime: Não verificada. |
| Protocolo único (`REP-...`) | Confirmada | Confirmada | Não encontrada | [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L39-L40). |
| Triagem automática por IA (Gemini/LangChain) | Confirmada | Parcial | Não encontrada | [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py): usa `gemini-pro`, sem validação de schema/enum e sem vincular `secretaria_id`. |
| Acompanhamento "Minhas Solicitações" | Confirmada | Parcial | Não encontrada | [MinhasSolicitacoes.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/MinhasSolicitacoes.jsx) e `/meu-historico` ([cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L99-L133)): funcional, mas vulnerável a IDOR. |
| Painel Corporativo + Heatmap + Filtros | Confirmada | Confirmada | Não encontrada | [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx): KPIs, busca e filtro feitos no cliente; Heatmap com peso fixo `1`. |
| Histórico de alterações de status | Parcial | Não encontrada | Não encontrada | Modelo `HistoricoStatus` definido em [models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L36-L42), porém nunca gravado em [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L28-L50). |
| Uso efetivo de PostGIS / Geoprocessamento | Confirmada | Não encontrada | Não encontrada | Apenas imagem Docker; 0 colunas espaciais, 0 índices GiST, `geo_svc.py` vazio. |
| Exportação CSV e GeoJSON (QGIS) | Confirmada | Parcial | Não encontrada | [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py) exporta somente do SQLite legado (`banco.db`); inexistente para PostgreSQL ou via API. |
| Envio de e-mail de confirmação | Parcial | Parcial | Não encontrada | [email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py): síncrono (apesar de comentário citar assíncrono), fallback em console. |
| Pipeline / Automação `data-analytics/` | Não encontrada | Não encontrada | Não encontrada | Ambos os arquivos na pasta possuem 0 bytes. |
| Suíte de testes automatizados | Parcial (apenas roteiro manual) | Não encontrada | Não encontrada | 0 arquivos de teste no repositório. |

---

## 6. Limitações da Inspeção

- **Sem histórico Git:** não existe pasta `.git`; não foi possível avaliar histórico de commits, autoria, branches ou vazamento histórico de credenciais.
- **Sem execução em runtime:** dependências Python (`venv`) e Node (`node_modules`) não estão instaladas e não há PostgreSQL/PostGIS ativo no ambiente auditado; comportamentos de execução, performance real e integração com API Gemini ficam marcados como **Não verificada**.
- **Arquivos binários/estáticos:** imagens e ícones (`hero.png`, `*.svg`) e a maior parte do lockfile `package-lock.json` não foram inspecionados linha a linha.
