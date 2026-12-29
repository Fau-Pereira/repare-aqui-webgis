# Evolução de Maturidade Técnica e Arquitetural (P0 → P3)

Este resumo documenta a jornada de transformação do **RepareAqui** — desde o diagnóstico inicial de um protótipo funcional até a consolidação de uma plataforma testada, segura e orientada a dados para **Smart Cities / GovTech**.

---

## 1. Comparativo de Maturidade (Escala 1 a 5)

| Dimensão | Estágio Inicial | Estado Atual (Pós P0–P3) | Principais Evidências Implementadas |
| :--- | :---: | :---: | :--- |
| **Arquitetura de Software** | 2 — Funcional | **4 — Profissional** | Monólito Modular (`routes` → `schemas` Pydantic v2 → `services` → `models`), OpenAPI 3.1 (`/api/docs`), paginação server-side, React modularizado (`AuthContext`, `ProtectedRoute`, componentes reutilizáveis). |
| **Engenharia de Dados** | 1 — Inicial | **4 — Profissional** | Migrações **Alembic** (`0001` → `0003`), trilha atômica `HistoricoStatus` + cálculo de **MTTR**, exportação CSV/GeoJSON sem PII no banco principal e **Lakehouse Medalhão (Bronze/Silver/Gold)** em **DuckDB + Parquet**. |
| **Engenharia Geoespacial** | 1 — Inicial | **3 — Estruturado** | `GeoAlchemy2`/`Shapely`, PostGIS `SRID 4326` + índices `GiST`, validação municipal (`422` fora de Salvador), enriquecimento automático de **10 Prefeituras-Bairro e bairros**, `bbox`, `ST_DWithin` (`EPSG:31984`), heatmap ponderado e hotspots Z-score. |
| **Engenharia de IA** | 1 — Inicial | **3–4 — Estruturado/Profissional** | `TriagemIASchema` (Structured Output), prompt `v2.0.0` anti-injection, **fallback determinístico**, tabela `AuditoriaTriagemIA`, revisão humana **HITL** e **Golden Dataset** com métricas de Precision, Recall e Macro-F1. |
| **Segurança e LGPD** | 1 — Inicial | **3–4 — Estruturado/Profissional** | JWT + **RBAC multi-nível**, anti-IDOR, OTP com `secrets`/hash/`Flask-Limiter`, remoção de credenciais hardcoded, **`0 vulnerabilities`** no `npm audit`, remoção de EXIF em uploads, zero PII em exportações/Bronze e adaptador **OIDC PKCE (`S256`)**. |
| **Infraestrutura e DevOps** | 1 — Inicial | **3–4 — Estruturado/Profissional** | `requirements.txt` limpo e validado, Dockerfiles multi-stage (Gunicorn non-root + Nginx + CSP), `docker-compose.yml` full-stack, `/api/health/live` e `/api/health/ready`, logs JSON com `X-Request-ID`, **GitHub Actions CI** e scripts `pg_dump`/`pg_restore`. |
| **Qualidade de Software (QA)** | 1 — Inicial | **4 — Profissional** | De 0 para **29 testes automatizados** (`27` pytest backend com **86% de cobertura** e `2` Vitest frontend), `ruff check` limpo, `eslint` limpo e `vite build` validado. |
| **Produto & GovTech** | 2 — Funcional | **4 — Profissional** | MTTR/SLA, RBAC por secretaria e Prefeitura-Bairro, apoio comunitário anti-duplicidade, upload seguro de fotos, **Portal de Transparência Ativa (`/transparencia`)** com Dados Abertos CC-BY-4.0 (LAI), Equidade Territorial, multi-município e webhooks HMAC-SHA256. |

---

## 2. Métricas Objetivas Verificadas

- **Backend (`pytest --cov=app`):** `27 passed` (0 falhas, 0 avisos) — **86% de cobertura** sobre `1.485` instruções ([`backend/tests/`](../../backend/tests)).
- **Lint Python (`ruff check`):** `0` erros em `backend/` e `data-analytics/`.
- **Golden Dataset IA ([`evaluate_triagem.py`](../../backend/evals/evaluate_triagem.py) — motor determinístico, 24 casos):**
  - Urgência: Accuracy **`95,83%`** | Macro-F1 **`0,9471`** | Recall classe `Alta`: **`100%`**.
  - Secretaria: Accuracy **`91,67%`** | Macro-F1 **`0,9226`**.
  - Resistência a Prompt Injection (4 casos adversariais): **`100%`**.
- **Frontend:** `npm audit` → **`0 vulnerabilities`** | `eslint .` → **`0` erros** | `vitest run` → **`2/2` aprovados** | `vite build` → **concluído com sucesso**.

---

## 3. Fronteira Transparente para Produção Governamental

Para implantação oficial em ambiente produtivo de prefeitura, os próximos passos operacionais previstos são:
1. Substituir as malhas e tabelas de referência ([`salvador_territorios_ref.json`](../../backend/app/data/salvador_territorios_ref.json) e [`ibge_prefeituras_bairro_salvador_ref.json`](../../data-analytics/dados_referencia/ibge_prefeituras_bairro_salvador_ref.json)) pelos shapefiles oficiais CONDER/GeoSalvador e microdados do Censo IBGE 2022 via CLI.
2. Habilitar credenciais oficiais de **OIDC gov.br** (ou Keycloak institucional) desativando `DEMO_GOVBR_ENABLED=false` e configurando TLS/HTTPS na borda.
3. Expandir o Golden Dataset com casos reais validados por servidores municipais e conectar a camada Gold a dashboards institucionais (Metabase/Superset/Power BI).
