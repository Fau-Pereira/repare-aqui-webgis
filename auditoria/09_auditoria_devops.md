# 09 — Auditoria de Infraestrutura, DevOps e Operação

**Responsável:** Agente 7 — DevOps / Cloud Engineer  
**Escopo:** Dockerfiles, Docker Compose, gestão de ambientes e variáveis, persistência, redes, health checks, logs, monitoramento, backups, CI/CD, versionamento e reprodutibilidade.

---

## 1. Síntese Operacional

O ambiente atual é **não reprodutível de forma automatizada** e inadequado para homologação controlada ou produção. Apenas o banco PostgreSQL/PostGIS está containerizado ([docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml)), ambos os Dockerfiles de aplicação estão vazios (0 bytes), o arquivo `backend/requirements.txt` está corrompido com pacotes de sistema operacional Ubuntu, não existem health checks, servidor WSGI de produção, logs estruturados, backups ou pipeline CI/CD.

---

## 2. Achados Detalhados

### DEV-01 — `backend/requirements.txt` inutilizável impede reprodutibilidade do ambiente Python
- **Evidência:** [backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt) contém 124 pacotes do sistema Ubuntu (`aptdaemon`, `ubuntu-pro-client`, `python-apt`, `ufw`, `PyQt5`, `cupshelpers`) e omite `flask`, `flask-sqlalchemy`, `werkzeug`, `python-dotenv`, `langchain-core`, `langchain-google-genai`.
- **Problema:** Um desenvolvedor novo ou um container Linux/Windows não consegue instalar o backend seguindo o README.
- **Impacto:** Bloqueio completo de build, onboarding, CI/CD e containerização.
- **Severidade:** **Crítica** (para reprodutibilidade e deploy).
- **Recomendação:** Recriar o manifesto de dependências em ambiente virtual limpo (`pyproject.toml` + `uv`/`poetry` ou `requirements.txt` + `requirements-dev.txt` enxutos e pinados com versões exatas apenas dos pacotes realmente usados).
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** Nenhuma.

### DEV-02 — Dockerfiles vazios e Docker Compose incompleto (sem app, rede, healthchecks ou restart policy)
- **Evidência:** [backend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/dockerfile) (0 bytes), [frontend/dockerfile](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/dockerfile) (0 bytes), [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml) (17 linhas).
- **Problema:**
  - Não há containerização do backend nem do frontend.
  - O `docker-compose.yml` usa a diretiva legada `version: '3.8'`, expõe a porta `5432` diretamente em `0.0.0.0:5432` (em vez de `127.0.0.1:5432` ou rede interna privada), não possui `healthcheck` (`pg_isready`), não possui `restart: unless-stopped`, nem usa arquivo `.env`.
  - Ausência de `.dockerignore` em `backend/` e `frontend/`.
- **Impacto:** Impossibilidade de subir a stack completa com `docker compose up`, risco de exposição da porta do PostgreSQL na rede local e ausência de garantia de ordem de inicialização (`depends_on: condition: service_healthy`).
- **Severidade:** **Alta**
- **Recomendação:**
  - Criar `backend/Dockerfile` multi-stage (Python 3.12-slim, usuário non-root, Gunicorn) e `frontend/Dockerfile` multi-stage (Node 22-alpine para `npm run build` + Nginx alpine servindo SPA e atuando como proxy reverso `/api`).
  - Evoluir `docker-compose.yml` com rede interna dedicada, `healthcheck` em `db` e `backend` (`/api/health`), `restart: unless-stopped`, variáveis via `.env` e bind do Postgres restrito em dev (`127.0.0.1:5432:5432`).
- **Esforço estimado:** Médio (1,5–2 dias).
- **Dependências:** DEV-01.

### DEV-03 — Execução com servidor de desenvolvimento Flask (`debug=True`) em vez de servidor WSGI
- **Evidência:** [backend/run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L35).
- **Problema:** O servidor embutido do Flask é single-process/desenvolvimento e explicitamente não recomendado para homologação/produção; além disso, `run.py` mistura execução de migração/seed com bootstrap HTTP.
- **Impacto:** Baixa concorrência, vulnerabilidade de segurança (`debug=True`) e race conditions se múltiplos workers executarem `db.create_all()` simultaneamente.
- **Severidade:** **Alta**
- **Recomendação:** Separar entrypoint WSGI (`wsgi.py` servido por **Gunicorn** com workers configuráveis), executar `flask db upgrade` como etapa explícita de release/entrypoint antes de subir os workers e desabilitar `debug` por padrão.
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** DAT-03 (Alembic) e DEV-02.

### DEV-04 — Gestão deficiente de variáveis de ambiente e ausência de `.env.example`
- **Evidência:** [.gitignore](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/.gitignore#L7-L18) ignora `.env`, mas não existe `.env.example` versionado; `EMAIL_USER` e `EMAIL_PASS` usados em [email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py#L7-L8) sequer são mencionados no [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L96-L101); `SECRET_KEY` é documentada no README mas ignorada no código; `DATABASE_URL` ausente gera erro tardio/pouco claro.
- **Problema:** Configuração implícita e inconsistente entre ambientes (`dev`, `homolog`, `prod`).
- **Impacto:** Falhas na subida de ambiente e risco de deploy com defaults inseguros.
- **Severidade:** **Média**
- **Recomendação:** Criar `.env.example` documentando todas as variáveis (`DATABASE_URL`, `SECRET_KEY`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, `GOOGLE_API_KEY`, `LLM_MODEL`, `EMAIL_*`, `APP_ENV`), validar todas as variáveis obrigatórias no boot com `pydantic-settings` (fail-fast) e separar perfis de configuração (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`).
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** Nenhuma.

### DEV-05 — Ausência de Health Checks, Logs Estruturados e Observabilidade
- **Evidência:** Não existe rota `/health` ou `/ready`; logs são gerados com `print()` com emojis em [run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L31-L33), [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L37), [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L76), [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py#L11) e [email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py#L12).
- **Problema:** Sem logs em JSON estruturado (timestamp, level, request_id, rota, latência, status HTTP), sem métricas operacionais (taxa de erro 5xx, latência da IA, pool de conexões) e sem endpoints de liveness/readiness.
- **Impacto:** Operação "às cegas" em homologação/produção; impossibilidade de detectar falhas de banco ou degradação da API Gemini automaticamente.
- **Severidade:** **Média**
- **Recomendação:** Criar `GET /api/health/live` e `GET /api/health/ready` (verificando `SELECT 1` no PostgreSQL), adotar `logging` estruturado em JSON (ex.: `structlog` ou `python-json-logger`) mascarando PII/tokens e, em P2, expor métricas Prometheus (`/metrics`) sem precisar de stack paga pesada.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** ARQ-05.

### DEV-06 — Ausência de Pipeline CI/CD e Governança de Versionamento
- **Evidência:** Inexistência de `.github/workflows/` (ou equivalente GitLab CI), ausência de hooks de pré-commit e ausência de pasta `.git` no snapshot avaliado (limitação de snapshot ZIP).
- **Problema:** Nenhum gate automático valida lint (`eslint`, `ruff`), build (`vite build`), testes (`pytest`), vulnerabilidades (`pip-audit`/`npm audit`) ou build de imagens Docker antes de merge.
- **Impacto:** Regressões, arquivos residuais (`frontend/12.0.1`, `npx`, `create-vite`) e dependências quebradas chegam facilmente à branch principal.
- **Severidade:** **Média**
- **Recomendação:** Configurar **GitHub Actions** (gratuito para repositórios públicos/baixo volume) com jobs de: (1) `ruff` + `pytest` (com serviço PostGIS) no backend; (2) `eslint` + `npm run build` + testes Vitest no frontend; (3) `docker compose build` + auditoria de dependências.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** DEV-01, DEV-02 e suíte mínima de testes (QA-01).

### DEV-07 — Ausência de Estratégia de Backup, Recuperação (RPO/RTO) e Persistência Controlada
- **Evidência:** [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml#L13-L17) declara apenas volume Docker local `postgres_data` sem rotina de `pg_dump`, retenção, criptografia ou teste de restauração.
- **Problema:** Um erro operacional (`docker compose down -v`) ou corrupção de disco ocasiona perda permanente de todas as ocorrências e protocolos públicos.
- **Impacto:** Perda irreversível de dados públicos e quebra de rastreabilidade de protocolos gerados aos cidadãos.
- **Severidade:** **Alta** (para ambiente de homologação/produção).
- **Recomendação:** Implementar script automatizado de backup lógico (`pg_dump -Fc` comprimido) com rotação (ex.: diário 7 dias / semanal 4 semanas), armazenamento externo ao host do container e teste mensal documentado de `pg_restore` em ambiente isolado.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** DEV-02.

---

## 3. Requisitos Mínimos para Implantação Controlada (Homologação e Produção)

Não há justificativa para adotar Kubernetes, malha de serviços ou infraestrutura cloud cara nesta fase. Uma implantação controlada e profissional pode ser operada com custo mínimo em **1 VPS Linux gerenciada (ou VM institucional da prefeitura)** usando:
1. **Docker Compose** com 3 containers (`nginx` + SPA buildada, `backend` Gunicorn, `db` PostgreSQL/PostGIS em rede interna privada).
2. **TLS/HTTPS automático** via Caddy ou Nginx + Certbot (obrigatório para `navigator.geolocation` em produção e proteção de credenciais/LGPD).
3. **Firewall de host** expondo apenas portas `80/443` (fechando `5000` e `5432` externamente).
4. **Backup diário automatizado** (`pg_dump`) enviado para object storage versionado (ex.: S3/Backblaze B2/MinIO institucional) + monitoramento simples de uptime (`/api/health/ready`).
