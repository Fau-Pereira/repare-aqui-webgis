# 13 — Arquitetura-Alvo Evolutiva (To-Be)

**Responsável:** Agente 1 — Arquiteto de Soluções (em alinhamento com Agentes 2 a 9)  
**Princípio Orientador:** **Evolução pragmática sem reescrita desnecessária.** Manter o núcleo tecnológico coerente (React/Leaflet + Python/Flask em Monólito Modular + PostgreSQL/PostGIS), eliminando vulnerabilidades críticas e construindo progressivamente as camadas de Engenharia de Dados, Geotecnologias e IA estruturada.

---

## 1. Visão em Quatro Camadas

### 1.1 Camada Operacional (OLTP + WebGIS)
- **Edge / Reverse Proxy:** Nginx (ou Caddy) servindo o bundle estático do React (`vite build`), terminação TLS/HTTPS, headers de segurança HTTP e roteamento `/api/*` para o backend (eliminando dependência do proxy de desenvolvimento do Vite).
- **Frontend SPA (React 19 + Vite + Leaflet):**
  - Modularizado (`services/api.js`, `context/AuthContext`, `components/*`, CSS Modules/Tailwind).
  - Mapa com carregamento por `bbox`, clusterização (`leaflet.markercluster`), camada pública anonimizada + camada "Meus registros" + filtro territorial no Painel Corporativo.
- **Backend (Monólito Modular em Python/Flask + Gunicorn):**
  - Fronteiras internas claras: `auth`, `ocorrencias`, `geo`, `triagem_ia`, `notificacoes`, `exportacao`.
  - Validação declarativa e contrato OpenAPI 3.1 (Pydantic v2 / `flask-smorest` ou `APIFlask`).
  - Autenticação JWT (`HttpOnly` cookie ou Bearer curto + Refresh) + RBAC por perfil/secretaria/regional; OIDC pronto para Keycloak (homologação) e gov.br (produção).
  - Rate limiting (`Flask-Limiter`), logs JSON estruturados e health checks (`/api/health/live`, `/api/health/ready`).
- **Banco Operacional (PostgreSQL 16 + PostGIS 3.4):**
  - Fonte única de verdade (SQLite legado descontinuado).
  - Migrações versionadas via **Alembic**.
  - Geometrias reais `Geometry(POINT, 4326)` + índice `GiST`, tabela `unidades_territoriais` (bairros e Prefeituras-Bairro de Salvador), `historico_status` populado atomicamente e `secretarias` normalizadas.

### 1.2 Camada de Integração, Assincronismo e Engenharia de Dados
- **Fila Leve / Worker (P2):** Redis + RQ/Celery (ou tabela *Outbox* em PostgreSQL na transição P1→P2) para desacoplar chamadas de IA, envio de e-mails e enriquecimento de endereço do ciclo síncrono de `POST /api/cidadao/registrar`.
- **Ingestão de Dados Públicos (ETL/ELT Python):** Scripts idempotentes em `data-analytics/` (antes vazia) ingerindo malhas oficiais (IBGE / GeoSalvador / CONDER), dados socioeconômicos censitários e dados climáticos (INMET/CEMADEN).
- **Extração Incremental + Validação de Qualidade:** Carga incremental do OLTP por `atualizado_em` (watermark), **excluindo rigorosamente PII (CPF/e-mail/nome)** antes de entrar na camada analítica, com testes de qualidade (`dbt test` ou Pandera/Great Expectations leve).
- **Orquestração:** Cron/GitHub Actions/systemd timer na fase P2; **Prefect** ou **Dagster** somente quando houver múltiplos pipelines encadeados com dependências complexas (P3).

### 1.3 Camada Analítica (Arquitetura Medalhão Open-Source)
- **Bronze (Raw):** Snapshots incrementais anonimizados do PostgreSQL + arquivos brutos de fontes públicas em **Parquet** (armazenados em storage local/MinIO/S3, particionados por data) ou schema `bronze`.
- **Silver (Curated & Geo-Enriched):** Transformações SQL/Python com **dbt + DuckDB** (ou schemas `silver`/`gold` no próprio PostgreSQL/PostGIS enquanto o volume for < 10 milhões de registros), garantindo geometrias válidas (`ST_IsValid`), projeção métrica `EPSG:31984` (SIRGAS 2000 / UTM 24S), deduplicação espacial e cálculo de durações de etapa (`tempo_triagem`, `MTTR`).
- **Gold (Data Marts & Inteligência Territorial):** Modelo dimensional (*Star Schema*): `fato_ocorrencias`, `fato_transicoes_status`, `dim_territorio` (bairro, Prefeitura-Bairro, setor IBGE), `dim_tempo`, `dim_categoria`, `dim_secretaria`, `agg_hotspots_h3`, `agg_sla_territorial` e `agg_qualidade_ia`.
- **Consumo Analítico e Transparência:** **Metabase** ou **Apache Superset** (open-source) / **Power BI** (consumindo Gold via Parquet/DuckDB/Postgres), **QGIS** (via GeoJSON / PostGIS read-only) e endpoint `/api/transparencia` público.

### 1.4 Camada de Inteligência (AI Engineering com Supervisão Humana)
- **Classificador Estruturado:** Gemini Flash parametrizado (`LLM_MODEL`) com *Structured Output* (Pydantic: `urgencia`, `secretaria`, `confianca`, `justificativa_curta`), `SystemMessage` separado de `HumanMessage` (defesa contra prompt injection) e `temperature=0.0`.
- **Fallback Determinístico:** Motor de regras por categoria + palavras-chave críticas (ex.: "fio caído", "risco de desabamento", "semáforo apagado") acionado automaticamente em indisponibilidade ou baixa confiança.
- **Auditoria e Human-in-the-Loop (HITL):** Tabela `auditoria_triagem_ia` (versão de prompt, modelo, latência, tokens, custo estimado, fallback) + revisão humana no Painel Corporativo (gestor aprova/corrige `secretaria_id` e `urgencia_final`), retroalimentando o *Golden Dataset* e o cálculo contínuo de Precision/Recall/F1.
- **Evolução P3 (Opcional/Justificada):** Análise multimodal de fotos da ocorrência e RAG sobre manuais oficiais de competência das secretarias de Salvador.

---

## 2. Diagrama da Arquitetura-Alvo (Mermaid)

```mermaid
flowchart TB
    subgraph Users["Usuários e Consumidores"]
        CID["Cidadão (Browser / Mobile)"]
        GEST["Gestor Municipal (Secretarias / Prefeituras-Bairro)"]
        ANALISTA["Analista GIS / BI (QGIS / Metabase / Power BI)"]
    end

    subgraph Edge["Borda e Segurança"]
        NGINX["Nginx / Caddy (TLS HTTPS + Security Headers)\nServe React SPA + Reverse Proxy /api"]
    end

    CID --> NGINX
    GEST --> NGINX

    subgraph Ops["Camada Operacional (Monólito Modular - Docker Compose)"]
        API["Flask + Gunicorn (Monólito Modular)\nJWT + RBAC + Rate Limit + OpenAPI\nModulos: auth | ocorrencias | geo | triagem_ia | export"]
        QUEUE[("Redis / Fila Assíncrona")]
        WORKER["Worker Assíncrono\nTriagem IA | E-mail | Geocodificação"]
        PG[("PostgreSQL 16 + PostGIS 3.4\nAlembic | Geometry(4326) + GiST\nTabelas: ocorrencias, historico_status,\nsecretarias, unidades_territoriais, auditoria_ia")]

        API --> PG
        API --> QUEUE
        QUEUE --> WORKER
        WORKER --> PG
    end

    NGINX -->|"/api/*"| API

    subgraph Ext["Serviços Externos Controlados"]
        OIDC["OIDC Identity Provider\n(Keycloak Homolog / gov.br Prod)"]
        GEMINI["Google Gemini Flash\n(Structured Output + Timeout + Fallback)"]
        SMTP["Provedor E-mail Transacional"]
        TILES["Tile Server / Basemap Configurável"]
    end

    API <-->|"OAuth2 / OIDC"| OIDC
    WORKER -->|"Pydantic Schema"| GEMINI
    WORKER --> SMTP
    NGINX -.-> TILES

    subgraph DataEng["Camada de Engenharia e Dados (ELT Incremental - Sem PII)"]
        EXTJOB["Pipeline Python (Incremental por atualizado_em)\n+ Ingestão Fontes Públicas (IBGE / GeoSalvador / INMET)"]
        BRONZE[("Bronze\nParquet Raw Imutável\n(Sem CPF / Sem E-mail)")]
        SILVER[("Silver (dbt + DuckDB / PostGIS)\nLimpeza, ST_IsValid, EPSG:31984,\nSpatial Join Bairros, MTTR")]
        GOLD[("Gold (Star Schema + H3)\nfato_ocorrencias, dim_territorio,\nSLA, Hotspots, Métricas IA")]

        PG -->|"Leitura Incremental Anonimizada"| EXTJOB
        EXTJOB --> BRONZE
        BRONZE --> SILVER
        SILVER --> GOLD
    end

    subgraph Obs["Observabilidade e Governança"]
        LOGS["Logs JSON Estruturados + /api/health"]
        BKP["Backup Automatizado (pg_dump -> Object Storage)"]
        EVAL["Avaliação Offline IA (Golden Dataset: Precision/Recall/F1)"]
    end

    API --> LOGS
    PG --> BKP
    GOLD --> ANALISTA
    GOLD -.->|"Indicadores Públicos"| API
    EVAL -.->|"Gate de Qualidade de Prompt"| WORKER
```

---

## 3. Matriz de Decisão Evolutiva: O que Manter, Refatorar, Substituir, Adicionar e Adiar

| Ação | Componentes / Tecnologias | Justificativa Técnica |
| :--- | :--- | :--- |
| **Manter** | React 19 + Vite, Leaflet/React-Leaflet, Python 3 + Flask + SQLAlchemy, PostgreSQL + PostGIS, Docker Compose | Stack coerente, produtiva, amplamente adotada em GIS/Dados/IA e com baixo custo operacional. |
| **Refatorar** | Rotas Flask → Monólito Modular em camadas; `Mapa.jsx`/`Dashboard.jsx`/`Login*.jsx` → componentes reutilizáveis + `services/api.js` + `AuthContext`; `models.py` → PostGIS + `HistoricoStatus` + `Secretaria`; `ai_svc.py` → saída estruturada + fallback de regras + auditoria | Aproveita o trabalho funcional existente corrigindo acoplamento, qualidade e segurança sem reescrita total. |
| **Substituir** | `banco.db` + `app.py` + `exportar_dados.py` (SQLite) → PostgreSQL/PostGIS + exportador unificado; `localStorage` auth → JWT/OIDC + RBAC server-side; `gemini-pro` → Gemini Flash configurável; `backend/requirements.txt` → manifesto limpo; `app.run(debug=True)` → Gunicorn + Nginx | Elimina duplicidade, vulnerabilidades críticas e quebra de reprodutibilidade. |
| **Adicionar** | Alembic (`Flask-Migrate`), `GeoAlchemy2`, Pydantic v2, `Flask-JWT-Extended`, `Flask-CORS`, `Flask-Limiter`, `pytest` + Vitest, GitHub Actions CI, Dockerfiles multi-stage, camada `unidades_territoriais` (Salvador), pipeline Medalhão (DuckDB/Parquet/dbt) + avaliação de IA | Entrega confiabilidade, Engenharia de Dados, GIS real, AI Engineering e governança GovTech. |
| **O que PODE ESPERAR (Adiar para P3 ou demanda real)** | Microsserviços; Kubernetes; Microsoft Fabric / Databricks / Snowflake; Kafka / Debezium CDC; Feature Store; App mobile nativo (iOS/Android); RAG complexo | Prematuros para o estágio e volume atual; adicionam custo e complexidade sem retorno mensurável antes de consolidar P0–P2. |
