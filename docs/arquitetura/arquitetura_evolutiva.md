# Arquitetura Evolutiva — RepareAqui WebGIS

Este documento descreve a arquitetura em quatro camadas do **RepareAqui**, projetada para evoluir de um protótipo participativo para uma plataforma **Smart Cities / GovTech** com **Engenharia de Dados (Lakehouse Medalhão)**, **Geoprocessamento (PostGIS/SIG)** e **AI Engineering com supervisão humana (HITL)**.

---

## 1. Visão Geral em Quatro Camadas

1. **Camada Operacional (OLTP + WebGIS):**
   - **Edge / Proxy Reverso:** [Nginx](../../frontend/nginx.conf) servindo o bundle React/Vite com cabeçalhos de segurança (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`) e proxy `/api/*` para o backend.
   - **Frontend SPA:** React 19 + Vite + Leaflet/React-Leaflet modularizado em [`AuthContext`](../../frontend/src/context/AuthContext.jsx), [`ProtectedRoute`](../../frontend/src/components/ProtectedRoute.jsx), cliente centralizado [`services/api.js`](../../frontend/src/services/api.js) e páginas dedicadas (incluindo [`/transparencia`](../../frontend/src/pages/Transparencia.jsx)).
   - **Backend (Monólito Modular):** Python 3.12 + Flask + Gunicorn ([`backend/wsgi.py`](../../backend/wsgi.py)) organizado em rotas, schemas **Pydantic v2** ([`schemas.py`](../../backend/app/schemas.py)), serviços de domínio ([`ocorrencia_svc.py`](../../backend/app/services/ocorrencia_svc.py), [`geo_svc.py`](../../backend/app/services/geo_svc.py), [`ai_svc.py`](../../backend/app/services/ai_svc.py), [`export_svc.py`](../../backend/app/services/export_svc.py), [`upload_svc.py`](../../backend/app/services/upload_svc.py)) e documentação **OpenAPI 3.1** (`/api/openapi.json` e `/api/docs`).
   - **Banco Operacional:** PostgreSQL 16 + PostGIS 3.4 gerido por migrações versionadas **Alembic** ([`backend/migrations/versions/`](../../backend/migrations/versions)), com colunas `geom` (`SRID 4326`), índices espaciais `GiST`, trilha atômica `historico_status` e parametrização multi-município (`municipio_config`).

2. **Camada de Segurança, Governança e Interoperabilidade:**
   - Autenticação **JWT** + **RBAC multi-nível** (`cidadao`, `operador_secretaria`, `gestor_regional`, `admin_central`).
   - Adaptador **OAuth 2.0 / OIDC com PKCE (`S256`)** ([`oidc_svc.py`](../../backend/app/services/oidc_svc.py)) pronto para Keycloak (homologação) e Login Único gov.br (produção).
   - Assinatura **HMAC-SHA256** para webhooks ([`webhook_svc.py`](../../backend/app/services/webhook_svc.py)) voltados à integração com Central 156 e sistemas de Ordem de Serviço.
   - Conformidade **LGPD** e **LAI**: remoção de metadados EXIF em fotos, barreira estrita contra PII em exportações/camada analítica e Portal de Transparência Ativa com licença `CC-BY-4.0`.

3. **Camada de Inteligência Artificial (AI Engineering):**
   - Triagem estruturada ([`ai_svc.py`](../../backend/app/services/ai_svc.py)) via **Pydantic (`TriagemIASchema`)** + `with_structured_output` sobre Gemini Flash configurável (`LLM_MODEL`), separação defensiva `SystemMessage`/`HumanMessage` contra *prompt injection* e **fallback determinístico por regras de domínio**.
   - Telemetria persistida em `auditoria_triagem_ia`, revisão humana **Human-in-the-Loop (HITL)** (`PUT /api/corporativo/ocorrencias/{id}/triagem`) e avaliação offline com **Golden Dataset** ([`evaluate_triagem.py`](../../backend/evals/evaluate_triagem.py)).

4. **Camada Analítica (Lakehouse Medalhão Open-Source):**
   - **Bronze ([`medallion_pipeline.py`](../../data-analytics/medallion_pipeline.py)):** extração incremental por `atualizado_em` (watermark) em Parquet **sem nenhum dado pessoal (PII)**.
   - **Silver:** deduplicação, validação espacial/domínio, cálculo de MTTR e relatório automático de qualidade (`quality_report.json`) via **DuckDB**.
   - **Gold ([`inteligencia_territorial.py`](../../data-analytics/inteligencia_territorial.py)):** Data Marts dimensionais em Parquet (`fato_ocorrencias`, `agg_indicadores_territoriais`, `agg_qualidade_ia`, `agg_recorrencia_espacial`, `agg_equidade_territorial`, `agg_hotspots_estatisticos`) prontos para **Power BI, Metabase, Superset e QGIS**.

---

## 2. Diagrama da Arquitetura (Mermaid)

```mermaid
flowchart TB
    subgraph Users["Usuários e Consumidores"]
        CID["Cidadão (Web / Mobile)"]
        GEST["Gestor Municipal (Secretarias / Prefeituras-Bairro)"]
        PUBLICO["Sociedade Civil / BI / QGIS"]
    end

    subgraph Edge["Borda e Segurança"]
        NGINX["Nginx (Reverse Proxy + Security Headers / CSP)\nReact 19 + Vite SPA | Proxy /api"]
    end

    CID --> NGINX
    GEST --> NGINX
    PUBLICO --> NGINX

    subgraph Ops["Camada Operacional (Monólito Modular)"]
        API["Flask + Gunicorn (WSGI)\nJWT + RBAC + Rate Limit + OpenAPI 3.1\nauth | cidadao | corporativo | transparencia | geo | ai"]
        PG[("PostgreSQL 16 + PostGIS 3.4\nAlembic 0001-0003 | Geometry(4326) + GiST\nhistorico_status | unidades_territoriais | auditoria_ia")]
        API --> PG
    end

    NGINX -->|"/api/*"| API

    subgraph Ext["Integrações Externas Controladas"]
        OIDC["Provedor OIDC PKCE\n(Keycloak / gov.br)"]
        GEMINI["Google Gemini Flash\n(Structured Output + Fallback Regras)"]
        HOOK["Central 156 / OS\n(Webhooks HMAC-SHA256)"]
    end

    API <--> OIDC
    API --> GEMINI
    API -.-> HOOK

    subgraph Lakehouse["Camada Analítica — Medalhão Open-Source (DuckDB + Parquet)"]
        BRONZE[("Bronze\nParquet Incremental\n(Barreira LGPD: Zero PII)")]
        SILVER[("Silver (DuckDB)\nLimpeza, MTTR e\nquality_report.json")]
        GOLD[("Gold (Data Marts)\nIndicadores Territoriais,\nEquidade, Hotspots Z-Score, IA")]
        PG -->|"Extração Incremental"| BRONZE
        BRONZE --> SILVER
        SILVER --> GOLD
    end

    GOLD --> PUBLICO
```

---

## 3. Diretrizes de Proporcionalidade Tecnológica

| Decisão | Estratégia Adotada | Racional |
| :--- | :--- | :--- |
| **Estilo de Backend** | Monólito Modular (Flask + Gunicorn) | Máxima clareza de domínio e testabilidade sem o custo operacional prematuro de microsserviços. |
| **Persistência** | PostgreSQL + PostGIS (fonte única) | Elimina divergência com o protótipo SQLite legado (arquivado em `legacy/prototipo_sqlite/`). |
| **Camada Analítica** | DuckDB + Parquet (Medalhão open-source) | Reprodutível localmente e em CI com custo zero; portável futuramente para Lakehouse gerenciado (ex.: Microsoft Fabric / Databricks) se houver escala multimilionária multi-fonte. |
| **Orquestração** | Docker Compose + GitHub Actions CI | Suficiente para homologação e produção municipal controlada sem complexidade de Kubernetes. |
