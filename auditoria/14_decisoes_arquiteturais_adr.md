# 14 — Registro de Decisões Arquiteturais (ADRs)

**Responsável:** Agente 1 — Arquiteto de Soluções (consolidado com o Comitê)  
**Formato:** ADR enxuto (Contexto, Decisão, Alternativas Consideradas, Consequências).

---

## ADR-001 — Adotar Monólito Modular em Flask em vez de Microsserviços ou Reescrita de Stack
- **Status:** Proposta
- **Contexto:** O backend atual em Flask mistura rotas, persistência e DDL, mas o domínio possui apenas 5 entidades principais e equipe reduzida.
- **Decisão:** Evoluir o backend existente para um **Monólito Modular** em Python/Flask (com fronteiras explícitas por módulo: `auth`, `ocorrencias`, `geo`, `triagem_ia`, `notificacoes`, `exportacao`, validação Pydantic/OpenAPI e servidor Gunicorn).
- **Alternativas Consideradas:** (a) Reescrita imediata para FastAPI — agrega tipagem nativa, porém introduz esforço de reescrita sem resolver sozinha segurança/dados/GIS; (b) Microsserviços — complexidade operacional injustificada para o volume atual.
- **Consequências:** Menor tempo até produção segura, testes de integração simples, deploy único em container e facilidade futura para extrair `triagem_ia` ou pipelines analíticos caso a demanda escale.

---

## ADR-002 — Consolidar PostgreSQL + PostGIS como Fonte Única e Descontinuar o SQLite (`banco.db`)
- **Status:** Proposta
- **Contexto:** Hoje coexistem `app.py` + `banco.db` (SQLite) e `backend/` + PostgreSQL, fazendo com que a exportação CSV/GeoJSON leia apenas dados legados/desconectados.
- **Decisão:** Eleger **PostgreSQL 16 + PostGIS 3.4** como única fonte de verdade operacional, versionar schema com **Alembic**, migrar a exportação CSV/GeoJSON para o backend principal e arquivar/descontinuar o protótipo SQLite da raiz.
- **Alternativas Consideradas:** Manter SQLite para dev/testes e Postgres para produção — rejeitada porque SQLite não suporta operadores espaciais PostGIS (`ST_Intersects`, `ST_DWithin`, `GiST`) de forma equivalente, gerando falsa confiança em testes.
- **Consequências:** Elimina split-brain, habilita engenharia geoespacial real e exige uso de container PostGIS também nos testes de integração (CI/local).

---

## ADR-003 — Adotar `EPSG:4326` para Armazenamento/Interoperabilidade e `EPSG:31984` para Cálculos Métricos
- **Status:** Proposta
- **Contexto:** Coordenadas atuais são `Float` sem SRID. Salvador-BA está na zona UTM 24S e o referencial geodésico oficial do Brasil (IBGE) é SIRGAS 2000.
- **Decisão:** Armazenar geometrias em `Geometry(POINT, 4326)` (compatível nativamente com Leaflet e GeoJSON RFC 7946) com índice `GiST`, e utilizar `geography` ou transformação `ST_Transform(geom, 31984)` (SIRGAS 2000 / UTM 24S) para cálculos de distância, buffers, densidade e clusterização métrica (`ST_ClusterDBSCAN`).
- **Alternativas Consideradas:** Armazenar tudo em `EPSG:3857` (Web Mercator) — rejeitada por distorções métricas e incompatibilidade direta com RFC 7946.
- **Consequências:** Interoperabilidade imediata com WebGIS/QGIS e precisão métrica correta para análises territoriais em Salvador.

---

## ADR-004 — Autenticação Server-Side com JWT + RBAC e Separação Explícita entre Modo Demo e OIDC gov.br
- **Status:** Proposta (Prioridade P0)
- **Contexto:** Rotas `/api/corporativo/*` estão abertas, `/login-govbr` não valida senha para CPFs existentes e coleta senha gov.br em formulário próprio, e `localStorage` guarda CPF.
- **Decisão:**
  1. Implantar `Flask-JWT-Extended` (preferencialmente via cookies `HttpOnly`, `Secure`, `SameSite=Lax` com proteção CSRF) + decoradores RBAC (`cidadao`, `operador_secretaria`, `gestor_regional`, `admin_central`).
  2. Remover coleta de senha gov.br de qualquer fluxo que simule ser oficial: em demonstração local, exibir banner explícito de simulação e corrigir `check_password_hash`; para homologação/produção, adotar **OAuth 2.0 / OpenID Connect (OIDC)** (Keycloak em homologação; Login Único gov.br oficial em produção governamental).
- **Alternativas Consideradas:** Sessões Flask em memória/cookie simples — menos flexíveis para futuras integrações mobile/API externa.
- **Consequências:** Bloqueia imediatamente os riscos SEC-01, SEC-02 e SEC-03 e viabiliza aderência à LGPD.

---

## ADR-005 — IA Estruturada com Gemini Flash, Validação Pydantic, Fallback Determinístico e Human-in-the-Loop
- **Status:** Proposta
- **Contexto:** `ai_svc.py` chama `gemini-pro` (descontinuado) de forma síncrona sem validação de schema, sem defesa contra prompt injection e sem trilha de auditoria.
- **Decisão:**
  1. Migrar para modelo Gemini Flash configurável (`LLM_MODEL`) usando *Structured Outputs* + validação estrita em Pydantic (`urgencia`, `secretaria`, `confianca`, `justificativa`) e `temperature=0.0`, preferindo SDK oficial `google-genai` (ou LangChain com `with_structured_output` somente se justificado por pipelines multi-etapas).
  2. Desacoplar execução via worker assíncrono com timeout e **fallback determinístico por regras de domínio**.
  3. Separar campos da IA (`*_ia`) dos campos confirmados pelo gestor (`*_final`) e persistir telemetria em `auditoria_triagem_ia`.
- **Alternativas Consideradas:** Treinar classificador ML clássico (scikit-learn/BERT) desde o dia 1 — rejeitada por ausência de massa histórica rotulada real; pode ser avaliada em P3 quando houver milhares de ocorrências validadas por gestores.
- **Consequências:** Triagem confiável, auditável, mensurável (Precision/Recall/F1) e resiliente a falhas de API externa.

---

## ADR-006 — Camada Analítica Medalhão Open-Source (Parquet + DuckDB + dbt) Antes de Plataformas Pagas
- **Status:** Proposta
- **Contexto:** O projeto visa demonstrar maturidade em Engenharia de Dados e Smart Cities sem incorrer em custos cloud desproporcionais.
- **Decisão:** Adotar arquitetura Medalhão (Bronze/Silver/Gold) utilizando **Python + Parquet + DuckDB + dbt** (com extração incremental anonimizada do PostgreSQL e ingestão de dados abertos IBGE/GeoSalvador), servindo Metabase/Superset/Power BI/QGIS. Adiar plataformas gerenciadas pagas (Microsoft Fabric, Databricks, Snowflake) até que exista volume multimilionário ou integração multi-fonte institucional.
- **Alternativas Consideradas:** Migração imediata para Microsoft Fabric — rejeitada por custo recorrente e over-engineering frente ao volume atual.
- **Consequências:** Custo próximo de zero, 100% reprodutível localmente e em CI, forte demonstração de arquitetura moderna de dados e migração trivial para cloud lakehouse (Delta/Iceberg/Fabric) no futuro, pois o contrato Parquet/dbt é portável.

---

## ADR-007 — Infraestrutura Containerizada Enxuta (Docker Compose + Nginx + Gunicorn) sem Kubernetes
- **Status:** Proposta
- **Contexto:** Hoje faltam Dockerfiles, WSGI e reverse proxy; a aplicação precisa de implantação controlada em homologação/produção com orçamento realista.
- **Decisão:** Padronizar build e deploy via Docker Compose (`nginx` + `backend` Gunicorn + `db` PostGIS + `redis`/`worker` em P2), TLS automático, backup `pg_dump` agendado e CI/CD no GitHub Actions.
- **Alternativas Consideradas:** Kubernetes (EKS/AKS/GKE) — rejeitada por custo fixo de control plane e carga operacional desproporcional ao tamanho da equipe/projeto.
- **Consequências:** Implantação reproduzível em qualquer VPS/VM municipal em minutos, mantendo imagens OCI prontas para orquestradores maiores caso necessário em P3.
