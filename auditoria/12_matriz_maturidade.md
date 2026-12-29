# 12 — Matriz de Maturidade Tecnológica e Arquitetural

**Responsável:** Agente 1 — Arquiteto de Soluções (consolidação do Comitê Multidisciplinar)  
**Escala:** Nível 1 (Inicial) a Nível 5 (Escalável).  
**Diretriz de Rigor:** Não é calculada média geral para não mascarar deficiências críticas. Riscos críticos são destacados independentemente da pontuação de cada dimensão.

---

## 1. Painel Consolidado de Maturidade

| # | Dimensão Avaliada | Nível Atual (1–5) | Classificação | Riscos Críticos / Bloqueadores |
| :-: | :--- | :---: | :--- | :--- |
| 1 | **Arquitetura de Software** | **2** | Funcional | Dois sistemas desconectados no repo; DDL/regras nas rotas; ausência de contratos e paginação. |
| 2 | **Engenharia de Dados** | **1** | Inicial | Split-brain SQLite vs. PostgreSQL; `HistoricoStatus` nunca populado; sem Alembic; sem separação OLTP/OLAP. |
| 3 | **Engenharia Geoespacial** | **1** | Inicial | PostGIS inutilizado (`Float` puro); sem SRID/GiST; sem validação de perímetro de Salvador; `geo_svc.py` vazio. |
| 4 | **Engenharia de IA** | **1** | Inicial | Modelo `gemini-pro` descontinuado; sem structured output/schema; prompt injection; sem métricas ou auditoria. |
| 5 | **Segurança e LGPD** | **1** | Inicial | **4 riscos Críticos:** API corporativa aberta; bypass de senha em `/login-govbr`; IDOR; credenciais hardcoded + não conformidade LGPD. |
| 6 | **Infraestrutura e DevOps** | **1** | Inicial | `requirements.txt` quebrado (dump Ubuntu); Dockerfiles vazios; `debug=True` em `0.0.0.0`; sem CI/CD nem backup. |
| 7 | **Qualidade de Software (QA)** | **1** | Inicial | 0 testes automatizados; cobertura não calculável; HTTP 500 em payloads inválidos. |
| 8 | **Produto e Governança Urbana** | **2** | Funcional | Sem MTTR/SLA; sem segregação por secretaria/bairro; sem evidência fotográfica nem transparência aberta. |

**Síntese Executiva de Estágio:** O RepareAqui possui **6 dimensões no Nível 1 (Inicial)** e **2 dimensões no Nível 2 (Funcional)**. Isso caracteriza o projeto objetivamente como um **MVP/protótipo funcional de demonstração**, ainda distante de prontidão para homologação pública ou produção GovTech.

---

## 2. Justificativa Detalhada por Dimensão

### 1. Arquitetura de Software — Nível 2 (Funcional)
- **Justificativa:** A aplicação principal entrega um fluxo ponta a ponta em React + Flask com separação inicial em Blueprints (`auth`, `cidadao`, `corporativo`) e `models.py`/`services/`. Porém, mistura regras de negócio, persistência e `ALTER TABLE` dentro das rotas, convive com o protótipo legado (`app.py`) e carece de contratos, validação e componentização no frontend.
- **Evidências:** [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py), [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L91-L106), [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx) (726 linhas), 16 arquivos vazios.
- **Limitações:** Comportamento de carga sob múltiplos usuários não avaliado em runtime.
- **O que falta para o Nível 3 (Estruturado):** Remover/arquivar protótipo raiz; extrair camada de serviços + schemas Pydantic/Marshmallow + error handlers globais; implementar paginação e CORS; modularizar frontend (`services/api.js`, `AuthContext`, `components/*`).

### 2. Engenharia de Dados — Nível 1 (Inicial)
- **Justificativa:** Existe modelagem relacional básica de 5 tabelas, mas `HistoricoStatus` e `Secretaria` não são utilizados nos fluxos de escrita, não há migrações versionadas, a exportação lê apenas o SQLite legado (`banco.db`), `data-analytics/` está vazia e ocorrências anônimas caem em `Usuario.query.first()`.
- **Evidências:** [models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py), [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py), [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L27-L36), [data-analytics/](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/data-analytics).
- **Limitações:** Apenas o schema SQLite foi inspecionado em runtime; instância PostgreSQL não estava ativa.
- **O que falta para o Nível 2 → 3:** Consolidar PostgreSQL como fonte única; adotar Alembic; popular `historico_status` e `secretarias`; criar exportação incremental a partir do Postgres e estruturar camada analítica Bronze/Silver/Gold (DuckDB/dbt/Parquet).

### 3. Engenharia Geoespacial — Nível 1 (Inicial)
- **Justificativa:** O sistema exibe pontos e um heatmap básico com Leaflet, mas não utiliza PostGIS (armazena apenas `Float`), não tem SRID/índices espaciais, não valida coordenadas/polígono de Salvador, não associa ocorrências a bairros/regionais e possui `geo_svc.py` vazio.
- **Evidências:** [models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L28-L29), [geo_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/geo_svc.py), [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L10-L32).
- **Limitações:** Nenhum dado vetorial oficial (bairros/setores IBGE) presente no repositório.
- **O que falta para o Nível 2 → 3:** Coluna `Geometry(POINT, 4326)` com `GeoAlchemy2` + índice `GiST`; validação contra polígono municipal; ingestão de bairros/Prefeituras-Bairro com `ST_Intersects`; consultas `BBOX`/proximidade (`ST_DWithin`) e exportação `ST_AsGeoJSON`.

### 4. Engenharia de IA — Nível 1 (Inicial)
- **Justificativa:** A integração é uma chamada síncrona única com `gemini-pro` (descontinuado), sem validação de schema/enum, exposta a prompt injection, sem logging de inferência/custo/latência, sem dataset de avaliação (Precision/Recall/F1) e sem revisão humana rastreável.
- **Evidências:** [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py), [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L43-L55).
- **Limitações:** A API Gemini não foi invocada (governança proíbe chamadas externas); comportamento de erro de modelo inferido estaticamente.
- **O que falta para o Nível 2 → 3:** Atualizar modelo para Gemini Flash parametrizado; usar *Structured Outputs* + validação Pydantic; mitigar prompt injection; implementar fallback determinístico por regras; persistir trilha de auditoria da IA + override humano; criar Golden Dataset e métricas offline.

### 5. Segurança e LGPD — Nível 1 (Inicial)
- **Justificativa:** Múltiplas falhas críticas impedem qualquer exposição do sistema a usuários reais: rotas corporativas totalmente abertas, bypass de senha no `/login-govbr`, IDOR em histórico/registro, credenciais hardcoded, `debug=True` em `0.0.0.0`, CPF armazenado em `localStorage`, OTP sem rate limit e ausência completa de governança LGPD.
- **Evidências:** [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py), [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L97-L170), [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L23-L113), [run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L21-L35).
- **Limitações:** Scan dinâmico (DAST) e histórico Git não foram executados/examinados.
- **O que falta para o Nível 2 → 3:** JWT + RBAC server-side em todas as rotas; correção de `/login-govbr` (e aviso claro de simulação até OIDC); eliminação de IDOR e credenciais hardcoded; rate limiting e `secrets` no OTP; remoção de PII do `localStorage`/payloads públicos; headers de segurança e adequação LGPD.

### 6. Infraestrutura e DevOps — Nível 1 (Inicial)
- **Justificativa:** O ambiente não é reprodutível (`requirements.txt` contém pacotes Ubuntu OS sem Flask/LangChain), ambos os Dockerfiles têm 0 bytes, o Compose sobe apenas o banco com senha fixa, não há Gunicorn, health checks, logs estruturados, backups ou CI/CD.
- **Evidências:** [backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt), [backend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/dockerfile), [frontend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/dockerfile), [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml).
- **Limitações:** Nenhum container foi executado; ausência de `.git` no snapshot.
- **O que falta para o Nível 2 → 3:** `requirements.txt`/`pyproject.toml` limpos; Dockerfiles multi-stage (Gunicorn + Nginx); Compose completo com healthchecks e `.env.example`; GitHub Actions (lint + testes + build); logs JSON e rotina testada de `pg_dump`.

### 7. Qualidade de Software (QA) — Nível 1 (Inicial)
- **Justificativa:** Zero testes automatizados em todo o projeto (unitários, integração, API, UI, segurança ou desempenho); apenas roteiro manual no README; múltiplos endpoints suscetíveis a HTTP 500 por falta de validação de entrada.
- **Evidências:** Ausência total de arquivos de teste; [frontend/package.json](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/package.json#L6-L11); [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L13) e [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L28-L37).
- **Limitações:** Cobertura real de código não calculável (0 testes).
- **O que falta para o Nível 2 → 3:** Criar suíte `pytest` cobrindo os 9 fluxos críticos (incluindo segurança/RBAC e mocks de IA) e testes Vitest básicos no frontend, executados automaticamente no CI com meta inicial de cobertura em módulos críticos.

### 8. Produto e Governança Urbana (GovTech) — Nível 2 (Funcional)
- **Justificativa:** Proposta de valor clara, alinhada à zeladoria urbana de Salvador, com telas funcionais para cidadão e gestor, protocolo único e visualização espacial básica. Contudo, faltam requisitos essenciais de gestão pública: evidência fotográfica, MTTR/SLA, segregação por secretaria/Prefeitura-Bairro, transparência aberta e integração com sistemas municipais.
- **Evidências:** [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md), [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx), [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx), [MinhasSolicitacoes.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/MinhasSolicitacoes.jsx).
- **Limitações:** Apenas 1 registro de amostra em `banco.db`; não há evidência de validação com usuários reais ou gestores municipais.
- **O que falta para o Nível 3 (Estruturado):** Ciclo de vida auditável com SLA/MTTR; vínculo automático com bairros/Prefeituras-Bairro; RBAC por secretaria; devolutiva ao cidadão; portal de transparência com dados abertos anonimizados e suporte a fotos.

---

## 3. Resumo dos Riscos Críticos (Independente das Notas)

Os **5 riscos bloqueadores** que impedem qualquer uso fora de ambiente local isolado são:
1. **SEC-01:** Rotas corporativas (`/api/corporativo/*`) completamente abertas sem autenticação/RBAC.
2. **SEC-02:** Bypass de senha em `/api/auth/login-govbr` para qualquer CPF já existente.
3. **SEC-03:** IDOR em `/api/cidadao/meu-historico` e `/registrar` + exposição pública de `usuario_id`.
4. **SEC-04:** Credenciais administrativas e de banco hardcoded no código/Compose + `SECRET_KEY` ignorada.
5. **DEV-01 / SEC-09:** Ambiente Python não reprodutível (`requirements.txt` corrompido) e não conformidade LGPD (CPF em `localStorage`, falta de minimização e transparência).
