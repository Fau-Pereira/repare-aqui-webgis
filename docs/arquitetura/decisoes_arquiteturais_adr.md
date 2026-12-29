# Registro de Decisões Arquiteturais (ADRs)

Este documento consolida as principais decisões arquiteturais adotadas na evolução do **RepareAqui**.

---

## ADR-001 — Monólito Modular em Flask em vez de Microsserviços
- **Status:** Aceita e Implementada
- **Contexto:** O domínio atual possui entidades fortemente relacionadas (usuários, ocorrências, histórico, territórios, triagem) e operação enxuta.
- **Decisão:** Estruturar o backend em um **Monólito Modular** com separação clara entre rotas HTTP, schemas Pydantic v2, serviços de domínio e modelos ORM, servido por **Gunicorn**.
- **Consequências:** Deploy simples em container único, alta coesão, testes rápidos (`pytest`) e fronteiras internas prontas para eventual extração futura de módulos sob demanda real.

---

## ADR-002 — PostgreSQL + PostGIS como Fonte Única e Migrações com Alembic
- **Status:** Aceita e Implementada
- **Contexto:** O protótipo inicial coexistia com SQLite (`banco.db`), causando divergência entre a aplicação principal e os scripts de exportação SIG.
- **Decisão:** Adotar **PostgreSQL 16 + PostGIS 3.4** como única fonte de verdade operacional, versionar toda evolução de schema com **Alembic** (`0001` → `0003`) e arquivar o protótipo SQLite em [`legacy/prototipo_sqlite/`](../../legacy/prototipo_sqlite/README.md).
- **Consequências:** Fim do split-brain de dados, reprodutibilidade de banco em CI/Docker e exportação CSV/GeoJSON diretamente da base operacional.

---

## ADR-003 — Referenciais Espaciais `EPSG:4326` (Armazenamento) e `EPSG:31984` (Cálculos Métricos)
- **Status:** Aceita e Implementada
- **Contexto:** Coordenadas geográficas em graus não permitem cálculos diretos de distância em metros sem projeção adequada.
- **Decisão:** Armazenar geometrias em **`SRID 4326` (WGS84)** com índice `GiST` para interoperabilidade nativa com Leaflet e GeoJSON (RFC 7946), aplicando transformação **`EPSG:31984` (SIRGAS 2000 / UTM Zone 24S — oficial IBGE para Salvador-BA)** nas consultas de proximidade (`ST_DWithin`).
- **Consequências:** Interoperabilidade imediata com WebGIS/QGIS e precisão métrica correta na detecção de duplicidades e análises espaciais.

---

## ADR-004 — Segurança por JWT + RBAC Multi-Nível e Separação entre Demo e OIDC Oficial
- **Status:** Aceita e Implementada
- **Contexto:** O painel administrativo e as rotas de histórico exigiam proteção server-side rigorosa, além de aderência à LGPD e clareza sobre a simulação gov.br.
- **Decisão:**
  1. Implementar **JWT** (`Flask-JWT-Extended`) com decoradores **RBAC** (`admin_central`, `operador_secretaria`, `gestor_regional`, `corporativo`, `cidadao`), validação anti-IDOR, OTP CSPRNG em hash + `Flask-Limiter`.
  2. Sinalizar explicitamente o modo demonstração local (`DEMO_GOVBR_ENABLED`) e disponibilizar adaptador **OAuth 2.0 / OIDC com PKCE (`S256`)** ([`oidc_svc.py`](../../backend/app/services/oidc_svc.py)) para Keycloak/gov.br oficial.
- **Consequências:** Bloqueio de acesso administrativo indevido, isolamento por secretaria/regional e caminho direto para federação de identidade oficial.

---

## ADR-005 — AI Engineering Estruturada com Fallback Determinístico e Human-in-the-Loop (HITL)
- **Status:** Aceita e Implementada
- **Contexto:** Chamadas livres a LLMs estão sujeitas a latência, indisponibilidade, *prompt injection* e variações de formato.
- **Decisão:** Adotar saída estruturada via **Pydantic (`TriagemIASchema`)** sobre Gemini Flash configurável (`LLM_MODEL`), prompt versionado (`v2.0.0`), **fallback determinístico por regras de domínio**, auditoria persistida (`auditoria_triagem_ia`), revisão humana no painel (`PUT /triagem`) e avaliação offline via **Golden Dataset** ([`evaluate_triagem.py`](../../backend/evals/evaluate_triagem.py)).
- **Consequências:** Sistema 100% operacional mesmo sem chave de API externa, rastreabilidade completa das decisões da IA e medição objetiva de Precision, Recall e Macro-F1.

---

## ADR-006 — Lakehouse Medalhão Open-Source (DuckDB + Parquet) Antes de Plataformas Cloud Pagas
- **Status:** Aceita e Implementada
- **Contexto:** A plataforma necessita separar cargas OLTP e OLAP e gerar indicadores territoriais e de equidade sem incorrer em custos fixos prematuros.
- **Decisão:** Implementar arquitetura **Medalhão (Bronze / Silver / Gold)** em [`data-analytics/`](../../data-analytics/medallion_pipeline.py) usando **Python + DuckDB + Parquet**, com barreira rígida contra PII (LGPD) e testes automatizados de qualidade.
- **Consequências:** Custo operacional próximo de zero, 100% validável em CI e arquitetura portável caso o volume futuro justifique migração para Lakehouse gerenciado (ex.: Microsoft Fabric ou Databricks).

---

## ADR-007 — Containerização Multi-Stage (Docker Compose + Gunicorn + Nginx)
- **Status:** Aceita e Implementada
- **Contexto:** O ambiente precisa subir de forma reprodutível em desenvolvimento, homologação e produção municipal controlada.
- **Decisão:** Padronizar builds multi-stage ([`backend/Dockerfile`](../../backend/Dockerfile) non-root com Gunicorn; [`frontend/Dockerfile`](../../frontend/Dockerfile) com Nginx + proxy `/api` + headers de segurança), `docker-compose.yml` com `healthcheck`, pipeline **GitHub Actions** ([`ci.yml`](../../.github/workflows/ci.yml)) e scripts de backup/restore `pg_dump` ([`scripts/`](../../scripts/backup_postgres.sh)).
- **Consequências:** Reprodutibilidade integral de ambiente e prontidão para deploy controlado em VM/VPS sem overhead de Kubernetes.
