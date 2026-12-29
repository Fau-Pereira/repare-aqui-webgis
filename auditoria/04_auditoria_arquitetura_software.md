# 04 — Auditoria de Arquitetura de Software

**Responsável:** Agente 2 — Software Architect  
**Escopo:** Organização de diretórios, separação de responsabilidades, acoplamento/coesão, contratos de API, validação de entrada, tratamento de erros, manutenibilidade e decisão de estilo arquitetural.

---

## 1. Síntese Técnica

O backend principal adota o padrão *Application Factory* com Blueprints ([backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py)), demonstrando uma intenção inicial de modularização. Contudo, na prática, o sistema apresenta **alto acoplamento entre rotas HTTP, persistência ORM, regras de negócio e migração de esquema**, ausência de contratos formais de API, validação insuficiente no backend principal e páginas React monolíticas com forte duplicação de código e estilos inline.

---

## 2. Achados Detalhados

### ARQ-01 — Coexistência de dois sistemas desconectados no mesmo repositório
- **Evidência:** [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py), [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html), [export_data.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/export_data.py), [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py) vs. `backend/` + `frontend/`.
- **Problema:** Duas aplicações Flask distintas disputam a porta `5000`, usam schemas e bancos incompatíveis (SQLite 5 colunas vs. PostgreSQL 5 tabelas) e possuem validações divergentes — paradoxalmente, a validação de coordenadas existe em [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py#L49-L61), mas **não** no backend principal ([cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L10-L21)).
- **Impacto:** Confusão para manutenção, risco de evoluir código morto, divergência documental ([README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L21)) e exportação operando sobre dados obsoletos.
- **Severidade:** **Alta**
- **Recomendação:** Arquivar ou remover o protótipo raiz (`app.py`, `templates/`, `banco.db`, `export_data.py`) em branch/tag histórica e consolidar todas as capacidades (incluindo exportação CSV/GeoJSON) dentro do backend principal.
- **Esforço estimado:** Baixo (0,5–1 dia).
- **Dependências:** Migrar a funcionalidade de exportação para o backend principal antes da remoção.

### ARQ-02 — Regras de negócio, persistência e DDL misturados diretamente nas rotas HTTP
- **Evidência:** [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L90-L106) executa `ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS senha_hash...` e seed do usuário admin **a cada chamada de `POST /api/auth/login-corporativo`**; [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L10-L77) concentra validação, fallback de usuário, geração de protocolo, orquestração de IA, commit ORM e envio de e-mail em uma única função de rota.
- **Problema:** Violação severa da Separação de Responsabilidades (SoC) e do Princípio da Responsabilidade Única (SRP). Executar DDL em tempo de requisição HTTP introduz locks de metadados no PostgreSQL e degrada concorrência.
- **Impacto:** Baixa testabilidade unitária, impossibilidade de reutilizar regras em jobs/CLI/workers e risco de contenção em banco.
- **Severidade:** **Alta**
- **Recomendação:** Adotar arquitetura em camadas dentro de um monólito modular (`routes/controllers` → `schemas` → `services` → `repositories/models`) e mover toda gestão de schema para migrações Alembic e seed para comando CLI explícito.
- **Esforço estimado:** Médio (3–5 dias).
- **Dependências:** Introdução de Flask-Migrate/Alembic e camada de schemas.

### ARQ-03 — Ausência de contratos formais de API, validação de entrada e serialização padronizada
- **Evidência:** [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L12-L20), [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L13-L14), [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L30-L34).
- **Problema:**
  - `request.get_json()` sem `silent=True` ou validação de `None` gera `AttributeError` (HTTP 500) se o payload não for JSON válido em `/solicitar-token`, `/validar-token`, `/registrar` e `/ocorrencias/<id>/status`.
  - `if not all([tipo, descricao, latitude, longitude]):` em [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L19) falha incorretamente para coordenada `0.0` (falsy em Python) e não verifica se `latitude`/`longitude` são numéricos nem se estão em `[-90, 90]` / `[-180, 180]`.
  - `PUT /api/corporativo/ocorrencias/<id_ocorrencia>/status` não valida se `status` pertence a um conjunto permitido (`Aberto`, `Em Andamento`, `Resolvido`) nem se `id_ocorrencia` é inteiro (rota aceita string).
  - Formatos de data divergem entre endpoints: ISO-8601 em `/api/cidadao/ocorrencias` (`isoformat()`), `"dd/mm/yyyy às HH:MM"` em `/meu-historico`, e `"dd/mm/yyyy HH:MM"` em `/api/corporativo/ocorrencias`.
- **Impacto:** Erros 500 não tratados, dados corrompidos no banco, acoplamento frágil entre frontend e backend e ausência de documentação OpenAPI/Swagger.
- **Severidade:** **Alta**
- **Recomendação:** Introduzir validação declarativa com Pydantic v2 ou Marshmallow (com especificação OpenAPI via `flask-smorest` ou `APIFlask`), padronizar timestamps em ISO-8601 UTC na API (formatando apenas na UI) e definir enums explícitos para `status`, `tipo` e `urgencia`.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** Definição de contrato de erro padrão (RFC 7807 / JSON uniforme).

### ARQ-04 — Consultas sem paginação e padrão N+1 na camada de persistência
- **Evidência:** `Ocorrencia.query.all()` em [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L82); `Ocorrencia.query.order_by(...).all()` em [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L9); consulta `Secretaria.query.get(occ.secretaria_id)` dentro de loop `for occ in ocorrencias:` em [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L116-L121).
- **Problema:** Carregamento irrestrito de toda a tabela em memória (tanto no backend quanto no navegador) e consultas N+1 por ocorrência. Além disso, `Usuario.query.get()` / `Ocorrencia.query.get()` usam API legada depreciada no SQLAlchemy 2.x (`db.session.get()`).
- **Impacto:** Degradação progressiva de latência, alto consumo de RAM/banda e risco de travamento do navegador ao atingir milhares de ocorrências.
- **Severidade:** **Média**
- **Recomendação:** Implementar paginação (`page`, `per_page`) e filtros server-side (`status`, `tipo`, `q`, `bbox`) nos endpoints de listagem, usar `joinedload`/`selectinload` para relacionamentos e migrar `.query.get()` para `db.session.get()`.
- **Esforço estimado:** Médio (2 dias).
- **Dependências:** Ajuste nos clientes React (`Dashboard.jsx` e `Mapa.jsx`).

### ARQ-05 — Ausência de tratamento global de erros e silenciamento de exceções
- **Evidência:** Blocos `except Exception: db.session.rollback()` sem log em [run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L17-L18) e [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L94-L95); uso de `print()` em vez de `logging` em [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L76), [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py#L46) e [email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py#L48); ausência de `@app.errorhandler` em [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py).
- **Problema:** Exceções inesperadas fora do `try/except` de `/registrar` retornam páginas HTML padrão do Flask (ou traceback interativo do Werkzeug com `debug=True`), quebrando o contrato JSON com o frontend.
- **Impacto:** Depuração difícil, mascaramento de falhas estruturais e exposição de detalhes internos.
- **Severidade:** **Média**
- **Recomendação:** Registrar error handlers globais JSON (`400`, `401`, `403`, `404`, `422`, `500`), substituir `print()` por `logging` estruturado com correlation ID e criar exceções de domínio específicas.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** Nenhuma.

### ARQ-06 — Frontend monolítico, duplicação de código e ausência de camada de serviços/componentes
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx) possui 726 linhas em um único arquivo; [Login.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Login.jsx) (343 linhas) e [LoginCorporativo.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/LoginCorporativo.jsx) (292 linhas) duplicam cabeçalho, rodapé e o modal de Canais de Atendimento; [frontend/src/services/api.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/services/api.js) e toda a pasta `frontend/src/components/` estão vazios (0 bytes).
- **Problema:** Zero reutilização de componentes UI, ausência de cliente HTTP centralizado (para injeção de `Authorization` header, tratamento de 401/403 e `baseURL` via `import.meta.env`), estilização 100% inline (sem CSS modules ou Tailwind) e referências a fontes não carregadas (`Neutra Text`, `Kelson Sans`, `Rawline`, `Inter` sem `@font-face`/import).
- **Impacto:** Alto custo de manutenção, inconsistência visual (ex.: `MinhasSolicitacoes.jsx` usa `sans-serif`, `Dashboard.jsx` usa `Neutra Text`/`Kelson Sans`, `Mapa.jsx` usa `Inter`) e dificuldade para implementar autenticação global (Context/AuthProvider).
- **Severidade:** **Média**
- **Recomendação:** Implementar `src/services/api.js` (instância Axios com interceptors), criar `AuthContext` + `ProtectedRoute`, extrair componentes reutilizáveis (`Header`, `CanaisModal`, `Toast`, `StatusBadge`, `OccurrenceModal`, `MapView`) e adotar CSS Modules ou Tailwind CSS.
- **Esforço estimado:** Médio (3–4 dias).
- **Dependências:** Contrato de autenticação JWT no backend.

### ARQ-07 — Dependência implícita do proxy de desenvolvimento do Vite e ausência de CORS configurável
- **Evidência:** [frontend/vite.config.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/vite.config.js#L8-L13) e [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py).
- **Problema:** O frontend faz chamadas relativas `/api/...` que só funcionam via `vite dev` proxy. Não existe `Flask-CORS` configurado com origens permitidas nem configuração de reverse proxy (Nginx) para ambiente buildado.
- **Impacto:** O frontend compilado (`npm run build`) falha ao comunicar com o backend em homologação/produção se servidos em origens distintas.
- **Severidade:** **Média**
- **Recomendação:** Configurar `Flask-CORS` com whitelist controlada por variável de ambiente (`CORS_ORIGINS`) e/ou Nginx como reverse proxy unificando frontend estático e `/api`.
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** Definição da estratégia de deploy (DevOps).

### ARQ-08 — Proliferação de arquivos vazios e resíduos de CLI na árvore do projeto
- **Evidência:** 16 arquivos com 0 bytes (`backend/dockerfile`, `frontend/dockerfile`, `geo_svc.py`, `data-analytics/*`, `components/*`, `services/api.js`, `public/{index.html,manifest.json,service-worker.js}`) + [frontend/12.0.1](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/12.0.1), `frontend/create-vite`, `frontend/npx`.
- **Problema:** Higiene de repositório comprometida; induz falsa percepção de funcionalidades (como PWA via `service-worker.js`/`manifest.json` ou geoprocessamento via `geo_svc.py`).
- **Impacto:** Ruído arquitetural e perda de credibilidade técnica em avaliação de portfólio/auditoria.
- **Severidade:** **Baixa**
- **Recomendação:** Remover arquivos residuais e placeholders não utilizados; manter apenas módulos efetivamente implementados.
- **Esforço estimado:** Baixo (2 horas).
- **Dependências:** Nenhuma.

### ARQ-09 — Acoplamento síncrono de efeitos colaterais (IA + SMTP) no ciclo da requisição HTTP
- **Evidência:** [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L42-L66).
- **Problema:** O comentário na linha 60 afirma *"Envia e-mail de forma assíncrona/desacoplada"*, mas a chamada `enviar_email_confirmacao(...)` é 100% síncrona e bloqueia o worker Flask, assim como `analisar_ocorrencia_agente(...)` antes do commit. Além disso, se o SMTP falhar após `db.session.commit()` ou demorar 30s (sem timeout em `smtplib.SMTP`), o cidadão sofre latência excessiva.
- **Impacto:** Baixa resiliência, esgotamento de workers WSGI sob carga e experiência de usuário degradada.
- **Severidade:** **Média**
- **Recomendação:** Persistir a ocorrência imediatamente com `triagem_status = 'PENDENTE'` e despachar triagem de IA e envio de e-mail via fila de tarefas leves (ex.: Celery/RQ/Dramatiq com Redis, ou *outbox pattern* em PostgreSQL no estágio inicial) com timeouts explícitos.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** Refatoração da camada de serviços e decisão de fila/worker.

---

## 3. Avaliação de Estilo Arquitetural: Monólito Modular vs. Microsserviços

**Recomendação categórica: Monólito Modular (NÃO migrar para microsserviços).**

- **Justificativa:** O domínio atual possui 5 entidades principais, equipe enxuta (projeto de portfólio/MVP municipal) e não apresenta requisitos de escalabilidade independente por bounded context nem volume transacional que justifiquem o custo operacional de microsserviços (service discovery, consistência eventual, observabilidade distribuída, múltiplos pipelines CI/CD).
- **Estrutura recomendada para o Monólito Modular (`backend/app/`):**
  - `modules/auth/` (autenticação, JWT, RBAC, integração OIDC)
  - `modules/ocorrencias/` (registro, ciclo de vida, histórico de status, consultas paginadas)
  - `modules/geo/` (PostGIS, validação espacial, geocodificação, agregações territoriais, GeoJSON)
  - `modules/triagem_ia/` (prompts versionados, validação estruturada, fallback, auditoria de inferência)
  - `modules/notificacoes/` (e-mail desacoplado)
  - `shared/` (config, db, error handlers, logging, segurança)

Essa organização oferece fronteiras limpas, alta coesão, testes rápidos e permite extrair um módulo (ex.: `triagem_ia` ou pipeline analítico) no futuro caso a escala real exija.
