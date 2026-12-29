# 01 — Resumo Executivo da Auditoria

**Projeto Auditado:** RepareAqui — Ouvindo Nosso Bairro • Salvador  
**Data da Auditoria:** 29/12/2026  
**Condução:** Comitê Multidisciplinar Sênior (Arquitetura de Soluções, Software, Dados, Geotecnologias, IA, Segurança/LGPD, DevOps, QA e Produto GovTech)  
**Regime:** Inspeção estática estritamente somente leitura sobre o código-fonte original (nenhum arquivo original foi alterado, nenhuma credencial foi reproduzida e nenhuma requisição externa foi executada).

---

## 1. Situação Atual

O **RepareAqui** é um **protótipo funcional de demonstração** com excelente enquadramento de problema público (zeladoria urbana participativa em Salvador-BA) e uma jornada visual coerente entre cidadão e gestor municipal. Contudo, **as evidências no código-fonte demonstram que o projeto ainda não possui maturidade profissional ou empresarial** para homologação pública, produção GovTech ou comprovação avançada de Engenharia de Dados, IA e Geotecnologias.

Das **8 dimensões avaliadas**, **6 encontram-se no Nível 1 (Inicial)** e **2 no Nível 2 (Funcional)**. O repositório convive com dois sistemas desconectados (a aplicação principal React/Flask/PostgreSQL e o protótipo legado `app.py`/SQLite), apresenta **vulnerabilidades críticas de segurança e privacidade**, **zero testes automatizados**, **ambiente Python não reprodutível** e subutilização completa de PostGIS e Engenharia de Dados.

---

## 2. Principais Pontos Fortes

1. **Clareza de domínio e aderência GovTech:** recorte concreto para zeladoria urbana em Salvador, mapeando órgãos reais (`SEMAN`, `TRANSALVADOR`, `LIMPURB`, `DESAL`) e canais institucionais (`Fala Salvador 156`, `Ouvidoria`, `Prefeitura-Bairro`).
2. **Base tecnológica bem escolhida na intenção:** React 19 + Vite + Leaflet no frontend, Python + Flask + SQLAlchemy no backend e PostgreSQL + PostGIS no Docker Compose formam uma fundação moderna, econômica e compatível com evolução para Smart Cities.
3. **Fluxo funcional ponta a ponta desenhado:** telas de acesso cidadão e corporativo, mapa interativo com geolocalização, abertura de chamado com protocolo único (`REP-...`), acompanhamento pelo cidadão e painel com mapa de calor e filtros.
4. **Boas intenções iniciais de engenharia:** uso de *Application Factory* com Blueprints ([backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py)), hash de senha via Werkzeug para login corporativo, rollback em erro no registro e preocupação declarada com usabilidade (Heurísticas de Nielsen).

---

## 3. Principais Fragilidades

1. **Segurança e LGPD severamente expostas:** ausência de autenticação/RBAC no servidor, falha de verificação de senha na simulação gov.br, IDOR em histórico/registro, credenciais hardcoded e CPF armazenado em `localStorage`.
2. **Gap relevante entre documentação e implementação:** o [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md) cita PostGIS, geoprocessamento, validação rigorosa e exportação SIG, mas o PostGIS não é utilizado (`Float` puro e `geo_svc.py` vazio), a validação de coordenadas só existe no protótipo legado `app.py`, a exportação CSV/GeoJSON lê somente o SQLite legado (`banco.db`) e 16 arquivos da árvore possuem 0 bytes.
3. **Ausência de engenharia de dados operacional e analítica:** `HistoricoStatus` e `Secretaria` existem no ORM mas nunca são preenchidos nos fluxos de escrita (impossibilitando calcular Tempo Médio de Resolução — MTTR), não há migrações Alembic e `data-analytics/` está vazia.
4. **IA experimental e frágil:** [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py) chama `gemini-pro` (descontinuado) de forma síncrona, sem saída estruturada/schema, vulnerável a prompt injection, sem fallback de regras, sem auditoria e sem métricas de qualidade (Precision/Recall/F1).
5. **Reprodutibilidade e qualidade comprometidas:** [backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt) é um dump do Python global do Ubuntu sem Flask/SQLAlchemy/LangChain; ambos os Dockerfiles estão vazios; há **0 arquivos de teste automatizado**.

---

## 4. Riscos Críticos (Bloqueadores Imediatos)

> [!CAUTION]
> Os 5 riscos abaixo impedem qualquer implantação fora de ambiente local isolado e devem ser corrigidos antes de qualquer nova funcionalidade (`Horizonte P0`).

1. **API Corporativa Completamente Aberta (`SEC-01`):** `GET /api/corporativo/ocorrencias` e `PUT /api/corporativo/ocorrencias/<id>/status` ([corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py)) não exigem autenticação nem perfil corporativo; a "proteção" do painel existe apenas no `localStorage` do navegador.
2. **Bypass de Senha na Simulação gov.br (`SEC-02`):** `POST /api/auth/login-govbr` ([auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L142-L170)) não chama `check_password_hash` para CPFs já existentes, permitindo acesso à conta de qualquer cidadão com qualquer senha. Além disso, coleta senha em tela estilizada como gov.br sem ser OIDC oficial.
3. **IDOR e Exposição de Dados Pessoais (`SEC-03`, `SEC-09`):** `/api/cidadao/meu-historico` e `/registrar` ([cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py)) confiam em `usuario_id`/`email` fornecidos pelo cliente (com fallback para `Usuario.query.first()`), `/ocorrencias` expõe `usuario_id` publicamente, e CPF é salvo em `localStorage` sem base legal/aviso LGPD.
4. **Credenciais Hardcoded e `debug=True` em `0.0.0.0` (`SEC-04`, `SEC-05`):** senha administrativa padrão fixa em `run.py` e `auth.py`, credenciais fixas de banco no `docker-compose.yml`, `SECRET_KEY` não carregada em `app.config` e depurador Werkzeug exposto.
5. **Ambiente Não Reprodutível (`DEV-01`):** `backend/requirements.txt` omite as bibliotecas principais do projeto e inclui pacotes de sistema Ubuntu, inviabilizando instalação limpa e CI/CD.

---

## 5. Maturidade por Dimensão (Escala 1 a 5)

*(Sem média geral, para não mascarar riscos críticos — detalhes completos em [12_matriz_maturidade.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/12_matriz_maturidade.md).)*

| Dimensão | Nível | Classificação | Relatório Detalhado |
| :--- | :---: | :--- | :--- |
| Arquitetura de Software | **2 / 5** | Funcional | [04_auditoria_arquitetura_software.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/04_auditoria_arquitetura_software.md) |
| Engenharia de Dados | **1 / 5** | Inicial | [05_auditoria_engenharia_dados.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/05_auditoria_engenharia_dados.md) |
| Engenharia Geoespacial | **1 / 5** | Inicial | [06_auditoria_geoespacial.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/06_auditoria_geoespacial.md) |
| Engenharia de IA | **1 / 5** | Inicial | [07_auditoria_ia.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/07_auditoria_ia.md) |
| Segurança e LGPD | **1 / 5** | Inicial | [08_auditoria_seguranca_lgpd.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/08_auditoria_seguranca_lgpd.md) |
| Infraestrutura e DevOps | **1 / 5** | Inicial | [09_auditoria_devops.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/09_auditoria_devops.md) |
| Qualidade de Software (QA) | **1 / 5** | Inicial | [10_auditoria_qualidade.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/10_auditoria_qualidade.md) |
| Produto e Governança Urbana | **2 / 5** | Funcional | [11_auditoria_produto_govtech.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/11_auditoria_produto_govtech.md) |

---

## 6. Arquitetura Recomendada (Evolutiva)

Recomenda-se **evoluir sem reescrever do zero**, consolidando quatro camadas proporcionais ao estágio do projeto ([13_arquitetura_alvo.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/13_arquitetura_alvo.md)):
1. **Operacional:** **Monólito Modular** em Python/Flask + Gunicorn atrás de Nginx (TLS + proxy `/api`), React SPA modularizado, JWT + RBAC (e OIDC para gov.br/Keycloak) e **PostgreSQL 16 + PostGIS 3.4** como fonte única (com Alembic e `GeoAlchemy2`).
2. **Integração e Assincronismo:** Worker leve (Redis) para desacoplar IA e e-mail + validação Pydantic/OpenAPI + pipelines Python de ingestão de malhas oficiais (GeoSalvador/IBGE/INMET).
3. **Analítica (Medalhão Open-Source):** Extração incremental **sem PII** para **Parquet (Bronze)** → **dbt + DuckDB (Silver)** → **Star Schema + H3/Bairros (Gold)** servindo Metabase/Superset/Power BI e QGIS — **sem custo prematuro com Microsoft Fabric ou Kubernetes**.
4. **Inteligência:** Gemini Flash parametrizado com *Structured Outputs* (Pydantic), defesa contra prompt injection, fallback determinístico por regras, auditoria de inferência, supervisão humana (HITL) e avaliação offline com Golden Dataset (Precision/Recall/F1).

---

## 7. Cinco Ações Prioritárias

1. **Corrigir segurança e reprodutibilidade (`P0`):** reconstruir `requirements.txt`, eliminar senhas hardcoded e `debug=True`, implementar JWT + RBAC server-side, corrigir bypass em `/login-govbr` e eliminar IDOR/exposição de CPF.
2. **Consolidar dados e rastreabilidade (`P1`):** adotar Alembic, popular `historico_status` e `secretarias`, migrar exportação CSV/GeoJSON para PostgreSQL e descontinuar o protótipo SQLite raiz.
3. **Construir rede de segurança e deploy reproduzível (`P1`):** suíte `pytest` cobrindo os 9 fluxos críticos + testes de segurança, Dockerfiles multi-stage (Gunicorn + Nginx), health checks, backup `pg_dump` e CI no GitHub Actions.
4. **Ativar Geoprocessamento PostGIS real (`P2`):** `Geometry(POINT, 4326)` + índice `GiST`, ingestão de bairros/Prefeituras-Bairro de Salvador, validação `ST_Contains`, enriquecimento `ST_Intersects` e consultas `bbox`/proximidade (`EPSG:31984`).
5. **Elevar IA e Engenharia de Dados a padrão de portfólio sênior (`P2`):** triagem estruturada + fallback determinístico + Golden Dataset (F1) + pipeline Medalhão (Bronze/Silver/Gold) calculando MTTR, recorrência e hotspots territoriais.

---

## 8. Próximos Passos e Índice Completo dos Entregáveis

Com a execução sequencial de **P0 (1–2 semanas)** e **P1 (3–4 semanas)**, o RepareAqui atinge condição segura de homologação controlada (Nível 3). Ao concluir **P2 (4–6 semanas adicionais)**, o projeto passa a comprovar concretamente competências de **Arquitetura de Soluções em Dados, IA e Geotecnologias para Cidades Inteligentes**.

### Catálogo de Documentos da Auditoria
1. [01_resumo_executivo.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/01_resumo_executivo.md)
2. [02_inventario_tecnologico.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/02_inventario_tecnologico.md)
3. [03_arquitetura_atual.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/03_arquitetura_atual.md)
4. [04_auditoria_arquitetura_software.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/04_auditoria_arquitetura_software.md)
5. [05_auditoria_engenharia_dados.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/05_auditoria_engenharia_dados.md)
6. [06_auditoria_geoespacial.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/06_auditoria_geoespacial.md)
7. [07_auditoria_ia.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/07_auditoria_ia.md)
8. [08_auditoria_seguranca_lgpd.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/08_auditoria_seguranca_lgpd.md)
9. [09_auditoria_devops.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/09_auditoria_devops.md)
10. [10_auditoria_qualidade.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/10_auditoria_qualidade.md)
11. [11_auditoria_produto_govtech.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/11_auditoria_produto_govtech.md)
12. [12_matriz_maturidade.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/12_matriz_maturidade.md)
13. [13_arquitetura_alvo.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/13_arquitetura_alvo.md)
14. [14_decisoes_arquiteturais_adr.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/14_decisoes_arquiteturais_adr.md)
15. [15_roadmap_evolucao.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/15_roadmap_evolucao.md)
16. [16_backlog_priorizado.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/auditoria/16_backlog_priorizado.md)
