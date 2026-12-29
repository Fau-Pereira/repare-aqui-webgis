# 15 — Roadmap de Evolução Tecnológica (P0 a P3)

**Responsável:** Agente 1 — Arquiteto de Soluções (consolidado com o Comitê Multidisciplinar)  
**Horizontes:** `P0` (Correções Críticas), `P1` (Consolidação), `P2` (Evolução Tecnológica — Dados, GIS, IA e Observabilidade), `P3` (Expansão — Lakehouse, BI, Dados Públicos e Escala GovTech).

---

## Horizonte P0 — Correções Críticas (Segurança, Integridade e Reprodutibilidade)
*Objetivo do horizonte: eliminar vulnerabilidades críticas de acesso indevido/LGPD e restaurar a reprodutibilidade do ambiente antes de qualquer exposição ou evolução.*

### P0.1 — Blindagem de Autenticação, Autorização (JWT + RBAC) e Eliminação de IDOR
- **Objetivo:** Proteger todas as rotas `/api/corporativo/*` e `/api/cidadao/*` com autenticação server-side e corrigir o bypass de senha em `/login-govbr`.
- **Justificativa:** Corrige `SEC-01`, `SEC-02` e `SEC-03` (atualmente qualquer usuário anônimo acessa e altera dados administrativos ou consulta histórico de terceiros).
- **Pré-requisitos:** Variáveis `SECRET_KEY` e `JWT_SECRET_KEY` configuradas via ambiente.
- **Complexidade:** Média.
- **Impacto esperado:** Eliminação de acesso administrativo indevido, sequestro de conta e vazamento de histórico/UUIDs.
- **Critério de aceite:** Chamadas sem token a `/api/corporativo/*` retornam `401`; token de cidadão em rota corporativa retorna `403`; `/login-govbr` rejeita senha incorreta com `401` e exibe aviso claro de simulação local; `/meu-historico` e `/registrar` derivam identidade exclusivamente do JWT; CPF não é gravado em `localStorage`.
- **Dependências:** P0.2, P0.3.
- **Prioridade:** **P0 — Crítica**.

### P0.2 — Remoção de Credenciais Hardcoded, Desativação de `debug=True` e Higiene de Segredos
- **Objetivo:** Eliminar senhas fixas em `run.py`, `auth.py` e `docker-compose.yml`, exigir `SECRET_KEY` no boot, desligar `debug=True` por padrão e criar `.env.example` + CLI `create-admin`.
- **Justificativa:** Corrige `SEC-04`, `SEC-05`, `DEV-04`.
- **Pré-requisitos:** Nenhum.
- **Complexidade:** Baixa.
- **Impacto esperado:** Eliminação de credenciais padrão previsíveis e do risco de RCE via Werkzeug Debugger.
- **Critério de aceite:** Nenhuma senha literal no código ou Compose; app falha no boot se `SECRET_KEY` ou `DATABASE_URL` estiverem ausentes; `FLASK_DEBUG` padrão `0`; `auth.py` não executa `ALTER TABLE` nem auto-seed de admin.
- **Dependências:** Nenhuma.
- **Prioridade:** **P0 — Crítica**.

### P0.3 — Reconstrução de `backend/requirements.txt` e Limpeza de Arquivos Residuais
- **Objetivo:** Substituir o dump de pacotes Ubuntu em `backend/requirements.txt` por dependências reais e pinadas da aplicação e remover resíduos de CLI (`frontend/12.0.1`, `npx`, `create-vite`) e `banco.db` do versionamento.
- **Justificativa:** Corrige `DEV-01`, `ARQ-08`, `DAT-07`.
- **Pré-requisitos:** Nenhum.
- **Complexidade:** Baixa.
- **Impacto esperado:** Ambiente Python 100% instalável e reprodutível em Windows/Linux/Docker.
- **Critério de aceite:** `pip install -r backend/requirements.txt` executa sem erros em ambiente virtual limpo e importa todos os módulos da aplicação.
- **Dependências:** Nenhuma.
- **Prioridade:** **P0 — Crítica**.

### P0.4 — Correção do Modelo LLM, Validação Básica de Entrada e Integridade do Cadastro
- **Objetivo:** Substituir `gemini-pro` por variável `LLM_MODEL` (Gemini Flash), validar payload JSON/coordenadas `[-90,90]`/`[-180,180]` e `status` permitido no backend principal, remover fallback `Usuario.query.first()`, e corrigir validação de `tipo` da resposta da IA.
- **Justificativa:** Corrige `IA-01`, `ARQ-03`, `DAT-05`, `GIS-03` (básico), `QA-02`.
- **Pré-requisitos:** P0.1, P0.3.
- **Complexidade:** Baixa.
- **Impacto esperado:** Fim de HTTP 500 por payloads inválidos, fim de registros atribuídos ao admin por engano e restauração do funcionamento da IA.
- **Critério de aceite:** Payloads inválidos/coordenadas fora de faixa retornam `400`/`422` JSON padronizado; resposta malformada da IA cai em fallback seguro sem quebrar o cadastro.
- **Dependências:** P0.1, P0.3.
- **Prioridade:** **P0 — Crítica**.

### P0.5 — Endurecimento do Fluxo OTP e Adequação Mínima de Privacidade (LGPD Emergencial)
- **Objetivo:** Trocar `random.randint` por `secrets`, aplicar rate limiting (`Flask-Limiter`), parar de expor `usuario_id` em listagens públicas, remover envio silencioso de IP para `ipapi.co` sem consentimento e adicionar aviso de privacidade nas telas de acesso.
- **Justificativa:** Corrige `SEC-06`, `SEC-09` (itens urgentes).
- **Pré-requisitos:** P0.1, P0.3.
- **Complexidade:** Baixa.
- **Impacto esperado:** Mitigação de força bruta no OTP e redução imediata da exposição de dados pessoais.
- **Critério de aceite:** Rate limit bloqueia excesso de tentativas (`429`); OTP armazenado com hash; `/api/cidadao/ocorrencias` não retorna `usuario_id` nem PII.
- **Dependências:** P0.1.
- **Prioridade:** **P0 — Crítica**.

---

## Horizonte P1 — Consolidação (Arquitetura, Testes, Migrações e Operação Controlada)
*Objetivo do horizonte: elevar o projeto ao Nível 3 (Estruturado) em arquitetura, qualidade, dados operacionais e DevOps.*

### P1.1 — Migrações Versionadas (Alembic), Rastreabilidade de Status e Consolidação no PostgreSQL
- **Objetivo:** Implantar Flask-Migrate/Alembic, popular `historico_status` atomicamente (com `status_anterior`, `alterado_por_usuario_id`, `observacao`, `resolvido_em`), popular `secretarias` e `categorias_ocorrencia`, migrar exportação CSV/GeoJSON para o PostgreSQL e arquivar o protótipo SQLite raiz (`app.py`, `banco.db`, `export_data.py`).
- **Justificativa:** Corrige `DAT-01`, `DAT-02`, `DAT-03`, `DAT-04`, `ARQ-01`, `SEC-07`.
- **Pré-requisitos:** P0 concluído.
- **Complexidade:** Média.
- **Impacto esperado:** Fonte única de verdade e habilitação imediata do cálculo de MTTR e auditoria administrativa.
- **Critério de aceite:** `flask db upgrade` cria schema completo do zero; toda mudança de status grava linha em `historico_status`; exportação CSV/GeoJSON lê diretamente do PostgreSQL sem PII.
- **Dependências:** P0.1, P0.3.
- **Prioridade:** **P1 — Alta**.

### P1.2 — Refatoração para Monólito Modular, Paginação e Contratos OpenAPI
- **Objetivo:** Reorganizar `backend/app/` em módulos com camadas (`routes` → `schemas` → `services` → `repositories`), configurar error handlers globais JSON, paginação + filtros server-side, CORS configurável e documentação OpenAPI 3.1.
- **Justificativa:** Corrige `ARQ-02`, `ARQ-03`, `ARQ-04`, `ARQ-05`, `ARQ-07`.
- **Pré-requisitos:** P1.1.
- **Complexidade:** Média.
- **Impacto esperado:** Código manutenível, testável unitariamente e preparado para escala de consultas.
- **Critério de aceite:** Rotas não contêm SQL/DDL nem lógica de domínio complexa; `GET /api/corporativo/ocorrencias` suporta paginação e filtros; `/api/docs` (OpenAPI) gerado automaticamente.
- **Dependências:** P1.1.
- **Prioridade:** **P1 — Alta**.

### P1.3 — Modularização do Frontend React (`services/api.js`, `AuthContext` e Componentes)
- **Objetivo:** Implementar cliente Axios centralizado com interceptors, `AuthContext` + `ProtectedRoute`, decompor `Mapa.jsx` (726 linhas) e eliminar duplicação de `Login.jsx`/`LoginCorporativo.jsx`, adotando CSS Modules ou Tailwind.
- **Justificativa:** Corrige `ARQ-06`, `QA-03`.
- **Pré-requisitos:** P0.1, P1.2.
- **Complexidade:** Média.
- **Impacto esperado:** Consistência visual, manutenção rápida e bloqueio de estados inconsistentes na UI.
- **Critério de aceite:** Nenhum arquivo de página ultrapassa ~250 linhas; todas as chamadas HTTP passam por `services/api.js`; `npm run lint` e `npm run build` passam sem erros.
- **Dependências:** P0.1.
- **Prioridade:** **P1 — Alta**.

### P1.4 — Suíte de Testes Automatizados dos 9 Fluxos Críticos + CI no GitHub Actions
- **Objetivo:** Implantar `pytest` + `pytest-cov` (com PostgreSQL/PostGIS de teste) cobrindo os 9 fluxos críticos e testes de segurança (RBAC/IDOR/Prompt Injection), testes Vitest no frontend e pipeline GitHub Actions (`ruff`, `eslint`, `pytest`, `vite build`, `pip-audit`/`npm audit`).
- **Justificativa:** Corrige `QA-01`, `QA-02`, `QA-04`, `DEV-06`, `SEC-10`.
- **Pré-requisitos:** P0.3, P1.1, P1.2.
- **Complexidade:** Média.
- **Impacto esperado:** Rede de segurança contra regressões e evidência objetiva de qualidade de software.
- **Critério de aceite:** CI verde em pull requests; 9 fluxos críticos cobertos por testes automatizados; cobertura reportada automaticamente pelo `pytest-cov`.
- **Dependências:** P1.1, P1.2.
- **Prioridade:** **P1 — Alta**.

### P1.5 — Containerização Completa, Gunicorn, Nginx, Health Checks e Backup
- **Objetivo:** Criar Dockerfiles multi-stage (`backend/Dockerfile` com Gunicorn non-root; `frontend/Dockerfile` com Nginx proxy reverso + security headers), atualizar `docker-compose.yml` com rede privada e `healthcheck`, implementar `/api/health/live` e `/api/health/ready`, logs JSON estruturados e script automatizado de `pg_dump` + teste de restauração.
- **Justificativa:** Corrige `DEV-02`, `DEV-03`, `DEV-05`, `DEV-07`, `SEC-07`.
- **Pré-requisitos:** P0.2, P0.3, P1.1.
- **Complexidade:** Média.
- **Impacto esperado:** Stack sobe integralmente com um único `docker compose up --build`, pronta para homologação controlada.
- **Critério de aceite:** `docker compose up` sobe `db`, `backend` e `frontend` saudáveis; porta `5432` isolada; backup e restore validados em ambiente de teste.
- **Dependências:** P1.1.
- **Prioridade:** **P1 — Alta**.

---

## Horizonte P2 — Evolução Tecnológica (Geoprocessamento Real, AI Engineering e Engenharia de Dados)
*Objetivo do horizonte: transformar o RepareAqui em um case autêntico e demonstrável de GIS, IA e Engenharia de Dados (Nível 3–4).*

### P2.1 — Engenharia Geoespacial Real com PostGIS e Unidades Territoriais de Salvador
- **Objetivo:** Migrar `Ocorrencia` para `GeoAlchemy2` (`Geometry(POINT, 4326)` + índice `GiST`), ingerir camadas oficiais de Salvador (limite municipal, 163 bairros e 10 Prefeituras-Bairro), validar pontos dentro do município (`ST_Contains`), enriquecer automaticamente `bairro_id`/`prefeitura_bairro_id` (`ST_Intersects`), implementar consultas `bbox`/proximidade (`ST_DWithin` em `EPSG:31984`) e `geo_svc.py` com exportação `ST_AsGeoJSON` e detecção de duplicidade espacial.
- **Justificativa:** Corrige `GIS-01`, `GIS-02`, `GIS-03`, `GIS-04`, `GIS-06`, `GIS-07`.
- **Pré-requisitos:** P1.1, P1.5.
- **Complexidade:** Média.
- **Impacto esperado:** Geoprocessamento de nível profissional e habilitação de todos os indicadores por bairro e Prefeitura-Bairro.
- **Critério de aceite:** Pontos fora de Salvador retornam `422`; ocorrências recebem `bairro_id` automaticamente; consultas `bbox` utilizam `Index Scan` (confirmado por `EXPLAIN ANALYZE`).
- **Dependências:** P1.1.
- **Prioridade:** **P2 — Alta**.

### P2.2 — Engenharia de IA Estruturada, Assíncrona, Auditável e Avaliada
- **Objetivo:** Implementar *Structured Outputs* + Pydantic (`urgencia`, `secretaria`, `confianca`, `justificativa`), separação `SystemMessage`/`HumanMessage` (anti-prompt injection), processamento assíncrono (Redis + Worker) com timeout e fallback determinístico por regras, tabela `auditoria_triagem_ia`, revisão humana (HITL) no painel e **Golden Dataset** (150+ casos) com avaliação automatizada de **Precision, Recall e Macro-F1**.
- **Justificativa:** Corrige `IA-02`, `IA-03`, `IA-04`, `IA-05`, `IA-06`, `IA-07`, `ARQ-09`.
- **Pré-requisitos:** P1.2, P1.5.
- **Complexidade:** Média–Alta.
- **Impacto esperado:** Transforma uma chamada frágil de LLM em pipeline de AI Engineering confiável, observável e mensurável.
- **Critério de aceite:** 100% das saídas validadas contra enums fechados; fallback determinístico testado em simulação de queda do Gemini; relatório de F1 e Recall da classe `Alta` gerado automaticamente antes de alterações de prompt; gestor consegue corrigir secretaria/urgência no painel com rastreabilidade.
- **Dependências:** P1.2, P1.4.
- **Prioridade:** **P2 — Alta**.

### P2.3 — Camada Analítica Medalhão (Bronze/Silver/Gold) e Indicadores de Gestão Urbana
- **Objetivo:** Implementar em `data-analytics/` pipeline ELT incremental anonimizado (PostgreSQL → Parquet Bronze → Silver com dbt/DuckDB + testes de qualidade → Gold Star Schema + grade hexagonal H3/bairros + cálculo de MTTR, recorrência espacial e acurácia da IA).
- **Justificativa:** Corrige `DAT-06`, `GIS-05` e habilita indicadores da matriz de Produto (`11_auditoria_produto_govtech.md`).
- **Pré-requisitos:** P1.1, P2.1, P2.2.
- **Complexidade:** Média–Alta.
- **Impacto esperado:** Separação limpa OLTP/OLAP e case concreto de Engenharia de Dados (Medalhão) pronto para BI/QGIS.
- **Critério de aceite:** Pipeline idempotente gera tabelas Gold sem PII; testes de qualidade (`dbt test`) passam 100%; painel corporativo consome métricas agregadas e mapa coroplético/ponderado.
- **Dependências:** P2.1, P2.2.
- **Prioridade:** **P2 — Média/Alta**.

### P2.4 — Evolução de Produto GovTech (RBAC por Secretaria/Regional, Evidência Fotográfica e Devolutiva)
- **Objetivo:** Implementar RBAC segregado por secretaria e Prefeitura-Bairro, upload seguro de fotos (validação MIME + strip EXIF + storage MinIO/S3), justificativa obrigatória de encerramento, notificação por e-mail em mudança de status e camada comunitária anonimizada com "Confirmar ocorrência".
- **Justificativa:** Corrige `PRD-01`, `PRD-02`, `PRD-03`.
- **Pré-requisitos:** P1.3, P2.1, P2.2 (fila assíncrona).
- **Complexidade:** Média.
- **Impacto esperado:** Aderência real ao fluxo operacional de zeladoria municipal.
- **Critério de aceite:** Operador de `LIMPURB` visualiza/altera apenas sua fila; cidadão anexa foto sem vazamento de metadados EXIF e recebe atualização por e-mail; encerramento exige observação registrada em `historico_status`.
- **Dependências:** P2.1, P2.2.
- **Prioridade:** **P2 — Média**.

---

## Horizonte P3 — Expansão (Inteligência Territorial, BI, Interoperabilidade e Escala)
*Objetivo do horizonte: consolidar inteligência territorial avançada, transparência pública, interoperabilidade governamental e capacidade multi-município (Nível 4–5).*

### P3.1 — Portal de Transparência Ativa, BI (Metabase/Superset/Power BI) e Dados Abertos (LAI)
- **Objetivo:** Publicar página `/transparencia` com indicadores Gold, downloads abertos (CSV/GeoJSON/Parquet sem PII) e dashboards executivos conectados à camada Gold.
- **Justificativa:** Corrige `PRD-04` e gera impacto direto em controle social e visibilidade de portfólio.
- **Pré-requisitos:** P2.3.
- **Complexidade:** Média.
- **Impacto esperado:** Transparência pública auditável e consumo self-service por gestores e sociedade civil.
- **Critério de aceite:** Dashboards publicados com atualização agendada; exportação aberta sem qualquer dado pessoal verificada por teste automatizado.
- **Dependências:** P2.3.
- **Prioridade:** **P3 — Média**.

### P3.2 — Inteligência Territorial Avançada (Cruzamento IBGE, Clima e Hotspots Estatísticos)
- **Objetivo:** Cruzar a camada Gold com setores censitários do IBGE (renda/densidade populacional) e séries pluviométricas (INMET/CEMADEN) para calcular **Índice de Equidade Territorial no Atendimento**, hotspots estatísticos (Getis-Ord Gi* / `ST_ClusterDBSCAN`) e correlação chuva × infraestrutura.
- **Justificativa:** Diferenciação máxima em Smart Cities e UrbanTech (`06_auditoria_geoespacial.md`).
- **Pré-requisitos:** P2.1, P2.3.
- **Complexidade:** Alta.
- **Impacto esperado:** Apoio à decisão baseado em evidências territoriais e socioeconômicas.
- **Critério de aceite:** Modelos analíticos documentados, reproduzíveis sobre dados abertos oficiais e visualizados em QGIS/BI.
- **Dependências:** P2.3.
- **Prioridade:** **P3 — Média**.

### P3.3 — Integração OIDC Oficial (Keycloak / gov.br), Central 156 e Arquitetura Multi-Município
- **Objetivo:** Substituir simulação de login por OIDC real, disponibilizar webhooks/conectores para sistemas municipais (156/OS) e parametrizar configurações municipais (`municipio_config`) para replicação em outras cidades.
- **Justificativa:** Corrige `SEC-02` (nível produção governamental), `PRD-05` e amplia potencial de mercado/adoção pública.
- **Pré-requisitos:** P1.5, P2.4.
- **Complexidade:** Alta.
- **Impacto esperado:** Prontidão institucional para piloto real em prefeitura ou oferta multi-cidade.
- **Critério de aceite:** Autenticação completa via OIDC externo sem custódia de senha cidadã; novo município configurável por dados sem alterar código-fonte.
- **Dependências:** P2.4.
- **Prioridade:** **P3 — Baixa/Média** (acionar conforme demanda institucional).

### P3.4 — Evolução Opcional de IA Multimodal e Avaliação de Lakehouse Gerenciado
- **Objetivo:** Adicionar triagem assistida por visão computacional sobre fotos das ocorrências (com validação de custo e privacidade — borramento de rostos/placas) e reavaliar Lakehouse gerenciado (ex.: Microsoft Fabric / Databricks) apenas se houver ingestão multi-fonte de alto volume (IoT/frota/156).
- **Justificativa:** Garante escalabilidade futura sem custo prematuro.
- **Pré-requisitos:** P2.2, P2.3, P2.4.
- **Complexidade:** Alta.
- **Impacto esperado:** Redução de chamados improcedentes e capacidade analítica corporativa sob demanda real.
- **Critério de aceite:** Business case de custo/benefício aprovado e métricas de precisão multimodal validadas em dataset de teste.
- **Dependências:** P2.2, P2.4.
- **Prioridade:** **P3 — Baixa** (condicional).
