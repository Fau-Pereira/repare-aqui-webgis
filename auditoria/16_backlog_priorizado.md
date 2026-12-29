# 16 — Backlog Técnico Priorizado

**Responsável:** Agente 1 — Arquiteto de Soluções (consolidação de todos os achados dos Agentes 2 a 9)  
**Rastreabilidade:** Cada item referencia explicitamente os IDs de achados (`SEC-*`, `DEV-*`, `ARQ-*`, `DAT-*`, `GIS-*`, `IA-*`, `QA-*`, `PRD-*`) e a iniciativa correspondente no [15_roadmap_evolucao.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/15_roadmap_evolucao.md).

---

## Sprint 0 — P0: Correções Críticas e Bloqueadores (Estimativa: 1 a 2 semanas)

| ID | Tarefa / História Técnica | Achados Endereçados | Iniciativa | Esforço | Dependências |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **B-01** | Recriar `backend/requirements.txt` limpo/pinado com dependências reais e remover resíduos (`frontend/12.0.1`, `npx`, `create-vite`) + adicionar `*.db` ao `.gitignore`. | `DEV-01`, `ARQ-08`, `DAT-07` | P0.3 | 0,5d | — |
| **B-02** | Remover senhas hardcoded (`run.py`, `auth.py`, `docker-compose.yml`), criar `.env.example`, validar `SECRET_KEY`/`DATABASE_URL` no boot (fail-fast), criar CLI `create-admin` e desligar `debug=True` por padrão. | `SEC-04`, `SEC-05`, `DEV-04` | P0.2 | 1d | B-01 |
| **B-03** | Implementar autenticação JWT (`Flask-JWT-Extended`) e decoradores RBAC (`@jwt_required`, `@require_role`) protegendo `/api/corporativo/*` e `/api/cidadao/*`. | `SEC-01` | P0.1 | 2d | B-02 |
| **B-04** | Corrigir `/api/auth/login-govbr` para validar `check_password_hash` + dígitos de CPF e incluir banner inequívoco de simulação local em `PortalGovBr.jsx`. | `SEC-02` | P0.1 | 0,5d | B-03 |
| **B-05** | Eliminar IDOR: derivar `usuario_id` do JWT em `/registrar` e `/meu-historico`, remover fallback `Usuario.query.first()`, remover `usuario_id` de `/api/cidadao/ocorrencias` e não gravar CPF em `localStorage`. | `SEC-03`, `DAT-05`, `SEC-09` | P0.1 | 1d | B-03 |
| **B-06** | Endurecer OTP (`secrets`, hash no banco, invalidar tokens anteriores, `Flask-Limiter`) e adicionar aviso de privacidade + consentimento antes de fallback IP (`ipapi.co`). | `SEC-06`, `SEC-09`, `GIS-08` | P0.5 | 1d | B-03 |
| **B-07** | Atualizar `ai_svc.py` para `LLM_MODEL` (Gemini Flash) com validação de dict/enums; adicionar validação de payload JSON, coordenadas `[-90,90]`/`[-180,180]` e `status` permitido nas rotas Flask. | `IA-01`, `ARQ-03`, `QA-02`, `GIS-03` | P0.4 | 1,5d | B-01 |

---

## Sprints 1 e 2 — P1: Consolidação Arquitetural, Dados, Testes e DevOps (Estimativa: 3 a 4 semanas)

| ID | Tarefa / História Técnica | Achados Endereçados | Iniciativa | Esforço | Dependências |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **B-08** | Implantar Alembic (`Flask-Migrate`), remover `db.create_all()`/`ALTER TABLE` do runtime e corrigir colunas `DateTime(timezone=True)` + índices B-Tree + constraints. | `DAT-03`, `DAT-04`, `ARQ-02` | P1.1 | 1,5d | B-01 |
| **B-09** | Popular `historico_status` atomicamente na criação e em toda atualização de status (com `status_anterior`, `alterado_por_usuario_id`, `observacao`, `resolvido_em`) e normalizar `secretarias` + `categorias_ocorrencia`. | `DAT-02`, `DAT-04` | P1.1 | 2d | B-03, B-08 |
| **B-10** | Migrar exportação CSV/GeoJSON (sem PII) para o PostgreSQL (API + CLI) e arquivar/remover protótipo legado raiz (`app.py`, `templates/`, `banco.db`, `export_data.py`). | `DAT-01`, `ARQ-01`, `SEC-07`, `GIS-06` | P1.1 | 1,5d | B-08 |
| **B-11** | Refatorar backend para Monólito Modular (`modules/` + schemas Pydantic/OpenAPI + error handlers globais JSON + CORS configurável + paginação/filtros server-side + eliminação de N+1). | `ARQ-02`, `ARQ-03`, `ARQ-04`, `ARQ-05`, `ARQ-07` | P1.2 | 4d | B-08 |
| **B-12** | Modularizar frontend: implementar `services/api.js` (interceptors), `AuthContext` + `ProtectedRoute`, decompor `Mapa.jsx` em componentes, unificar modal de Canais e corrigir estados de loading/toast. | `ARQ-06`, `QA-03` | P1.3 | 3,5d | B-03, B-11 |
| **B-13** | Criar suíte `pytest` + `pytest-cov` cobrindo os 9 fluxos críticos + pasta `tests/security/` (RBAC, IDOR, OTP, prompt injection) + testes básicos Vitest no frontend. | `QA-01`, `QA-02`, `QA-04` | P1.4 | 4d | B-11, B-12 |
| **B-14** | Criar `backend/Dockerfile` (Gunicorn non-root), `frontend/Dockerfile` (Nginx + reverse proxy + security headers), `docker-compose.yml` completo com `healthcheck` e endpoints `/api/health/*` + logs JSON. | `DEV-02`, `DEV-03`, `DEV-05`, `SEC-07` | P1.5 | 2,5d | B-08, B-11 |
| **B-15** | Configurar CI no GitHub Actions (`ruff`, `eslint`, `pytest` com PostGIS, `vite build`, `pip-audit`, `npm audit`, `docker compose build`) e rotina automatizada de backup/restore `pg_dump`. | `DEV-06`, `DEV-07`, `SEC-10` | P1.4 / P1.5 | 2d | B-13, B-14 |

---

## Sprints 3 a 5 — P2: Evolução em GIS, AI Engineering, Engenharia de Dados e Produto (Estimativa: 4 a 6 semanas)

| ID | Tarefa / História Técnica | Achados Endereçados | Iniciativa | Esforço | Dependências |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **B-16** | Ativar PostGIS via Alembic + `GeoAlchemy2`: coluna `Geometry(POINT, 4326)`, índice `GiST`, consultas `bbox` e proximidade (`ST_DWithin` em `EPSG:31984`) e `geo_svc.py` com `ST_AsGeoJSON`. | `GIS-01`, `GIS-02`, `GIS-06`, `GIS-07` | P2.1 | 3d | B-08 |
| **B-17** | Ingerir malhas vetoriais oficiais de Salvador (limite municipal, 163 bairros, 10 Prefeituras-Bairro) em `unidades_territoriais`, validar `ST_Contains` no cadastro e preencher `bairro_id`/`prefeitura_bairro_id` via `ST_Intersects`. | `GIS-03`, `GIS-04` | P2.1 | 3d | B-16 |
| **B-18** | Evoluir `triagem_ia`: *Structured Outputs* (Pydantic com `confianca` e `justificativa`), separação `SystemMessage`/`HumanMessage`, worker assíncrono (Redis) com timeout + fallback determinístico por regras e tabela `auditoria_triagem_ia`. | `IA-02`, `IA-03`, `IA-04`, `IA-06`, `ARQ-09` | P2.2 | 4d | B-11, B-14 |
| **B-19** | Implementar Human-in-the-Loop (HITL) no Painel Corporativo (aprovar/corrigir secretaria e urgência) e construir Golden Dataset (150+ casos) com script de avaliação (Precision, Recall, Macro-F1, Recall classe `Alta`). | `IA-05`, `IA-07` | P2.2 | 3d | B-18 |
| **B-20** | Implementar pipeline analítico Medalhão em `data-analytics/` (Extração incremental sem PII → Parquet Bronze → Silver com dbt/DuckDB + testes de qualidade → Gold Star Schema + H3/bairros + MTTR/recorrência/qualidade IA). | `DAT-06`, `GIS-05` | P2.3 | 5d | B-09, B-17, B-19 |
| **B-21** | Atualizar Painel Corporativo com mapa coroplético/ponderado por bairro (consumindo Gold/API agregada), clusterização de marcadores no mapa cidadão e teste de carga espacial (10k+ pontos). | `GIS-05`, `QA-05` | P2.3 | 3d | B-17, B-20 |
| **B-22** | Evolução GovTech: RBAC por Secretaria/Prefeitura-Bairro, upload seguro de fotos (validação MIME + strip EXIF + storage), justificativa obrigatória em encerramento, notificação assíncrona ao cidadão e camada comunitária anonimizada ("Apoiar ocorrência"). | `PRD-01`, `PRD-02`, `PRD-03` | P2.4 | 5d | B-17, B-18 |

---

## Horizonte Futuro — P3: Expansão e Escala Institucional (Sob Demanda)

| ID | Tarefa / História Técnica | Achados Endereçados | Iniciativa | Esforço | Dependências |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **B-23** | Publicar Portal de Transparência Ativa (`/transparencia`), dashboards BI (Metabase/Superset/Power BI sobre camada Gold) e API de Dados Abertos (LAI). | `PRD-04` | P3.1 | 4d | B-20 |
| **B-24** | Inteligência Territorial: ingestão de setores censitários IBGE + chuvas INMET/CEMADEN, hotspots estatísticos (Getis-Ord Gi* / `ST_ClusterDBSCAN`) e Índice de Equidade Territorial. | `GIS-05`, `PRD-*` | P3.2 | 5d | B-20 |
| **B-25** | Integrar OIDC real (Keycloak homologação / gov.br produção), conectores/webhooks para Central 156 e parametrização multi-município (`municipio_config`). | `SEC-02`, `PRD-05` | P3.3 | 6d | B-22 |
| **B-26** | Avaliar triagem multimodal de fotos (com anonimização de rostos/placas) e reavaliar Lakehouse gerenciado apenas mediante volume/integrações multi-fonte reais. | `IA-*`, `DAT-*` | P3.4 | 5d+ | B-19, B-22 |
