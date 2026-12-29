# 03 — Arquitetura Atual (As-Is)

**Responsável:** Agente 1 — Arquiteto de Soluções (Orquestrador)  
**Escopo:** Mapeamento factual da arquitetura implementada no código-fonte, separando o que está operacionalmente conectado do que é legado ou apenas placeholder.

---

## 1. Diagnóstico Arquitetural Consolidado (As-Is)

O RepareAqui encontra-se no estágio de **protótipo funcional evoluído com arquitetura dual fragmentada**:

1. **Sistema Principal (SPA React + API Flask + PostgreSQL):**
   - O frontend em React/Vite ([frontend/src/](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src)) concentra apresentação, controle de acesso de telas (via `localStorage`), chamadas HTTP diretas com `axios`, filtragem de tabela, cálculo de métricas do painel e renderização de mapa/heatmap (Leaflet).
   - O proxy de desenvolvimento do Vite ([vite.config.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/vite.config.js)) redireciona `/api/*` para `http://127.0.0.1:5000`, mascarando a ausência de configuração de CORS no backend.
   - O backend Flask ([backend/app/](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app)) expõe 3 blueprints (`/api/auth`, `/api/cidadao`, `/api/corporativo`), mas não possui camada de sessão/JWT, camada de validação (schemas), camada de repositório nem controle de acesso server-side.
   - O PostgreSQL roda em container `postgis/postgis:15-3.3` ([docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml)), porém é utilizado exclusivamente como banco tabular simples (`latitude`/`longitude` em `Float`), sem uso da extensão PostGIS.
   - Ao registrar uma ocorrência (`POST /api/cidadao/registrar`), a requisição HTTP bloqueia executando de forma **síncrona** a chamada ao LLM (LangChain + Google Gemini `gemini-pro`), a gravação no PostgreSQL e o envio SMTP (ou simulação em console).

2. **Sistema Legado Paralelo (Flask Vanilla + SQLite + Exportadores):**
   - Na raiz do repositório, [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py) e [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html) compõem uma segunda aplicação completamente independente gravando em [banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db) (SQLite).
   - Os únicos scripts de exportação funcional (CSV e GeoJSON em [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py) e [export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py)) conectam-se **apenas ao SQLite legado**, não tendo nenhuma conexão com o PostgreSQL da aplicação principal.

3. **Camadas Planejadas, mas Inexistentes (0 bytes):**
   - Containerização de app (`backend/dockerfile`, `frontend/dockerfile`), geoprocessamento backend (`geo_svc.py`), camada analítica (`data-analytics/*`) e abstração de componentes/serviços no frontend (`services/api.js`, `components/*`).

---

## 2. Diagrama da Arquitetura Atual (Mermaid)

```mermaid
flowchart TB
    subgraph Client["Navegador do Usuário"]
        SPA["React 19 + Vite SPA (Porta 5173)\nLogin | PortalGovBr | LoginCorporativo\nMapa (Leaflet) | MinhasSolicitacoes | Dashboard (leaflet.heat)"]
        LS[("localStorage\nusuario / usuario_corporativo\n(Sem JWT / Sem Cookie HttpOnly)")]
        SPA <--> LS
    end

    subgraph ExtClient["Serviços Externos (Cliente)"]
        OSM["OpenStreetMap Tile Server\ntile.openstreetmap.org"]
        IPAPI["ipapi.co/json\n(Fallback IP sem consentimento)"]
    end

    SPA -->|"Tiles Mapa"| OSM
    SPA -->|"Fallback Geolocalização"| IPAPI

    subgraph ViteDev["Vite Dev Server Proxy"]
        PROXY["Proxy /api -> 127.0.0.1:5000\n(Sem CORS no Flask)"]
    end

    SPA -->|"/api/*"| PROXY

    subgraph Backend["Backend Principal (Flask - backend/run.py - Porta 5000)"]
        AUTH["Blueprint /api/auth\nOTP | Login Corp | Simulação gov.br\n(Executa ALTER TABLE e Seed)"]
        CID["Blueprint /api/cidadao\nPOST /registrar | GET /ocorrencias\nGET /meu-historico (Sem Auth)"]
        CORP["Blueprint /api/corporativo\nGET /ocorrencias | PUT /status\n(Sem Auth / Sem RBAC)"]
        AISVC["ai_svc.py\nLangChain + gemini-pro\n(Síncrono / Sem Schema)"]
        EMAILSVC["email_svc.py\nSMTP Gmail / Console\n(Síncrono)"]
        GEOSVC["geo_svc.py\n(VAZIO - 0 bytes)"]
        ORM["SQLAlchemy ORM\n5 Modelos (Float lat/lng)"]

        AUTH --> ORM
        CID --> ORM
        CORP --> ORM
        CID -->|"Chamada Síncrona"| AISVC
        CID -->|"Chamada Síncrona"| EMAILSVC
    end

    PROXY --> AUTH
    PROXY --> CID
    PROXY --> CORP

    subgraph ExtBack["Serviços Externos (Backend)"]
        GEMINI["Google Gemini API\n(model: gemini-pro)"]
        SMTP["Gmail SMTP (587)"]
    end

    AISVC -.->|"GOOGLE_API_KEY"| GEMINI
    EMAILSVC -.->|"EMAIL_USER / EMAIL_PASS"| SMTP

    subgraph DockerDB["Docker Compose (Apenas Banco)"]
        PG[("PostgreSQL 15 + PostGIS 3.3\nContainer: repareaqui_db\n(PostGIS NÃO utilizado)")]
    end

    ORM -->|"psycopg2"| PG

    subgraph Legacy["Sistema Legado Desconectado (Raiz)"]
        APPLEG["app.py (Flask - Porta 5000)\n+ templates/index.html"]
        SQLITE[("banco.db (SQLite)\n1 tabela, 1 registro")]
        EXP["exportar_dados.py / export_data.py\nGera CSV e GeoJSON"]
        APPLEG --> SQLITE
        EXP --> SQLITE
    end

    subgraph Analytics["data-analytics/"]
        ANEMPTY["automacao_servidor.py (0 bytes)\nexport_data.py (0 bytes)"]
    end
```

---

## 3. Fluxo Atual de Registro de Ocorrência (Síncrono e Acoplado)

```mermaid
sequenceDiagram
    actor Cidadao as Cidadão (Mapa.jsx)
    participant API as Flask (/api/cidadao/registrar)
    participant DB as PostgreSQL (repareaqui)
    participant AI as ai_svc.py (Gemini Pro)
    participant Mail as email_svc.py (SMTP)

    Cidadao->>API: POST {tipo, descricao, lat, lng, usuario_id} (sem token)
    Note over API: Não valida tipo/faixa de lat/lng nem identidade do usuário
    API->>DB: Busca Usuario por usuario_id (fallback: Usuario.query.first())
    API->>AI: analisar_ocorrencia_agente(tipo, descricao) [BLOQUEANTE]
    AI-->>API: JSON texto livre (ou fallback "Não avaliada" / "Triagem Manual")
    API->>DB: INSERT Ocorrencia (lat/lng Float, urgencia, secretaria_sugerida)
    Note over DB: Não popula HistoricoStatus nem vincula secretaria_id
    API->>Mail: enviar_email_confirmacao(...) [BLOQUEANTE]
    Mail-->>API: True/False (ou print em console)
    API-->>Cidadao: 201 {protocolo, status: "Aberto"}
```

---

## 4. Coerência das Decisões Tecnológicas com o Propósito do Produto

| Decisão Atual | Avaliação de Coerência | Diagnóstico |
| :--- | :---: | :--- |
| **React + Vite + Leaflet** | **Coerente** | Excelente escolha para WebGIS participativo leve e responsivo; precisa apenas de modularização de componentes, camada de serviço HTTP e remoção de estilos inline. |
| **Python + Flask + SQLAlchemy** | **Coerente** | Stack adequada para um monólito modular GovTech/GIS e facilita integração com ecossistema Python de Dados/IA/Geo. Exige estruturação em camadas, migrações (Alembic) e validação (Pydantic/Marshmallow). |
| **PostgreSQL + PostGIS** | **Coerente na intenção, incoerente na execução** | É o padrão de mercado para WebGIS corporativo, mas hoje está subutilizado (apenas imagem Docker sem qualquer coluna geométrica ou índice espacial). |
| **Coexistência de SQLite na raiz** | **Incoerente** | Gera ambiguidade arquitetural, divergência de dados e faz com que a exportação GIS/CSV opere sobre o banco errado. |
| **LangChain + `gemini-pro`** | **Parcialmente incoerente** | Para classificação simples de texto em JSON estruturado, `gemini-pro` está descontinuado e o uso de LangChain aqui adiciona peso sem entregar validação por schema, observabilidade ou avaliação; o SDK estruturado (`google-genai` ou LangChain com `with_structured_output` sobre Gemini Flash atual) é muito mais adequado. |
| **Controle de acesso via `localStorage`** | **Incoerente / Crítico** | Inaceitável para sistema com painel administrativo e dados pessoais (CPF/localização). |
| **Ausência de camada analítica real** | **Incoerente com visão Smart City** | Sem histórico de status, sem vínculo territorial (bairros) e sem pipeline de dados, o sistema não consegue calcular sequer tempo médio de resolução ou indicadores territoriais. |

---

## 5. Mapa de Pontos Únicos de Falha e Gargalos Estruturais

1. **Segurança inexistente na borda de API:** qualquer cliente HTTP que alcance a porta `5000` acessa integralmente os endpoints corporativos e de outros cidadãos.
2. **Acoplamento síncrono com IA e SMTP no endpoint de escrita:** latência ou indisponibilidade do Google Gemini ou do Gmail SMTP degrada diretamente o tempo de resposta de `POST /api/cidadao/registrar`.
3. **Dependência do proxy Vite:** sem CORS configurado no Flask e sem proxy reverso (Nginx/Caddy), o frontend buildado (`vite build`) não se comunica com a API em produção.
4. **Carregamento integral sem paginação:** `GET /api/cidadao/ocorrencias` e `GET /api/corporativo/ocorrencias` executam `Ocorrencia.query.all()` sem paginação nem filtro geográfico (`BBOX`), criando risco de degradação severa de memória/rede conforme a base cresce.
5. **Reprodutibilidade quebrada:** `backend/requirements.txt` inválido e Dockerfiles vazios impedem build/deploy automatizado.
