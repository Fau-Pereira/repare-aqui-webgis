# 05 — Auditoria de Engenharia de Dados

**Responsável:** Agente 3 — Data Engineer  
**Escopo:** Modelagem relacional, integridade referencial, histórico/rastreabilidade, coexistência PostgreSQL vs. SQLite, qualidade de dados, ingestão/exportação e viabilidade evolutiva para arquitetura analítica (Lakehouse / Medalhão).

---

## 1. Análise da Coexistência PostgreSQL/PostGIS vs. SQLite

| Pergunta Crítica | Diagnóstico Comprovado por Evidência |
| :--- | :--- |
| **Qual banco é efetivamente utilizado?** | **Ambos, por sistemas diferentes e desconectados.** O backend principal (`backend/`) usa PostgreSQL via `DATABASE_URL` ([backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py#L16)). O protótipo raiz ([app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py#L7)) e os exportadores ([exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py#L8), [export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py#L7)) usam exclusivamente [banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db) (SQLite). |
| **O SQLite é legado, protótipo ou ativo?** | É um **protótipo legado ainda referenciado no README** como mecanismo oficial de exportação para QGIS ([README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L57), [L149-L158](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L149-L158)). Contém apenas 1 tabela (`ocorrencias`: `id, tipo, descricao, latitude, longitude`) e 1 registro de amostra. |
| **Existe duplicação de responsabilidades e risco de divergência?** | **Sim (risco real de 100% de divergência).** Ocorrências registradas via SPA React vão para o PostgreSQL, mas nunca aparecem nas exportações CSV/GeoJSON geradas por `exportar_dados.py`, que lê somente `banco.db`. |
| **A estrutura atual suporta análises históricas e territoriais?** | **Não.** Faltam: (1) populamento de `historico_status`, (2) timestamps de atualização/encerramento, (3) atributos territoriais (bairro, prefeitura-bairro, código IBGE/setor censitário), (4) catálogo populado de secretarias/categorias e (5) camada analítica separada. |

---

## 2. Achados Detalhados

### DAT-01 — Exportação analítica/SIG desconectada do banco principal (split-brain de dados)
- **Evidência:** [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py#L8-L29) e [export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py#L7-L12) leem exclusivamente `banco.db`; pasta [data-analytics/](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/data-analytics) contém apenas arquivos de 0 bytes.
- **Problema:** Os dados reais da aplicação principal (PostgreSQL) não possuem nenhum pipeline de extração, exportação CSV/GeoJSON/Parquet ou integração analítica.
- **Impacto:** Impossibilidade de extrair dados operacionais da plataforma v1.2.0 para QGIS, BI ou análises históricas.
- **Severidade:** **Alta**
- **Recomendação:** Descontinuar `banco.db` como fonte analítica e criar serviço/endpoint + CLI de exportação diretamente sobre PostgreSQL/PostGIS (suportando CSV, GeoJSON e Parquet, com filtro incremental por `updated_at`/`data_criacao`).
- **Esforço estimado:** Baixo (1–2 dias).
- **Dependências:** Consolidação do modelo em PostgreSQL.

### DAT-02 — Tabela `historico_status` existe no ORM, mas nunca é populada (perda total de rastreabilidade)
- **Evidência:** [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L36-L42) define `HistoricoStatus`, porém [backend/app/routes/corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L28-L50) sobrescreve `ocorrencia.status = novo_status` sem inserir registro em `historico_status`, e [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L46-L58) também não registra o evento inicial `"Aberto"`.
- **Problema:** Sobrescrita destrutiva de estado (*update-in-place* sem trilha de auditoria). Ademais, `HistoricoStatus` não possui `status_anterior` nem `usuario_responsavel_id` (quem alterou o status).
- **Impacto:** **Impossível calcular Tempo Médio de Resolução (MTTR), SLA por secretaria, gargalos por etapa ou auditar alterações administrativas.**
- **Severidade:** **Alta**
- **Recomendação:** Registrar transação atômica inserindo em `historico_status` na criação e em toda transição de status, incluindo `status_anterior`, `novo_status`, `alterado_por_usuario_id`, `observacao` e `data_alteracao` (com timezone `TIMESTAMP WITH TIME ZONE`). Adicionar `atualizado_em` e `resolvido_em` em `ocorrencias`.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** Autenticação corporativa para identificar `alterado_por_usuario_id`.

### DAT-03 — Ausência de migrações versionadas de banco de dados (schema gerido por `create_all` e `ALTER TABLE` ad-hoc)
- **Evidência:** [backend/run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L12-L18) e [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L91-L95).
- **Problema:** `db.create_all()` não versiona nem evolui colunas/índices/constraints em tabelas existentes; a solução improvisada foi embutir `ALTER TABLE` dentro de uma rota de login com `except Exception` silencioso.
- **Impacto:** Alto risco de drift de schema entre ambientes, falhas silenciosas em produção e impossibilidade de rollback seguro de alterações de banco.
- **Severidade:** **Alta**
- **Recomendação:** Adotar **Alembic** (`Flask-Migrate`) com histórico de migrações versionado em repositório e proibir DDL em código de aplicação/rotas.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** Limpeza do `requirements.txt`.

### DAT-04 — Modelagem relacional incompleta, campos subutilizados e ausência de integridade de domínio
- **Evidência:** [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L14-L49).
- **Problema:**
  - Tabela `secretarias` nunca é populada nem vinculada (`ocorrencias.secretaria_id` permanece sempre `NULL`), enquanto `secretaria_sugerida` guarda texto livre não normalizado devolvido pela IA.
  - Campo `endereco_aproximado` existe no modelo, mas nunca é preenchido nem retornado nas APIs.
  - Ausência de `CHECK constraints` ou `ENUM` para `tipo_perfil`, `status`, `urgencia` e faixas de `latitude`/`longitude`.
  - Ausência de índices explícitos em colunas de filtragem/junção frequente (`ocorrencias.usuario_id`, `ocorrencias.status`, `ocorrencias.data_criacao`, `ocorrencias.secretaria_id`, `tokens_acesso.email`, `historico_status.ocorrencia_id`).
  - Colunas `DateTime` sem `timezone=True` no PostgreSQL (`TIMESTAMP WITHOUT TIME ZONE`), causando o contorno manual `if expiracao_token.tzinfo is None:` em [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L57-L58).
  - Ausência de `ondelete` explícito nas chaves estrangeiras e de relacionamentos `db.relationship()` no SQLAlchemy.
- **Impacto:** Degradação de consultas, inconsistência semântica (ex.: `"SEMAN"` vs `"Secretaria de Manutenção"`), bugs de fuso horário e impossibilidade de agregação confiável por órgão.
- **Severidade:** **Média**
- **Recomendação:** Normalizar `secretarias` (seed oficial + FK `secretaria_sugerida_id` e `secretaria_atribuida_id`), usar `DateTime(timezone=True)`, criar índices B-Tree/GiST adequados e adicionar constraints de domínio via Alembic.
- **Esforço estimado:** Médio (2 dias).
- **Dependências:** DAT-03 (Alembic).

### DAT-05 — Qualidade de dados comprometida na ingestão (duplicidade, fallback fantasma e dados ausentes)
- **Evidência:** [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L23-L37) e [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L679-L686) vs. [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L175-L180).
- **Problema:**
  - Quando `usuario_id` não é enviado ou não existe, o backend atribui silenciosamente a ocorrência a `Usuario.query.first()` — ou seja, **vincula ocorrências de cidadãos anônimos ao primeiro usuário da tabela** (que frequentemente é `admin@salvador.ba.gov.br`, criado no `run.py`!), ou cria um usuário fictício `Cidadão Teste` (`cpf="00000000000"`).
  - Não há deduplicação espaço-temporal (múltiplos cidadãos reportando o mesmo buraco no mesmo ponto/dia geram registros duplicados sem agrupamento de incidente).
  - Taxonomia de `tipo` está hardcoded no HTML/JSX e diverge entre o protótipo e o frontend principal (ex.: `"Poste apagado"` vs `"Iluminação pública"`, `"Acúmulo de lixo"` vs `"Entulho na calçada"`).
  - Não há limpeza de `tokens_acesso` expirados, gerando acúmulo indefinido na tabela.
- **Impacto:** Contaminação da autoria dos registros, distorção de métricas de demanda (duplicatas inflando contagens e heatmaps) e incompatibilidade taxonômica.
- **Severidade:** **Alta**
- **Recomendação:** Remover imediatamente o fallback `Usuario.query.first()` (exigindo usuário autenticado), criar tabela de domínio `categorias_ocorrencia`, implementar detecção de proximidade espaço-temporal (ex.: raio 30m + mesma categoria + janela 7 dias) para sugestão/agrupamento de ocorrências correlatas e rotina de expurgo de tokens expirados.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** Autenticação real (SEC-01) e PostGIS (GIS-01).

### DAT-06 — Acoplamento entre dados operacionais (OLTP) e cargas analíticas (OLAP)
- **Evidência:** [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L83-L86) calcula indicadores no navegador a partir do dump completo da tabela operacional `ocorrencias` (`GET /api/corporativo/ocorrencias`).
- **Problema:** Não existe separação entre transacional e analítico, nem views materializadas, nem carga incremental (`watermark` por `updated_at`), nem camada histórica/agregada.
- **Impacto:** A cada abertura do painel, toda a tabela operacional é varrida e transferida pela rede; impede cruzamentos analíticos pesados (dados censitários IBGE, clima, série temporal).
- **Severidade:** **Média**
- **Recomendação:** Em curto prazo (P1/P2), criar endpoints agregados e *Materialized Views* no PostgreSQL. Em médio prazo (P2/P3), estruturar extração incremental para camada analítica Medalhão (Bronze/Silver/Gold).
- **Esforço estimado:** Médio (3–4 dias para fase inicial).
- **Dependências:** DAT-02 (rastreabilidade temporal) e GIS-03 (dimensão territorial).

### DAT-07 — Banco SQLite versionado no repositório
- **Evidência:** [banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db) commitado na raiz e ausente de [.gitignore](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/.gitignore).
- **Problema:** Binário de banco de dados no controle de versão gera conflitos insolúveis e risco de vazamento caso dados reais/pessoais venham a ser gravados localmente.
- **Impacto:** Risco operacional e de governança de dados.
- **Severidade:** **Média**
- **Recomendação:** Adicionar `*.db`, `*.sqlite*`, `*.csv`, `*.geojson` gerados ao `.gitignore` e manter apenas fixtures sintéticas documentadas em pasta de testes/exemplos.
- **Esforço estimado:** Baixo (15 min).
- **Dependências:** Nenhuma.

---

## 3. Avaliação da Evolução para Lakehouse e Arquitetura Medalhão

A evolução para uma arquitetura analítica Medalhão é **altamente recomendada como diferencial de Engenharia de Dados e portfólio Smart Cities**, porém deve ser **incremental e proporcional ao volume real do projeto**:

### Desenho Evolutivo (Open-Source / Custo Zero em Homologação e Portfólio)
- **Bronze (Raw / Imutável):**
  - Captura incremental diária/horária (via `updated_at` / CDC lógico futuro) das tabelas operacionais do PostgreSQL (`ocorrencias`, `historico_status`, `secretarias`) + ingestão de fontes públicas abertas (malha de bairros/prefeituras-bairro de Salvador, setores censitários IBGE, dados pluviométricos INMET/CEMADEN) armazenados em **Parquet** particionado por data (`ano=/mes=`) ou schema `bronze` no PostgreSQL/Object Storage (MinIO/S3).
  - **Regra LGPD:** CPF, e-mail e nome do cidadão **não entram na camada analítica** (ou são substituídos por hash irreversível com salt rotacionado apenas para deduplicação, mantendo dados pessoais estritamente no OLTP).
- **Silver (Cleansed, Standardized & Enriched):**
  - Transformações via **dbt** (ou Python + **DuckDB** / GeoPandas / SQL PostGIS) com testes automatizados de qualidade (`not_null`, `unique`, `accepted_values`, validação geométrica `ST_IsValid`, validação dentro do polígono de Salvador).
  - Enriquecimento espacial (*spatial join* com bairro, Prefeitura-Bairro, CEP/logradouro) e cálculo de durações de etapa (`tempo_triagem`, `tempo_atendimento`, `tempo_resolucao`).
- **Gold (Data Marts / Indicadores Territoriais):**
  - Tabelas fato e dimensão (*Star Schema*: `fato_ocorrencias`, `dim_tempo`, `dim_territorio`, `dim_categoria`, `dim_secretaria`) e agregações pré-calculadas (taxa de resolução por bairro, índice de recorrência, clusters/hotspots H3 ou KDE, acurácia da triagem IA vs. decisão humana).
  - Consumível diretamente por **Power BI**, **Metabase**, **Apache Superset** ou **QGIS**.

### Sobre Microsoft Fabric ou Plataformas Cloud Pagas
**Não se justifica migração imediata para Microsoft Fabric, Databricks ou Snowflake no estágio atual.**
- **Justificativa técnica:** O volume atual e esperado de um município de médio/grande porte em fase piloto (dezenas a centenas de milhares de ocorrências/ano) cabe confortavelmente em PostgreSQL/PostGIS + DuckDB/Parquet + dbt em custo próximo de zero.
- **Justificativa financeira e operacional:** Capacidades Fabric (F2+ ou licenciamento corporativo) adicionam custo recorrente mensal e complexidade de governança/IAM sem gargalo real de Big Data que os justifique hoje.
- **Gatilho objetivo para reavaliar Lakehouse gerenciado (P3):** integração contínua com múltiplas fontes municipais de alto volume (telemetria IoT, GPS de frota de limpeza/ônibus, câmeras/sensores, histórico multimilionário do Fala Salvador 156) ou adoção institucional pela prefeitura já licenciada no ecossistema Microsoft/Azure.
