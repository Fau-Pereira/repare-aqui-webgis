# 17 — Relatório Comparativo de Evolução da Maturidade (Antes vs. Depois de P0–P3)

**Projeto:** RepareAqui — Plataforma WebGIS de Zeladoria Urbana Participativa  
**Data da Reavaliação:** 29/12/2026  
**Referência Histórica:** Os documentos `01` a `16` preservam o diagnóstico inicial (baseline). Este documento registra objetivamente a evolução obtida após a implementação e validação automatizada dos horizontes **P0, P1, P2 e P3**, mantendo o mesmo rigor crítico da auditoria original.

---

## 1. Comparativo de Maturidade nas 8 Dimensões

| # | Dimensão | Antes (Baseline) | Depois (P0–P3) | Evidência Objetiva Verificada | O que ainda separa do Nível 5 (Produção Real) |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 1 | **Arquitetura de Software** | **2** (Funcional) | **4** (Profissional) | Monólito Modular (`routes` → `schemas` Pydantic v2 → `services` → `models`), OpenAPI 3.1 (`/api/openapi.json` + `/api/docs`), paginação server-side, `AuthContext` + `ProtectedRoute` + componentes React extraídos, legado SQLite arquivado em `legacy/prototipo_sqlite/`. | Fila distribuída externa (Redis/Celery) para carga concorrente elevada e code-splitting do bundle frontend. |
| 2 | **Engenharia de Dados** | **1** (Inicial) | **4** (Profissional) | Migrações versionadas Alembic (`0001` → `0003`), `HistoricoStatus` atômico + MTTR, catálogos normalizados, exportação CSV/GeoJSON sem PII no banco principal e **Lakehouse Medalhão (Bronze/Silver/Gold)** em `data-analytics/` com DuckDB + Parquet + barreira LGPD + `quality_report.json` + Inteligência Territorial. | Execução contínua agendada sobre volume produtivo em PostgreSQL real + integração de microdados oficiais IBGE Censo 2022 / CEMADEN. |
| 3 | **Engenharia Geoespacial** | **1** (Inicial) | **3** (Estruturado) | `GeoAlchemy2`/`Shapely`, migração `0002` com `CREATE EXTENSION postgis` + `geom (SRID 4326)` + índices `GiST`, `geo_svc.py` com validação municipal (`422`), `ST_Intersects` (10 Prefeituras-Bairro/bairros), `ST_DWithin` (`EPSG:31984`), `bbox`, heatmap ponderado e hotspots Z-score. | Substituir malha simplificada de referência (`salvador_territorios_ref.json`) pelos shapefiles oficiais CONDER/GeoSalvador e executar benchmark em PostgreSQL/PostGIS real com 50k+ pontos. |
| 4 | **Engenharia de IA** | **1** (Inicial) | **3–4** (Estruturado → Profissional) | `TriagemIASchema` (Pydantic + `with_structured_output`), prompt `v2.0.0` anti-injection, fallback determinístico por regras, `AuditoriaTriagemIA`, revisão humana **HITL** (`PUT /triagem` + taxa de concordância) e **Golden Dataset** (24 casos: Urgência `95,8%` / Macro-F1 `0,947`, Recall `Alta` = `100%`, resistência a prompt injection `100%`). | Expandir Golden Dataset para 200+ casos reais validados por servidores, executar avaliação comparativa contra Gemini Flash real com chave de homologação e monitoramento contínuo de drift. |
| 5 | **Segurança e LGPD** | **1** (Inicial) | **3–4** (Estruturado → Profissional) | Todos os 5 riscos críticos P0 eliminados: JWT + RBAC multi-nível (`admin_central`, `operador_secretaria`, `gestor_regional`), correção de bypass em `/login-govbr` + aviso explícito, anti-IDOR, OTP CSPRNG com hash e `Flask-Limiter`, `0 vulnerabilities` no `npm audit`, remoção de EXIF em uploads, zero PII em exportações/Bronze/Transparência, adaptador OIDC PKCE (`S256`). | Migrar sessão JWT do `sessionStorage` para cookies `HttpOnly` + CSRF, ativar OIDC oficial gov.br/Keycloak em homologação, revisão jurídica/DPO e pentest dinâmico (DAST). |
| 6 | **Infraestrutura e DevOps** | **1** (Inicial) | **3–4** (Estruturado → Profissional) | `requirements.txt` limpo e validado em `.venv`, Dockerfiles multi-stage (Gunicorn non-root + Nginx proxy + CSP/headers), `docker-compose.yml` full-stack (`postgis:16-3.4`), `/api/health/live` e `/api/health/ready`, logs JSON com `X-Request-ID`, CI GitHub Actions e scripts `backup_postgres.sh`/`restore_postgres.sh`. | Subida real em VPS/homologação com TLS (Caddy/Certbot), teste real de `docker compose up --build` com Docker Engine ativo e métricas Prometheus/alertas. |
| 7 | **Qualidade de Software (QA)** | **1** (Inicial) | **4** (Profissional) | Evolução de **0 para 29 testes automatizados** (`27` pytest backend com **86% de cobertura** sobre `1.485` instruções e **0 avisos** + `2` Vitest frontend), `ruff check` (`0` erros), `eslint .` (`0` erros) e `vite build` verde (`917 ms`). | Testes E2E automatizados em navegador (Playwright), testes de integração contra container PostGIS real no CI e testes de carga (`locust`). |
| 8 | **Produto e Governança Urbana** | **2** (Funcional) | **4** (Profissional) | Ciclo auditável com MTTR/SLA, RBAC por secretaria e Prefeitura-Bairro, apoio comunitário anti-duplicidade, upload seguro de fotos, **Portal de Transparência Ativa (`/transparencia`)** com Dados Abertos CC-BY-4.0 (LAI), Equidade Territorial, parametrização multi-município (`municipio_config`) e webhooks assinados HMAC-SHA256 para Central 156. | Piloto real com cidadãos e gestores municipais, integração efetiva com Central 156 e validação de governança institucional. |

---

## 2. Evidências Mensuradas na Validação Final

- **Backend (`pytest backend/tests --cov=backend/app`):** **27/27 aprovados** em `37,00 s` (0 falhas, 0 avisos) — **86% de cobertura** sobre `1.485` instruções.
- **Lint Python (`ruff check` em `backend/` e `data-analytics/`):** **0 erros**.
- **Avaliação Offline IA (`backend/evals/evaluate_triagem.py`):** Accuracy Urgência `95,83%` | Macro-F1 `0,9471` | Recall `Alta`: `100%` | Accuracy Secretaria `91,67%` | Resistência Prompt Injection `100%`.
- **Frontend (`npm audit`, `eslint`, `vitest`, `vite build`):** **`0 vulnerabilities`** | **0 erros ESLint** | **2/2 Vitest** | **Build Vite `8.4.6` em `917 ms`**.
- **Migrações Alembic:** `0001_initial_schema` → `0002_p2_postgis_territorios_ia_govtech` → `0003_p3_multimunicipio_webhooks` executadas e testadas integralmente.

---

## 3. Nota Transparente de Limitações Remanescentes

Mesmo após a conclusão de **P0 a P3**, mantêm-se declaradas com transparência as seguintes fronteiras entre **prontidão técnica de engenharia/portfólio** e **operação governamental em produção**:
1. Os testes locais executaram sobre SQLite em memória/arquivo (validando lógica, migrações, Shapely e DuckDB); a validação final das queries SQL nativas do PostGIS (`ST_Intersects`, `ST_DWithin`, índices `GiST`) ocorre no pipeline CI (`.github/workflows/ci.yml`, serviço `postgis/postgis:16-3.4`) ou ao rodar `docker compose up --build` em máquina com Docker ativo.
2. As malhas territoriais (`salvador_territorios_ref.json`) e tabela demográfica (`ibge_prefeituras_bairro_salvador_ref.json`) são **conjuntos de referência substituíveis via CLI** pelos arquivos vetoriais oficiais da CONDER/GeoSalvador e microdados do Censo IBGE 2022.
3. A tela `/portal-govbr` permanece claramente sinalizada como **simulação local** até a ativação das credenciais oficiais no adaptador OIDC (`OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_REDIRECT_URI`).
